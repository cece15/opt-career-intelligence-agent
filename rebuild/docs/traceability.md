# Traceability matrix

Requirement → design element → test → result. Test names are in `rebuild/tests/`.

| Requirement | Design element | Tests | Result |
|---|---|---|---|
| FR-1 Look up employer | `QueryEngine.lookup`, `EmployerRepository.summary` | `test_real_apple_counts_over_999`, `test_real_microsoft`, `test_adapter_reads_comma_formatted_counts`, evaluation sample | Pass; 50/50 sample |
| FR-2 Filter year, state, industry | `Filters`, `EmployerRepository._where`, `QueryEngine.top` | `test_fr2_filter_by_state_and_sector`, `test_fr2_state_filter_splits_locations`, `test_parser_reads_state_sector_limit` | Pass |
| FR-3 Rank a list | `QueryEngine.rank` | `test_fr3_rank_orders_by_approvals_and_reports_unknowns` | Pass |
| FR-4 Grounded answers | `QuerySpec.validate`, `check_grounding`, `compose_with_model` (ADR-001) | `test_grounding_rejects_an_invented_number`, `test_engine_answers_pass_grounding`, `test_model_rewrite_with_new_number_is_discarded`, `test_model_rewrite_without_new_numbers_is_kept`, `test_spec_validation_rejects_malformed_specs` (5) | Pass |
| FR-5 Citation | `QueryEngine.citation`, `SourceFile` | `test_every_answer_has_a_citation`, `test_lookup_and_rank_citations_give_row_counts`, `test_adapter_records_checksum_and_years` | Pass |
| FR-6 Employer identity | `normalize_name`, `split_dba`, `employer_key`, `EmployerRepository.search` (ADR-004) | `test_normalize_name` (5), `test_split_dba`, `test_identity_needs_name_and_tax_id`, `test_fr6_*` (2), `test_meta_does_not_match_metals`, `test_trade_name_after_dba_is_searchable`, `test_real_meta_never_matches_metal_companies` | Pass |
| FR-7 Out of scope | `check_scope`, `QueryRouter.run` | `test_fr7_out_of_scope_is_declined` (20), `test_fr7_in_scope_is_not_declined` (5) | Pass after fix R-01 |
| NFR-1 Accuracy | Whole pipeline | `evaluation/run_evaluation.py` (oracle + sample), `test_real_totals_equal_the_raw_file` | 0 mismatches / 32,838; 50/50 |
| NFR-2 Grounding | `check_grounding` on every answer | as FR-4 | Pass |
| NFR-3 Performance | In-memory DuckDB, token index | `test_nfr3_lookup_latency`, evaluation latency | p95 29.5 ms |
| NFR-4 Freshness | `SourceFile.sha256`, `retrieved_note` | `test_adapter_records_checksum_and_years`, `test_every_answer_has_a_citation` | Pass |
| NFR-5 Privacy | No accounts; nothing written or logged | `test_nfr5_no_file_writes_or_logging_in_package` | Pass |
| NFR-6 Maintainability | `.github/workflows/rebuild-tests.yml` | GitHub Actions run on every push (a check, not a test) | First run passed |
| Adapter robustness (ADR-003) | `USCISFileAdapter` | `test_adapter_rejects_unknown_layout`, `test_real_file_loads_every_row` | Pass |
| Parser | `RuleBasedParser`, `GroqParser` fallback | `test_parser` (5), `test_groq_parser_without_key_falls_back` | Pass |
