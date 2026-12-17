# ADR-001: The language model never supplies a number

Status: accepted, 17 December 2026

## Context
In the prototype the model wrote the final table. Nothing checked its numbers against the tool output (D-04). For a student, a wrong count looks the same as a right one.

## Options
1. Let the model answer directly from tool output (prototype).
2. Retrieval over raw text, with the model summarizing.
3. The model, if used, only turns a question into a validated QuerySpec; the engine computes; a grounding check guards the final text.

## Decision
Option 3. Parsers return a `QuerySpec` that passes `validate()`. The `QueryEngine` computes every figure with SQL. Before an answer leaves the system, `check_grounding` compares every number in the text with the numbers the query returned. If a model rewrite adds a number, the template answer is kept.

## Consequences
More code (spec, validator, check), but accuracy becomes testable: the same check runs in the test suite. The model becomes optional, so the default parser is rule-based (SC-4).
