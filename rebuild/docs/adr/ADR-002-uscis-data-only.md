# ADR-002: Answer from USCIS data only; no web search this term

Status: accepted, 22 October 2026 (draft), confirmed 17 December 2026

## Context
The prototype used Tavily web search for job postings. Web results cannot be cited to a fixed record, and job boards post on behalf of other companies.

## Options
1. Keep web search beside the USCIS lookup.
2. USCIS data only.

## Decision
Option 2, as the proposal's scope set out.

## Consequences
The rebuild cannot find open jobs. Every answer can be traced to a USCIS file. The prototype keeps its job search, unchanged, beside the rebuild.
