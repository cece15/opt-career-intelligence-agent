"""QuerySpec: the only thing a parser may produce (ADR-001).

A parser, rule-based or language-model, turns a question into a
QuerySpec. It never produces a number for the user. validate() rejects
anything outside the schema before a query runs.
"""
from __future__ import annotations

from dataclasses import dataclass, field

INTENTS = ("lookup", "rank", "top", "out_of_scope", "unknown")
NAICS_SECTORS = {
    "11", "21", "22", "23", "31-33", "42", "44-45", "48-49", "51", "52", "53",
    "54", "55", "56", "61", "62", "71", "72", "81", "92",
}
US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "DC", "FL", "GA", "HI", "ID", "IL", "IN",
    "IA", "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH",
    "NJ", "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT",
    "VT", "VA", "WA", "WV", "WI", "WY", "PR", "GU", "VI", "AS", "MP",
}


class SpecError(ValueError):
    pass


@dataclass
class QuerySpec:
    intent: str
    employers: list[str] = field(default_factory=list)
    state: str | None = None
    naics_sector: str | None = None
    fiscal_year: int | None = None
    limit: int = 10
    reason: str = ""  # why a question was declined, for out_of_scope

    def validate(self) -> "QuerySpec":
        if self.intent not in INTENTS:
            raise SpecError(f"unknown intent {self.intent!r}")
        if self.state is not None and self.state.upper() not in US_STATES:
            raise SpecError(f"unknown state {self.state!r}")
        if self.naics_sector is not None and self.naics_sector not in NAICS_SECTORS:
            raise SpecError(f"unknown NAICS sector {self.naics_sector!r}")
        if self.fiscal_year is not None and not (2009 <= int(self.fiscal_year) <= 2100):
            raise SpecError("fiscal year out of range")
        if not (1 <= int(self.limit) <= 50):
            raise SpecError("limit must be 1-50")
        if self.intent in ("lookup", "rank") and not self.employers:
            raise SpecError(f"{self.intent} needs at least one employer name")
        if self.intent == "lookup" and len(self.employers) != 1:
            raise SpecError("lookup takes exactly one employer")
        if any(len(e) > 120 for e in self.employers):
            raise SpecError("employer name too long")
        if self.state:
            self.state = self.state.upper()
        return self
