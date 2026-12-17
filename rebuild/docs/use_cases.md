# Use cases

Actors: Student (primary), Advisor (secondary, same use cases), Maintainer. Diagram: `uml/usecase.png`.

## UC-1 Look up employer
- **Actor:** Student or Advisor
- **Precondition:** the USCIS file is loaded.
- **Main flow:** 1. The user enters an employer name. 2. The system finds employers whose names contain every word of the query as whole words. 3. If exactly one employer matches by normalized name, the system shows its approvals and denials in each of the six petition categories, its approval rate, the spellings that were combined, and the citation.
- **Alternate flows:** 2a. No employer matches: the system says the employer may not have filed or may file under a different legal name. 3a. Several employers match: the system lists each petitioner with its tax ID ending and number of locations; the user chooses one. The system never adds different petitioners together. 3b. Exactly one employer matches by whole words but not by full name: the system shows it and says it was the only match.
- **Extension point:** UC-4 Filter by fiscal year, state, industry.
- **Postcondition:** nothing about the user is stored.

## UC-2 Rank target list
- **Actor:** Student or Advisor
- **Precondition:** the USCIS file is loaded.
- **Main flow:** 1. The user enters a list of employer names. 2. For each name, the system resolves one employer (exact normalized name, or the only whole-word match). 3. The system ranks the resolved employers by total approvals, then approval rate, and shows the citation with the number of source rows used.
- **Alternate flows:** 2a. A name matches no employer: it is listed under "Not ranked: not found". 2b. A name matches several employers: it is listed under "Not ranked" with the number of matches, and the user is asked to be more specific. Names are never dropped silently.
- **Postcondition:** nothing about the user is stored.

## UC-3 Ask in plain language
- **Actor:** Student or Advisor
- **Precondition:** the USCIS file is loaded.
- **Main flow:** 1. The user types a question. 2. The scope guard checks the question. 3. The parser turns it into a QuerySpec, which is validated. 4. The router runs the spec as UC-1, UC-2 or a top-employers list. 5. The composer drafts the answer; the grounding check confirms every number in it appears in the records the query returned. 6. The system shows the answer and its citation.
- **Alternate flows:** 2a. The question asks for legal advice, a prediction or advice on a personal case: the system declines, says why, and refers the user to a Designated School Official or an immigration attorney (extension: Decline out-of-scope question). 3a. The spec fails validation or the optional model parser fails: the rule-based parser is used. 3b. The question is not understood: the system explains the three kinds of question it can answer. 5a. A model rewrite introduces a number not in the records: the rewrite is discarded and the template answer is shown.
- **Postcondition:** nothing about the user is stored.

## UC-4 Filter by fiscal year, state, industry
Extends UC-1 and the top-employers list. The user sets any of fiscal year, state and NAICS sector; totals include only matching rows.

## UC-5 Ingest USCIS release
- **Actor:** Maintainer
- **Main flow:** 1. The maintainer places a USCIS Data Hub export in the repository. 2. The adapter validates the layout, parses every count and records a SHA-256 fingerprint. 3. The normalizer groups rows into employers; the repository builds the store.
- **Alternate flow:** 2a. The layout is unknown: loading stops with a schema error naming the missing columns.
