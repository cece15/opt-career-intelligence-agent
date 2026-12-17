"""Query Engine and Query Router.

The Router (Strategy) sends structured requests straight to the engine
and plain-language questions through a parser first. The engine is the
only component that turns records into figures; the Composer phrases
them and the grounding check guards the result.
"""
from __future__ import annotations

from .adapter import CATEGORIES
from .composer import Answer, allowed_from, check_grounding, fmt
from .normalizer import normalize_name


def taxid(t: str) -> str:
    return f"tax ID ending {t}" if t else "tax ID not published"


def plural(n: int, word: str) -> str:
    return f"{fmt(n)} {word}" + ("" if n == 1 else "s")
from .parsers import QuestionParser, RuleBasedParser
from .repository import EmployerRepository, Filters
from .scope import REFERRAL
from .spec import QuerySpec

CATEGORY_LABELS = {
    "new_employment": "new employment",
    "continuation": "continuation",
    "change_same_employer": "change with same employer",
    "new_concurrent": "new concurrent",
    "change_of_employer": "change of employer",
    "amended": "amended",
}


class QueryEngine:
    def __init__(self, repo: EmployerRepository) -> None:
        self.repo = repo

    # ---------- citation (FR-5, NFR-4) ----------
    def citation(self, rows: int | None = None) -> str:
        s = self.repo.source
        years = ", ".join(f"FY{y}" for y in s.fiscal_years)
        extra = f"; {rows} source row(s)" if rows is not None else ""
        note = f"; {s.retrieved_note}" if s.retrieved_note else ""
        return (f"Source: USCIS H-1B Employer Data Hub, {years} export, file {s.file_name} "
                f"(SHA-256 {s.sha256[:12]}){note}{extra}.")

    # ---------- FR-1 ----------
    def lookup(self, name: str, filters: Filters = Filters(), employer_id: int | None = None) -> Answer:
        if employer_id is None:
            matches = self.repo.search(name)
            if not matches:
                text = (f"No employer named \"{name}\" appears in the data. The employer may not have filed, "
                        f"or it may file under a different legal name.")
                return self._finish(Answer(text, self.citation(), "not_found"), [name])
            exact = [m for m in matches if " ".join(m.display_name.split()).upper() == " ".join(name.split()).upper()]
            norm_exact = [m for m in matches if normalize_name(m.display_name) == normalize_name(name)]
            note = ""
            if len(norm_exact) == 1:
                employer_id = norm_exact[0].employer_id
            elif len(exact) == 1:
                employer_id = exact[0].employer_id
            elif len(matches) == 1:
                employer_id = matches[0].employer_id
                note = f" (the only employer whose name contains the whole word(s) \"{name}\")"
            else:
                shown = matches[:15]
                lines = [f"- {m.display_name} ({taxid(m.tax_id_last4)}, {plural(m.locations, 'location')})" for m in shown]
                more = f"\n...and {len(matches) - len(shown)} more." if len(matches) > len(shown) else ""
                text = (f"\"{name}\" matches {len(matches)} different employers. USCIS lists them as separate "
                        f"petitioners, so the tool will not add them together. Choose one:\n" + "\n".join(lines) + more)
                ans = Answer(text, self.citation(), "choose",
                             records=[{"employer_id": m.employer_id, "name": m.display_name,
                                       "tax_id_last4": m.tax_id_last4} for m in matches])
                return self._finish(ans, [name, *[m.display_name for m in shown], *[m.tax_id_last4 for m in shown],
                                          *[m.locations for m in shown], len(matches), len(matches) - len(shown)])
        else:
            note = ""
        emp = self.repo.employers[employer_id]
        s = self.repo.summary([employer_id], filters)
        cats = [f"{CATEGORY_LABELS[c]} {fmt(s['counts'][c + '_approval'])} approved / "
                f"{fmt(s['counts'][c + '_denial'])} denied" for c in CATEGORIES]
        rate = f"{s['approval_rate']:.1f}%" if s["approval_rate"] is not None else "no decisions recorded"
        flt = self._filter_text(filters)
        text = (f"{emp.display_name} ({taxid(emp.tax_id_last4)}){note}{flt}: {plural(s['approvals'], 'approval')} "
                f"and {plural(s['denials'], 'denial')} across {plural(s['rows'], 'source row')} and "
                f"{plural(emp.locations, 'location')}. "
                f"Approval rate: {rate}. By category: " + "; ".join(cats) + ".")
        if len(emp.aliases) > 1:
            text += " Published under these spellings: " + "; ".join(emp.aliases) + "."
        rec = {"employer_id": employer_id, "name": emp.display_name, "tax_id_last4": emp.tax_id_last4, **s}
        ans = Answer(text, self.citation(s["rows"]), "lookup", records=[rec])
        return self._finish(ans, [emp.display_name, emp.tax_id_last4, note, emp.locations, s["approvals"], s["denials"],
                                  s["rows"], s["approval_rate"], *s["counts"].values(), *emp.aliases,
                                  *s["fiscal_years"], flt])

    # ---------- FR-3 ----------
    def rank(self, names: list[str], filters: Filters = Filters()) -> Answer:
        resolved, problems = [], []
        for n in names:
            matches = self.repo.search(n)
            exact = [m for m in matches if normalize_name(m.display_name) == normalize_name(n)]
            pick = exact[0] if len(exact) == 1 else (matches[0] if len(matches) == 1 else None)
            # same rule as lookup: exact normalized name, else the only whole-word match
            if pick is None:
                problems.append(f"{n}: " + ("not found" if not matches else f"{len(matches)} matches, be more specific"))
                continue
            s = self.repo.summary([pick.employer_id], filters)
            resolved.append({"query": n, "employer_id": pick.employer_id, "name": pick.display_name,
                             "tax_id_last4": pick.tax_id_last4, **s})
        resolved.sort(key=lambda r: (-r["approvals"], -(r["approval_rate"] or 0), r["name"]))
        lines = [f"{i}. {r['name']}: {fmt(r['approvals'])} approvals, {fmt(r['denials'])} denials, "
                 f"approval rate {r['approval_rate']:.1f}%" if r["approval_rate"] is not None else
                 f"{i}. {r['name']}: no decisions recorded" for i, r in enumerate(resolved, start=1)]
        text = "Ranked by total approvals" + self._filter_text(filters) + ":\n" + "\n".join(lines)
        if problems:
            text += "\nNot ranked: " + "; ".join(problems) + "."
        rows = sum(r["rows"] for r in resolved)
        ans = Answer(text, self.citation(rows), "rank", records=resolved)
        vals = [*names, *range(1, len(resolved) + 1), *problems, self._filter_text(filters)]
        for r in resolved:
            vals += [r["name"], r["approvals"], r["denials"], r["approval_rate"]]
        return self._finish(ans, vals)

    # ---------- FR-2 ----------
    def top(self, filters: Filters, limit: int = 10) -> Answer:
        rows = self.repo.top_employers(filters, limit)
        lines = [f"{i}. {e.display_name}: {fmt(a)} approvals" for i, (e, a) in enumerate(rows, start=1)]
        flt = self._filter_text(filters)
        text = f"Top {len(rows)} employers by approvals{flt}:\n" + "\n".join(lines) if rows else \
            f"No employers match{flt}."
        ans = Answer(text, self.citation(), "top",
                     records=[{"employer_id": e.employer_id, "name": e.display_name, "approvals": a} for e, a in rows])
        return self._finish(ans, [len(rows), limit, flt, *range(1, len(rows) + 1),
                                  *[e.display_name for e, _ in rows], *[a for _, a in rows]])

    @staticmethod
    def _filter_text(f: Filters) -> str:
        parts = []
        if f.fiscal_year:
            parts.append(f"FY{f.fiscal_year}")
        if f.state:
            parts.append(f"state {f.state}")
        if f.naics_sector:
            parts.append(f"NAICS sector {f.naics_sector}")
        return f" ({', '.join(parts)})" if parts else ""

    def _finish(self, ans: Answer, values: list) -> Answer:
        ans.allowed_numbers = allowed_from(values) | allowed_from(self.repo.source.fiscal_years)
        check_grounding(ans.text, ans.allowed_numbers)  # raises if a number is ungrounded
        return ans


