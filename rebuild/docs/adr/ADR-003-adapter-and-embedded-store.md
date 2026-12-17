# ADR-003: A source adapter and an embedded DuckDB store

Status: accepted, 17 December 2026 (proposed in October)

## Context
The USCIS file is UTF-16 and tab-separated, writes large counts with commas, and has changed layout before (the FY2026 file has six petition categories). The prototype read it with pandas and silently turned "1,323" into 0 (D-02).

## Options
1. pandas in memory, columns used by name everywhere (prototype).
2. PostgreSQL.
3. One Adapter that maps USCIS columns to a canonical schema, feeding an in-memory DuckDB store behind a Repository.

## Decision
Option 3. `USCISFileAdapter` validates the layout, parses counts strictly and records a SHA-256 of the file. `EmployerRepository` is the only component that queries the store. DuckDB gives SQL with no server.

## Consequences
A new USCIS layout means one new adapter, not changes across the code. Load takes about 1.5 seconds; questions take milliseconds. The store is rebuilt at start-up, so nothing is written to disk.
