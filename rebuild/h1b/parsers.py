"""Question parsers (Strategy pattern).

Both strategies return a validated QuerySpec and nothing else. The
rule-based parser is the default and is fully tested. The Groq parser
is optional: it runs only when GROQ_API_KEY is set, and its output goes
through the same validate() as the rule-based parser's.
"""
from __future__ import annotations

import json
import os
import re
from typing import Protocol

from .scope import check_scope
from .spec import QuerySpec, SpecError

STATE_NAMES = {
    "alabama": "AL", "alaska": "AK", "arizona": "AZ", "arkansas": "AR", "california": "CA",
    "colorado": "CO", "connecticut": "CT", "delaware": "DE", "district of columbia": "DC",
    "washington dc": "DC", "washington d c": "DC", "florida": "FL", "georgia": "GA", "hawaii": "HI",
    "idaho": "ID", "illinois": "IL", "indiana": "IN", "iowa": "IA", "kansas": "KS", "kentucky": "KY",
    "louisiana": "LA", "maine": "ME", "maryland": "MD", "massachusetts": "MA", "michigan": "MI",
    "minnesota": "MN", "mississippi": "MS", "missouri": "MO", "montana": "MT", "nebraska": "NE",
    "nevada": "NV", "new hampshire": "NH", "new jersey": "NJ", "new mexico": "NM", "new york": "NY",
    "north carolina": "NC", "north dakota": "ND", "ohio": "OH", "oklahoma": "OK", "oregon": "OR",
    "pennsylvania": "PA", "rhode island": "RI", "south carolina": "SC", "south dakota": "SD",
    "tennessee": "TN", "texas": "TX", "utah": "UT", "vermont": "VT", "virginia": "VA",
    "washington state": "WA", "west virginia": "WV", "wisconsin": "WI", "wyoming": "WY",
}
INDUSTRIES = {
    "tech": "51", "technology": "51", "information": "51", "software": "51",
    "consulting": "54", "professional services": "54", "professional": "54",
    "health": "62", "healthcare": "62", "health care": "62", "hospital": "62",
    "finance": "52", "financial": "52", "banking": "52", "insurance": "52",
    "manufacturing": "31-33", "education": "61", "university": "61", "universities": "61",
    "retail": "44-45", "construction": "23",
}


class QuestionParser(Protocol):
    name: str

    def parse(self, question: str) -> QuerySpec: ...


def _find_state(q: str) -> str | None:
    for name in sorted(STATE_NAMES, key=len, reverse=True):
        if re.search(rf"\b{name}\b", q):
            return STATE_NAMES[name]
    m = re.search(r"\bin ([A-Z]{2})\b", q.upper())
    if m and m.group(1) not in {"IN", "OF", "TO", "AT", "OR", "ON"}:
        return m.group(1)
    return None


def _find_industry(q: str) -> str | None:
    for word in sorted(INDUSTRIES, key=len, reverse=True):
        if re.search(rf"\b{word}\b", q):
            return INDUSTRIES[word]
    return None


def _find_year(q: str) -> int | None:
    m = re.search(r"\b(?:fy\s?)?(20\d{2})\b", q)
    return int(m.group(1)) if m else None


def _strip_names(text: str) -> str:
    text = re.sub(r"\b(fy\s?)?20\d{2}\b", " ", text, flags=re.I)
    text = re.sub(r"\s+", " ", text).strip(" ?.!,")
    # drop a trailing preposition left behind, e.g. "Apple Inc in"
    return re.sub(r"(\s+\b(in|for|during|at|from|of|by)\b)+$", "", text, flags=re.I).strip(" ?.!,")


class RuleBasedParser:
    name = "rule-based"

    def parse(self, question: str) -> QuerySpec:
        reason = check_scope(question)
        if reason:
            return QuerySpec(intent="out_of_scope", reason=reason).validate()
        q = question.strip().lower()
        year = _find_year(q)

        m = re.match(r"^(?:rank|compare)\s*:?\s*(.+)$", q)
        if m:
            names = [n for n in re.split(r",|\band\b|\bvs\.?\b|\bversus\b|;", question[len(question) - len(m.group(1)):]) if n.strip()]
            names = [_strip_names(n) for n in names if _strip_names(n)]
            return QuerySpec(intent="rank", employers=names[:20], fiscal_year=year).validate()

        m = re.search(r"\btop\s*(\d+)?\b.*\b(employers?|sponsors?|companies)\b", q)
        if m:
            limit = int(m.group(1)) if m.group(1) else 10
            return QuerySpec(intent="top", state=_find_state(q), naics_sector=_find_industry(q),
                             fiscal_year=year, limit=min(max(limit, 1), 50)).validate()

        patterns = [
            r"^(?:does|did|has|have)\s+(.+?)\s+(?:sponsor|sponsored|file|filed)\b",
            r"\bhow many\b.*?\b(?:at|for|by|from)\s+(.+)$",
            r"^(?:look\s*up|lookup|show(?: me)?|check|search(?: for)?)\s+(.+)$",
            r"\b(?:sponsorship|h-?1b)\s+(?:record|history|data)\s+(?:of|for)\s+(.+)$",
        ]
        for p in patterns:
            m = re.search(p, q)
            if m:
                start = q.find(m.group(1))
                name = _strip_names(question[start:start + len(m.group(1))])
                name = re.sub(r"\b(h-?1b|visas?|petitions?|sponsorship|approvals?)\b", " ", name, flags=re.I)
                name = re.sub(r"\s+", " ", name).strip(" ?.!,")
                if name:
                    return QuerySpec(intent="lookup", employers=[name], fiscal_year=year).validate()
        # A bare name is treated as a lookup.
        if len(q.split()) <= 6 and not re.search(r"\b(what|why|how|when|where|who)\b", q):
            return QuerySpec(intent="lookup", employers=[_strip_names(question)], fiscal_year=year).validate()
        return QuerySpec(intent="unknown").validate()


_GROQ_PROMPT = """Convert the user's question about U.S. H-1B employer data into JSON with keys:
intent (one of lookup, rank, top, out_of_scope, unknown), employers (list of strings),
state (two-letter code or null), naics_sector (one of 11,21,22,23,31-33,42,44-45,48-49,51,52,53,54,55,56,61,62,71,72,81,92 or null),
fiscal_year (integer or null), limit (1-50), reason (string).
Questions asking for legal advice or predictions about a person's case are out_of_scope.
Return only JSON. Never include counts or rates."""


class GroqParser:
    """Optional. The model returns a spec, never an answer (ADR-001)."""
    name = "groq"

    def __init__(self, api_key: str | None = None, model: str = "openai/gpt-oss-120b") -> None:
        self.api_key = api_key or os.environ.get("GROQ_API_KEY")
        self.model = model
        self.fallback = RuleBasedParser()

    def parse(self, question: str) -> QuerySpec:
        reason = check_scope(question)  # the guard runs before any model call
        if reason or not self.api_key:
            return self.fallback.parse(question)
        try:
            from groq import Groq
            resp = Groq(api_key=self.api_key).chat.completions.create(
                model=self.model,
                messages=[{"role": "system", "content": _GROQ_PROMPT}, {"role": "user", "content": question}],
                response_format={"type": "json_object"},
            )
            data = json.loads(resp.choices[0].message.content)
            allowed = {"intent", "employers", "state", "naics_sector", "fiscal_year", "limit", "reason"}
            return QuerySpec(**{k: v for k, v in data.items() if k in allowed}).validate()
        except (SpecError, ValueError, TypeError, KeyError, ImportError, Exception):
            return self.fallback.parse(question)
