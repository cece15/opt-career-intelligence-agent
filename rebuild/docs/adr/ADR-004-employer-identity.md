# ADR-004: Employer identity is the normalized name plus the tax ID's last four digits

Status: accepted, 17 December 2026

## Context
USCIS identifies petitioners by a name spelling and only the last four digits of the tax ID. In the FY2026 file, 33,586 published names share 9,630 distinct last-four values, so the digits alone collide constantly. Some names appear with more than one tax ID: META PLATFORMS INC has rows under two tax IDs and one row with no tax ID published, so the tool shows three petitioner records.

## Options
1. Substring of the name (prototype, D-01).
2. Tax ID digits alone.
3. Normalized name plus tax ID digits; whole-word search; ask the user when several employers match.

## Decision
Option 3. `normalize_name` removes punctuation and legal suffixes and splits "DBA" trade names, so "AIM INTELLIGENT MACHINES, INC." and "AIM INTELLIGENT MACHINES INC" with the same digits are one employer. Different digits mean different petitioners, and the tool lists them for the user instead of adding them together.

## Consequences
The tool never merges two employers by accident. The cost is that a brand with several legal entities (Amazon has nine) needs the user to choose. Measured on the real file: 36,631 rows become 32,838 employers.
