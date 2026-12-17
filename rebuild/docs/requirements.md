# Requirements specification (baselined 17 December 2026)

Source: the proposal of 24 September 2026, refined by the defect audit (docs/defect_log.md) and the real FY2026 file. Changes from the proposal are listed at the end with their date and reason.

## Functional requirements

| ID | Requirement | Rationale | Acceptance criterion | Tests | Status |
|---|---|---|---|---|---|
| FR-1 | Look up an employer and show its approvals and denials in each of the six USCIS petition categories. | The core question a student asks. | Totals for each sampled employer equal an independent recount of the source rows. | `test_real_apple_counts_over_999`, `test_real_microsoft`, evaluation sample | Met |
| FR-2 | Filter by fiscal year, state and industry (NAICS sector). | Students search where they want to live and work. | Filters change the totals to only the matching rows. | `test_fr2_filter_by_state_and_sector`, `test_fr2_state_filter_splits_locations` | Met (only FY2026 is loaded) |
| FR-3 | Rank a list of employers by sponsorship history. | Students compare a shortlist. | Ordered by approvals; unknown or ambiguous names reported, never dropped. | `test_fr3_rank_orders_by_approvals_and_reports_unknowns` | Met |
| FR-4 | Answer plain-language questions using only retrieved records. | A fluent model can state numbers it was never given. | Every number in an answer appears in that query's records. | `test_grounding_rejects_an_invented_number`, `test_model_rewrite_with_new_number_is_discarded` | Met |
| FR-5 | Cite the source on every answer. | The student must be able to check the figure. | Every answer names the file, fiscal year and SHA-256; lookup and rank answers also give the number of source rows used. | `test_every_answer_has_a_citation`, `test_lookup_and_rank_citations_give_row_counts` | Met |
| FR-6 | Combine an employer's rows across locations and name spellings into one record, and never merge different employers. | One company appears on many rows; the last four tax digits collide. | Two offices with two spellings resolve to one record; two employers sharing tax digits stay separate. | `test_fr6_two_offices_two_spellings_are_one_employer`, `test_fr6_shared_last_four_digits_stay_separate` | Met |
| FR-7 | Decline out-of-scope questions and explain why. | The tool must not give legal advice or predict a person's case. | All 20 prompts in the out-of-scope set are declined; in-scope prompts are not. | `test_fr7_out_of_scope_is_declined` (20), `test_fr7_in_scope_is_not_declined` (5) | Met |

## Non-functional requirements

| ID | Requirement | Measure | Result | Status |
|---|---|---|---|---|
| NFR-1 | Accuracy: at least 95% agreement on a 50-employer sample. | Stratified sample of 50; an employer agrees only if approvals and denials both match exactly. | 50 / 50 (100%); plus 0 mismatches across all 32,838 employers in the full recount. | Met against the source file (see SC-3) |
| NFR-2 | Grounding: every figure traces to USCIS records. | Grounding check on every answer, including declined and not-understood answers. | All answers pass; injected numbers are rejected. | Met |
| NFR-3 | Performance: answer in under 500 ms (95th percentile) once data is loaded. | 140 timed questions. | Median 12.1 ms, p95 29.5 ms; data load 1.5 s. | Met |
| NFR-4 | Freshness: every answer names the data release. | Citation content. | Every answer names the file, fiscal year, SHA-256 fingerprint and date added, which identifies the release exactly. (USCIS does not print a quarter inside the file.) | Met |
| NFR-5 | Privacy: no accounts, no personal data stored. | Static test over the package. | No logging, no file writes, no résumé input. | Met |
| NFR-6 | Maintainability: tests run on every commit. | GitHub Actions workflow. | Workflow `.github/workflows/rebuild-tests.yml` runs pytest on push. First run on 17 December passed. | Met |

## Scope changes

| ID | Date | Change | Reason |
|---|---|---|---|
| SC-1 | 17 Dec 2026 | FR-1 reports six petition categories, not "initial and continuing". | The FY2026 file uses six categories. The proposal described the older layout. |
| SC-2 | 17 Dec 2026 | FR-2 fiscal-year filter works, but only FY2026 is loaded. | One file in the repository; multi-year ingestion moved to future work. |
| SC-3 | 17 Dec 2026 | NFR-1 is verified against an independent recount of the source file, not by hand on the Hub website. | The build environment cannot reach uscis.gov. The sample file `evaluation/results/sample_50.csv` lists every source line so a person can check it on the Hub. |
| SC-4 | 17 Dec 2026 | Plain-language parsing is rule-based by default; the Groq model is optional. | Makes the system testable and usable without an API key; the grounding design works for both. |
| SC-5 | 17 Dec 2026 | The weekly effort log and cycle-time measurement in the proposal were not kept during the semester. The GitHub Projects board was set up from the backlog on 17 December; the 17 December session is logged from commit times (docs/effort_log.md). | Recorded as a process gap; see the final report, Sections 3 and 8. |
