# Defect log: audit of the June 2026 prototype

Audited 17 December 2026 against `tools.py`, `app.py` and `evaluation/` at commit 3110730, using the real USCIS FY2026 file in the repository. Severity: High = gives a student a wrong sponsorship answer; Medium = weakens trust or testability; Low = maintenance.

| ID | Defect | Evidence (measured on the real file) | Severity | Fixed by |
|---|---|---|---|---|
| D-01 | Employer lookup matches substrings, not words. | "Meta" adds up 74 rows from 69 different names (AA METALS, BASF METALS ...); "GE" 2,493 rows from 2,300 names; "Intel" 134 rows; "Ford" 81 rows; "Dice" 5 rows (CODICE, ICODICE, ICE DATA INDICES ...). | High | Whole-word search in `EmployerRepository.search` (FR-1, FR-6) |
| D-02 | Counts written with a comma ("1,323") become 0. | 6 rows, 9,501 petition decisions dropped: Amazon.com Services, Apple, Cognizant, Infosys, JPMorgan Chase, TCS. "Apple Inc" returns 1,059 approvals; the true figure is 2,381. | High | Adapter parses commas; test `test_adapter_reads_comma_formatted_counts` |
| D-03 | Separate legal employers are added together silently. | "Amazon" adds 24 rows from 9 separate legal employers into one rating; the user is never told. | High | Engine asks the user to choose; never sums different petitioners (ADR-004) |
| D-04 | The language model writes the final numbers. | The agent's table is generated text; nothing checks it against the tool output. | High | Grounding check on every answer (FR-4, ADR-001) |
| D-05 | No citation of file or release. | Answers say "FY2026" only. | Medium | Citation with file, SHA-256 and date added (FR-5, NFR-4) |
| D-06 | The evaluation measured expectations, not data. | README treats "Dice: 13 approvals" as a correct finding; 5 of those 13 come from CODICE, ICODICE and ICE DATA INDICES (D-01). DICE IT SOLUTIONS alone has 8. `results.json` still reports an old 100% score. | Medium | Independent recount and stratified sample (NFR-1) |
| D-07 | No automated tests. | No test files; nothing runs on commit. | Medium | 67 pytest tests and a CI workflow (NFR-6) |
| D-08 | Strategy advice drifts into immigration advice. | The system prompt asks the model to advise on cap-exempt paths and OPT timing. | Medium | Scope guard declines legal and personal-case questions (FR-7) |
| D-09 | Résumé text (up to 10,000 characters) is sent to an external model. | `analyze_resume` output goes into the prompt. | Medium | Rebuild stores and sends no personal data (NFR-5) |
| D-10 | App crashes without API keys. | `st.secrets[...]` with no fallback. | Low | Rebuild runs with no keys; the language model is optional |

Found during the rebuild (by the tests, not the audit):

| ID | Defect | How it was found | Fixed |
|---|---|---|---|
| R-01 | "What happens if I lose status?" and "How many unemployment days do I have left?" were not declined. | Out-of-scope test set, 2 of 20 failed on first run. | Scope rule added; 20 of 20 pass. |
| R-02 | "Apple Inc in 2026" kept the word "in" in the employer name. | Smoke test of the parser. | Trailing prepositions removed; parser test added. |

Withdrawn: a suspected defect where blank (suppressed) names would match the word "nan" was not reproduced on the current pandas version, so it is not listed.
