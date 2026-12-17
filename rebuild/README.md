# OPT Career Intelligence Agent 2.0 (SE 511 rebuild)

Cynthia Mutua · CIS 611/SE 511 Introduction to Software Engineering · Fall 2026 · Path 1: Application Development

A grounded rebuild of the H-1B sponsorship lookup in the prototype one folder up. It answers one question for international students: has this employer sponsored H-1B petitions, and how consistently? Every number comes from the USCIS H-1B Employer Data Hub FY2026 file and carries its source. The tool does not give legal or immigration advice.

## Run it
```
pip install -r rebuild/requirements.txt
streamlit run rebuild/app.py        # web interface
cd rebuild && python -m pytest -q   # 68 tests
python evaluation/run_evaluation.py # accuracy evaluation
```
No API keys are needed. Set `GROQ_API_KEY` to try the optional model parser.

## What's here
- `h1b/` the system: `adapter.py` (Adapter), `normalizer.py`, `repository.py` (Repository over DuckDB), `engine.py` (Query Engine and Router, Strategy), `parsers.py`, `spec.py`, `composer.py` (grounding check), `scope.py`
- `tests/` unit and integration tests on a fixture and on the real file
- `evaluation/` full independent recount, stratified sample of 50, prototype comparison, latency; results in `evaluation/results/`
- `docs/` requirements, defect log, ADRs, traceability, UML (`docs/uml`), project management, backlog

## Results (17 December 2026)
- 68 of 68 tests pass, locally and in GitHub Actions.
- Independent recount: 0 mismatches across all 32,838 employers; every one of 36,631 rows accounted for.
- Stratified sample of 50 employers: 50 agree (100%).
- Median answer time 12.1 ms, 95th percentile 29.5 ms.

## Limits
Only FY2026 is loaded. The sample was checked against an independent recount of the file, not by hand on the USCIS website. USCIS does not state the release quarter in the file. Brands with several legal entities (Amazon has nine) are shown separately and not added together.

The June 2026 prototype and its history are kept one folder up; its two data bugs found by the audit (D-01, D-02) were fixed there on 17 December 2026.

## Author
Cynthia Mutua, CIS 611/SE 511, Grand Valley State University, Fall 2026. MIT License.

Acknowledgement: developed with AI pair-programming assistance (Claude, Anthropic). Requirements, design decisions and verification by the author.
