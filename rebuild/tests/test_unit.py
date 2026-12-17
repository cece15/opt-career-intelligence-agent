"""Unit tests on a small fixture file. IDs refer to docs/requirements.md."""
import pytest

from h1b.adapter import SchemaError, USCISFileAdapter
from h1b.composer import GroundingError, check_grounding
from h1b.engine import compose_with_model
from h1b.normalizer import employer_key, normalize_name, split_dba
from h1b.parsers import GroqParser, RuleBasedParser
from h1b.repository import Filters
from h1b.spec import QuerySpec, SpecError


# ---------- Adapter (ADR-003) ----------
def test_adapter_reads_comma_formatted_counts(small):
    # D-02: the prototype turned "1,323" into 0
    a = small.engine.lookup("Big Sponsor Corp")
    assert a.records[0]["approvals"] == 1323


def test_adapter_rejects_unknown_layout(tmp_path):
    p = tmp_path / "bad.csv"
    p.write_bytes("Fiscal Year\tEmployer\n2026\tX\n".encode("utf-16"))
    with pytest.raises(SchemaError):
        USCISFileAdapter(p).load()


def test_adapter_records_checksum_and_years(small):
    s = small.engine.repo.source
    assert len(s.sha256) == 64 and s.fiscal_years == (2026,) and s.row_count == 8


# ---------- Normalizer (FR-6, ADR-004) ----------
@pytest.mark.parametrize("raw,expected", [
    ("AIM INTELLIGENT MACHINES, INC.", "AIM INTELLIGENT MACHINES"),
    ("AIM INTELLIGENT MACHINES INC", "AIM INTELLIGENT MACHINES"),
    ("Acme L L C", "ACME"),
    ("JPMORGAN CHASE & CO", "JPMORGAN CHASE AND"),
    ("HAIER US APPLIANCE SOLUTIONS INC DBA GE APPLIANCES", "HAIER US APPLIANCE SOLUTIONS"),
])
def test_normalize_name(raw, expected):
    assert normalize_name(raw) == expected


def test_split_dba():
    assert split_dba("X LLC D/B/A Y") == ("X LLC", "Y")


def test_identity_needs_name_and_tax_id():
    assert employer_key("AIM INC", "1111") != employer_key("BETA INC", "1111")


def test_fr6_two_offices_two_spellings_are_one_employer(small):
    a = small.engine.lookup("AIM Intelligent Machines")
    rec = a.records[0]
    assert a.kind == "lookup" and rec["approvals"] == 6 and rec["denials"] == 1 and rec["rows"] == 2


def test_fr6_shared_last_four_digits_stay_separate(small):
    a = small.engine.lookup("Beta Health")
    assert a.records[0]["approvals"] == 5  # not merged with AIM (also 1111)


# ---------- Whole-word matching (D-01) ----------
def test_meta_does_not_match_metals(small):
    names = [e.display_name for e in small.engine.repo.search("Meta")]
    assert names == ["META PLATFORMS INC"]


def test_trade_name_after_dba_is_searchable(small):
    assert [e.display_name for e in small.engine.repo.search("GE Appliances")] == [
        "HAIER US APPLIANCE SOLUTIONS INC DBA GE APPLIANCES"]


def test_suppressed_names_are_not_searchable(small):
    assert small.engine.repo.search("nan") == []
    assert small.engine.repo.suppressed_rows == 1


# ---------- Filters and ranking (FR-2, FR-3) ----------
def test_fr2_filter_by_state_and_sector(small):
    a = small.engine.top(Filters(state="MI", naics_sector="62"))
    assert [r["name"] for r in a.records] == ["BETA HEALTH LLC"]


def test_fr2_state_filter_splits_locations(small):
    eid = small.engine.repo.search("AIM Intelligent Machines")[0].employer_id
    assert small.engine.repo.summary([eid], Filters(state="TX"))["approvals"] == 3


def test_fr3_rank_orders_by_approvals_and_reports_unknowns(small):
    a = small.engine.rank(["Beta Health", "Big Sponsor Corp", "Nobody Here"])
    assert [r["name"] for r in a.records] == ["BIG SPONSOR CORP", "BETA HEALTH LLC"]
    assert "Nobody Here: not found" in a.text


# ---------- Citation (FR-5, NFR-4) ----------
def test_every_answer_has_a_citation(small):
    for q in ["Meta", "Rank Meta Platforms, Beta Health", "Top 5 sponsors in Michigan", "Will I get selected?", "hello there friend how are you today"]:
        a = small.ask(q)
        assert a.citation.startswith("Source: USCIS H-1B Employer Data Hub")
        assert "FY2026" in a.citation and "SHA-256" in a.citation and "fixture.csv" in a.citation
        check_grounding(a.text, a.allowed_numbers)  # every answer kind passes the grounding check


def test_lookup_and_rank_citations_give_row_counts(small):
    assert "source row" in small.ask("Meta Platforms").citation
    assert "source row" in small.ask("Rank Meta Platforms, Beta Health").citation


# ---------- Grounding (FR-4, NFR-2, ADR-001) ----------
def test_grounding_rejects_an_invented_number():
    with pytest.raises(GroundingError):
        check_grounding("Meta had 999 approvals.", {"10", "1"})


def test_engine_answers_pass_grounding(small):
    a = small.engine.lookup("Meta Platforms")
    check_grounding(a.text, a.allowed_numbers)


def test_model_rewrite_with_new_number_is_discarded(small):
    a = small.engine.lookup("Meta Platforms")
    original = a.text
    compose_with_model(a, lambda t: t + " Approval odds next year: 87%.")
    assert a.text == original


def test_model_rewrite_without_new_numbers_is_kept(small):
    a = small.engine.lookup("Meta Platforms")
    compose_with_model(a, lambda t: "In short: " + t)
    assert a.text.startswith("In short: ")


# ---------- Parser and spec validation ----------
@pytest.mark.parametrize("q,intent,employers", [
    ("Does Microsoft Corporation sponsor H-1B?", "lookup", ["Microsoft Corporation"]),
    ("How many H-1B approvals for Apple Inc in 2026?", "lookup", ["Apple Inc"]),
    ("Rank Google LLC, Meta Platforms and Oracle America", "rank", ["Google LLC", "Meta Platforms", "Oracle America"]),
    ("Top 5 sponsors in Michigan in healthcare", "top", []),
    ("Epic Systems Corporation", "lookup", ["Epic Systems Corporation"]),
])
def test_parser(q, intent, employers):
    spec = RuleBasedParser().parse(q)
    assert spec.intent == intent and spec.employers == employers


def test_parser_reads_state_sector_limit():
    s = RuleBasedParser().parse("Top 5 sponsors in Michigan in healthcare")
    assert (s.state, s.naics_sector, s.limit) == ("MI", "62", 5)


@pytest.mark.parametrize("bad", [
    QuerySpec(intent="delete_everything"),
    QuerySpec(intent="lookup"),
    QuerySpec(intent="top", state="ZZ"),
    QuerySpec(intent="top", naics_sector="99"),
    QuerySpec(intent="top", limit=500),
])
def test_spec_validation_rejects_malformed_specs(bad):
    with pytest.raises(SpecError):
        bad.validate()


def test_groq_parser_without_key_falls_back(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert GroqParser(api_key=None).parse("Does Microsoft Corporation sponsor?").intent == "lookup"
