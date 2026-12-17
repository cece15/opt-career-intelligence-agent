"""Accuracy evaluation (NFR-1) and prototype comparison.

1. Oracle check: an independent recount of the raw file using only the
   csv module (no pandas, no DuckDB, no shared code with the engine
   except the column names) is compared with the engine for every
   employer.
2. Stratified sample of 50 employers covering the hard cases. Each one is
   recounted independently and written out with its raw line numbers so a
   person can check it against the USCIS Hub website.
3. Prototype vs rebuild on the same 15 queries.
4. Lookup latency (NFR-3).

Run from rebuild/:  python evaluation/run_evaluation.py
"""
from __future__ import annotations

import csv
import io
import json
import random
import statistics
import sys
import time
import types
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from h1b import DATA_FILE, build  # noqa: E402

OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
APPROVAL = ["New Employment Approval", "Continuation Approval", "Change with Same Employer Approval",
            "New Concurrent Approval", "Change of Employer Approval", "Amended Approval"]
DENIAL = [c.replace("Approval", "Denial") for c in APPROVAL]


def independent_recount():
    """Totals per (published name, tax ID) straight from the raw file."""
    text = DATA_FILE.read_bytes().decode("utf-16")
    reader = csv.reader(io.StringIO(text), delimiter="\t")
    header = [h.strip() for h in next(reader)]
    idx = {h: i for i, h in enumerate(header)}
    totals = defaultdict(lambda: [0, 0, []])
    for row in reader:
        name = row[idx["Employer (Petitioner) Name"]].strip()
        tax = row[idx["Tax ID"]].strip()
        a = sum(int(row[idx[c]].replace(",", "") or 0) for c in APPROVAL)
        d = sum(int(row[idx[c]].replace(",", "") or 0) for c in DENIAL)
        t = totals[(name, tax)]
        t[0] += a; t[1] += d; t[2].append(int(row[idx["Line by line"]].replace(",", "")))
    return totals


