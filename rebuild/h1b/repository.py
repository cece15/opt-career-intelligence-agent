"""Employer Repository (Repository pattern) over an embedded DuckDB store.

The only component that touches the store. Every number the system
reports is computed by SQL in this module from FilingRecord rows, and
rates are computed at query time, never stored (ADR-003, data model).
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass

import duckdb

from .adapter import CATEGORIES, COUNT_FIELDS, FilingRow, SourceFile
from .normalizer import employer_key, split_dba, tokens


@dataclass(frozen=True)
class Employer:
    employer_id: int
    display_name: str
    tax_id_last4: str
    aliases: tuple[str, ...]
    locations: int


@dataclass(frozen=True)
class Filters:
    fiscal_year: int | None = None
    state: str | None = None
    naics_sector: str | None = None  # e.g. "54" or "31-33"


def naics_sector(naics: str) -> str:
    return (naics or "").split(" - ")[0].strip()


class EmployerRepository:
    def __init__(self, source: SourceFile, rows: list[FilingRow]) -> None:
        self.source = source
        self.con = duckdb.connect(":memory:")
        self._build(rows)

    # ---------- build ----------
    def _build(self, rows: list[FilingRow]) -> None:
        groups: dict[tuple[str, str], list[FilingRow]] = defaultdict(list)
        suppressed: list[FilingRow] = []
        for r in rows:
            if not r.employer_name.strip():
                suppressed.append(r)
                continue
            groups[employer_key(r.employer_name, r.tax_id_last4)].append(r)

        self.employers: dict[int, Employer] = {}
        self._token_index: dict[str, set[int]] = defaultdict(set)
        self._norm: dict[int, str] = {}
        filing_rows = []
        for eid, (key, members) in enumerate(sorted(groups.items()), start=1):
            spellings = Counter(m.employer_name for m in members)
            display = spellings.most_common(1)[0][0]
            aliases = tuple(sorted(spellings))
            locs = len({(m.city, m.state, m.zip) for m in members})
            self.employers[eid] = Employer(eid, display, key[1], aliases, locs)
            self._norm[eid] = key[0]
            for alias in aliases:
                legal, trade = split_dba(alias)
                for t in tokens(legal):
                    self._token_index[t].add(eid)
                if trade:
                    for t in tokens(trade):
                        self._token_index[t].add(eid)
            for m in members:
                filing_rows.append((m.line, eid, m.fiscal_year, naics_sector(m.naics), m.naics,
                                    m.city, m.state, m.zip, *m.counts))
        for m in suppressed:
            filing_rows.append((m.line, None, m.fiscal_year, naics_sector(m.naics), m.naics,
                                m.city, m.state, m.zip, *m.counts))
        self.suppressed_rows = len(suppressed)

        cols = ", ".join(f"{f} INTEGER" for f in COUNT_FIELDS)
        self.con.execute(
            f"""CREATE TABLE filing_record (
                line INTEGER, employer_id INTEGER, fiscal_year INTEGER,
                naics_sector VARCHAR, naics VARCHAR, city VARCHAR, state VARCHAR, zip VARCHAR,
                {cols})"""
        )
        import pandas as pd
        frame = pd.DataFrame(filing_rows, columns=["line", "employer_id", "fiscal_year", "naics_sector", "naics",
                                                   "city", "state", "zip", *COUNT_FIELDS])
        frame["employer_id"] = frame["employer_id"].astype("Int64")
        self.con.register("frame", frame)
        self.con.execute("INSERT INTO filing_record SELECT * FROM frame")
        self.con.unregister("frame")

    # ---------- name search (FR-1, FR-6) ----------
    def search(self, query: str) -> list[Employer]:
        """Whole-word match: every word of the query must be a whole word
        of the employer's name. 'Meta' finds META PLATFORMS, never METALS."""
        q = tokens(query)
        if not q:
            return []
        exact = [eid for eid, n in self._norm.items() if n == " ".join(q)]
        sets = [self._token_index.get(t, set()) for t in q]
        hits = set.intersection(*sets) if sets else set()
        ordered = sorted(hits, key=lambda e: (e not in exact, -self._approvals(e), self.employers[e].display_name))
        return [self.employers[e] for e in ordered]

    def _approvals(self, eid: int) -> int:
        expr = " + ".join(f"{c}_approval" for c in CATEGORIES)
        return self.con.execute(
            f"SELECT COALESCE(SUM({expr}),0) FROM filing_record WHERE employer_id = ?", [eid]
        ).fetchone()[0]

    # ---------- aggregation (FR-1, FR-2) ----------
    def summary(self, employer_ids: list[int], filters: Filters = Filters()) -> dict:
        """Category totals for one employer, or an explicitly chosen group."""
        where, params = self._where(filters)
        ids = ",".join("?" for _ in employer_ids)
        sums = ", ".join(f"SUM({f})" for f in COUNT_FIELDS)
        row = self.con.execute(
            f"SELECT {sums}, COUNT(*), list(DISTINCT fiscal_year) FROM filing_record "
            f"WHERE employer_id IN ({ids}){where}",
            [*employer_ids, *params],
        ).fetchone()
        counts = {f: int(v or 0) for f, v in zip(COUNT_FIELDS, row[: len(COUNT_FIELDS)])}
        approvals = sum(counts[f"{c}_approval"] for c in CATEGORIES)
        denials = sum(counts[f"{c}_denial"] for c in CATEGORIES)
        decided = approvals + denials
        return {
            "counts": counts,
            "approvals": approvals,
            "denials": denials,
            "approval_rate": round(100 * approvals / decided, 1) if decided else None,
            "rows": int(row[len(COUNT_FIELDS)]),
            "fiscal_years": sorted(row[len(COUNT_FIELDS) + 1] or []),
        }

    def top_employers(self, filters: Filters, limit: int = 10) -> list[tuple[Employer, int]]:
        where, params = self._where(filters)
        expr = " + ".join(f"{c}_approval" for c in CATEGORIES)
        rows = self.con.execute(
            f"SELECT employer_id, SUM({expr}) AS a FROM filing_record "
            f"WHERE employer_id IS NOT NULL{where} GROUP BY employer_id "
            f"ORDER BY a DESC, employer_id LIMIT ?",
            [*params, limit],
        ).fetchall()
        return [(self.employers[e], int(a)) for e, a in rows]

    def raw_rows(self, employer_id: int) -> list[tuple]:
        return self.con.execute(
            "SELECT * FROM filing_record WHERE employer_id = ? ORDER BY line", [employer_id]
        ).fetchall()

    @staticmethod
    def _where(f: Filters) -> tuple[str, list]:
        clauses, params = [], []
        if f.fiscal_year is not None:
            clauses.append("fiscal_year = ?"); params.append(f.fiscal_year)
        if f.state:
            clauses.append("state = ?"); params.append(f.state.upper())
        if f.naics_sector:
            clauses.append("naics_sector = ?"); params.append(f.naics_sector)
        return ("".join(f" AND {c}" for c in clauses), params)