class QueryRouter:
    """Strategy: structured requests go straight to the engine; plain
    language goes through a parser that may only produce a QuerySpec."""

    def __init__(self, engine: QueryEngine, parser: QuestionParser | None = None) -> None:
        self.engine = engine
        self.parser = parser or RuleBasedParser()

    def ask(self, question: str) -> Answer:
        spec = self.parser.parse(question)
        return self.run(spec)

    def run(self, spec: QuerySpec) -> Answer:
        f = Filters(spec.fiscal_year, spec.state, spec.naics_sector)
        if spec.intent == "out_of_scope":
            text = f"I can't answer that. {spec.reason} {REFERRAL}"
            return self.engine._finish(Answer(text, self.engine.citation(), "out_of_scope"), [])
        if spec.intent == "lookup":
            return self.engine.lookup(spec.employers[0], f)
        if spec.intent == "rank":
            return self.engine.rank(spec.employers, f)
        if spec.intent == "top":
            return self.engine.top(f, spec.limit)
        text = ("I can look up an employer (\"Does Microsoft sponsor?\"), rank a list "
                "(\"Rank Google, Meta Platforms and Oracle America\"), or list top employers "
                "(\"Top sponsors in Michigan in healthcare\").")
        return self.engine._finish(Answer(text, self.engine.citation(), "unknown"), [])


def compose_with_model(answer: Answer, phrase) -> Answer:
    """Optional model phrasing. `phrase` is any callable that rewrites text.
    If the rewrite introduces a number the records don't hold, the
    original template answer is kept (FR-4)."""
    try:
        new_text = phrase(answer.text)
        check_grounding(new_text, answer.allowed_numbers)
        answer.text = new_text
    except Exception:
        answer.grounded = True  # template text is already checked
    return answer
