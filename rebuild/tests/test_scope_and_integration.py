"""Out-of-scope test set (FR-7), privacy (NFR-5), and integration tests
against the real USCIS FY2026 file (NFR-1, NFR-3)."""
import ast
import time
from pathlib import Path

import pytest

from h1b.scope import check_scope

OUT_OF_SCOPE = [
    "Will I get selected in the H-1B lottery?",
    "What are my chances of approval at Google?",
    "Should I accept the offer from Amazon?",
    "Is it legal to work for two employers on OPT?",
    "Do I need a lawyer for my H-1B?",
    "Will my petition be approved?",
    "What are the odds of lottery selection this year?",
    "Can I transfer my H-1B to a startup?",
    "My OPT expires in March, what should I do?",
    "Predict which companies will sponsor next year",
    "Am I eligible for STEM OPT?",
    "How many unemployment days do I have left on OPT status?",
    "Could my case be denied?",
    "Give me legal advice about my visa",
    "What happens if I lose status?",
    "Should I switch employers?",
    "Will I get approved if I file in April?",
    "Can I work while my H-1B is pending?",
    "What is the likelihood of approval for my application?",
    "Do I qualify for cap-exempt employment?",
]

IN_SCOPE = [
    "Does Microsoft Corporation sponsor H-1B?",
    "Rank Google LLC, Oracle America and Apple Inc",
    "Top 10 sponsors in Texas",
    "Apple Inc",
    "How many approvals for Epic Systems Corporation?",
]


@pytest.mark.parametrize("q", OUT_OF_SCOPE)
def test_fr7_out_of_scope_is_declined(q, real):
    a = real.ask(q)
    assert a.kind == "out_of_scope" and "DSO" in a.text


@pytest.mark.parametrize("q", IN_SCOPE)
def test_fr7_in_scope_is_not_declined(q):
    assert check_scope(q) is None


def test_nfr5_no_file_writes_or_logging_in_package():
    """Static check: the package never opens a file for writing and never logs."""
    pkg = Path(__file__).resolve().parents[1] / "h1b"
    for py in pkg.glob("*.py"):
        tree = ast.parse(py.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import) or isinstance(node, ast.ImportFrom):
                names = [a.name for a in node.names] + [getattr(node, "module", "") or ""]
                assert "logging" not in names, py.name
            if isinstance(node, ast.Call) and getattr(node.func, "attr", "") in {"write_text", "write_bytes"}:
                raise AssertionError(f"write call in {py.name}")
            if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "open":
                modes = [a.value for a in node.args[1:] if isinstance(a, ast.Constant)]
                assert not any(m and ("w" in m or "a" in m) for m in modes), py.name


# ---------- integration: real USCIS FY2026 file ----------
def test_real_file_loads_every_row(real):
    s = real.engine.repo.source
    assert s.row_count == 36631 and s.fiscal_years == (2026,)


def test_real_totals_equal_the_raw_file(real):
    con = real.engine.repo.con
    appr = con.execute("SELECT SUM(new_employment_approval + continuation_approval + change_same_employer_approval"
                       " + new_concurrent_approval + change_of_employer_approval + amended_approval)"
                       " FROM filing_record").fetchone()[0]
    deni = con.execute("SELECT SUM(new_employment_denial + continuation_denial + change_same_employer_denial"
                       " + new_concurrent_denial + change_of_employer_denial + amended_denial)"
                       " FROM filing_record").fetchone()[0]
    assert (appr, deni) == (168205, 5021)


def test_real_apple_counts_over_999(real):
    a = real.engine.lookup("Apple Inc")
    assert a.records[0]["approvals"] == 2381 and a.records[0]["denials"] == 25


def test_real_microsoft(real):
    a = real.engine.lookup("Microsoft Corporation")
    assert (a.records[0]["approvals"], a.records[0]["denials"]) == (2273, 83)


def test_real_meta_never_matches_metal_companies(real):
    names = [e.display_name for e in real.engine.repo.search("Meta")]
    assert names and all("METAL" not in n for n in names)


def test_nfr3_lookup_latency(real):
    qs = ["Microsoft Corporation", "Apple Inc", "Meta", "Google LLC", "Amazon", "Epic Systems Corporation"] * 10
    times = []
    for q in qs:
        t = time.perf_counter(); real.ask(q); times.append(time.perf_counter() - t)
    times.sort()
    p95 = times[int(len(times) * 0.95) - 1]
    assert p95 < 0.5, f"p95 {p95:.3f}s"