def main():
    t0 = time.perf_counter()
    router = build()
    build_s = time.perf_counter() - t0
    repo = router.engine.repo
    oracle = independent_recount()

    # 1. oracle check over every employer
    mismatches = []
    for eid, emp in repo.employers.items():
        s = repo.summary([eid])
        exp_a = sum(oracle[(al, emp.tax_id_last4)][0] for al in emp.aliases)
        exp_d = sum(oracle[(al, emp.tax_id_last4)][1] for al in emp.aliases)
        if (s["approvals"], s["denials"]) != (exp_a, exp_d):
            mismatches.append((emp.display_name, s["approvals"], exp_a, s["denials"], exp_d))
    all_rows_used = sum(len(v[2]) for v in oracle.values()) == repo.source.row_count

    # 2. stratified sample of 50
    rnd = random.Random(511)
    emps = list(repo.employers.values())
    tax_counts = defaultdict(int)
    for e in emps:
        tax_counts[e.tax_id_last4] += 1
    comma_names = {"AMAZON COM SERVICES LLC", "APPLE INC", "COGNIZANT TECHNOLOGY SOLUTIONS US CORP",
                   "INFOSYS LIMITED", "JPMORGAN CHASE AND CO", "TATA CONSULTANCY SERVICES LIMITED"}
    strata = {
        "large counts written with a comma": [e for e in emps if e.display_name in comma_names],
        "several locations": [e for e in emps if e.locations >= 3],
        "several published spellings": [e for e in emps if len(e.aliases) > 1],
        "last four tax digits shared with another employer": [e for e in emps if tax_counts[e.tax_id_last4] > 1 and e.locations == 1],
        "single row, small employer": [e for e in emps if e.locations == 1 and len(e.aliases) == 1],
    }
    sizes = {"large counts written with a comma": 6, "several locations": 11, "several published spellings": 11,
             "last four tax digits shared with another employer": 11, "single row, small employer": 11}
    chosen, seen = [], set()
    for stratum, pool in strata.items():
        pool = [e for e in pool if e.employer_id not in seen]
        pick = pool if len(pool) <= sizes[stratum] else rnd.sample(pool, sizes[stratum])
        for e in pick:
            seen.add(e.employer_id); chosen.append((stratum, e))
    sample_rows, agree = [], 0
    for stratum, e in chosen:
        s = repo.summary([e.employer_id])
        exp_a = sum(oracle[(al, e.tax_id_last4)][0] for al in e.aliases)
        exp_d = sum(oracle[(al, e.tax_id_last4)][1] for al in e.aliases)
        lines = sorted(l for al in e.aliases for l in oracle[(al, e.tax_id_last4)][2])
        ok = (s["approvals"], s["denials"]) == (exp_a, exp_d)
        agree += ok
        sample_rows.append({"stratum": stratum, "employer": e.display_name, "tax_id_last4": e.tax_id_last4,
                            "engine_approvals": s["approvals"], "recount_approvals": exp_a,
                            "engine_denials": s["denials"], "recount_denials": exp_d,
                            "agree": ok, "source_lines": " ".join(map(str, lines)),
                            "spellings": " | ".join(e.aliases)})
    with open(OUT / "sample_50.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sample_rows[0]))
        w.writeheader(); w.writerows(sample_rows)

    # 3. prototype vs rebuild
    sys.modules.setdefault("tavily", types.SimpleNamespace(TavilyClient=object))
    sys.modules.setdefault("pypdf", types.SimpleNamespace(PdfReader=object))
    sys.path.insert(0, str(HERE.parents[1]))
    import tools as proto  # the June 2026 prototype, unchanged
    queries = ["Meta", "GE", "Intel", "Ford", "Apple", "Amazon", "Dice", "Visa", "Target", "Epic",
               "Microsoft", "Google", "Oracle", "Apple Inc", "Microsoft Corporation"]
    comp = []
    for q in queries:
        p = proto.check_sponsorship(q)
        a = router.ask(q)
        comp.append({"query": q, "prototype_entities": p.get("matched_entities", 0),
                     "prototype_approvals": p.get("total_approvals", 0),
                     "rebuild_result": a.kind,
                     "rebuild_employers_matched": len(repo.search(q)),
                     "rebuild_approvals": a.records[0]["approvals"] if a.kind == "lookup" else None,
                     "rebuild_employer": a.records[0]["name"] if a.kind == "lookup" else None})

    # 4. latency
    lat = []
    for q in ["Microsoft Corporation", "Apple Inc", "Meta", "Google LLC", "Amazon", "Top 10 sponsors in Texas",
              "Rank Google LLC, Apple Inc and Oracle America"] * 20:
        t = time.perf_counter(); router.ask(q); lat.append((time.perf_counter() - t) * 1000)
    lat.sort()

    results = {
        "data_file_sha256": repo.source.sha256, "rows": repo.source.row_count,
        "employers": len(repo.employers), "suppressed_rows": repo.suppressed_rows,
        "build_seconds": round(build_s, 2),
        "oracle": {"employers_checked": len(repo.employers), "mismatches": len(mismatches),
                   "all_rows_accounted_for": all_rows_used},
        "sample_50": {"size": len(sample_rows), "agree": agree,
                      "agreement_pct": round(100 * agree / len(sample_rows), 1),
                      "by_stratum": {k: sum(1 for r in sample_rows if r["stratum"] == k) for k in strata}},
        "prototype_vs_rebuild": comp,
        "latency_ms": {"n": len(lat), "median": round(statistics.median(lat), 1),
                       "p95": round(lat[int(len(lat) * 0.95) - 1], 1), "max": round(lat[-1], 1)},
    }
    (OUT / "results.json").write_text(json.dumps(results, indent=2))
    print(json.dumps({k: v for k, v in results.items() if k != "prototype_vs_rebuild"}, indent=2))
    for c in comp:
        print(c)


if __name__ == "__main__":
    main()
