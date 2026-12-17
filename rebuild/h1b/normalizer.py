"""Employer Normalizer.

Decides when two USCIS rows belong to the same employer (FR-6, ADR-004).

Identity rule: two rows are one employer when their normalized legal
names are equal AND their tax ID last four digits are equal. Neither
part is enough alone: in the FY2026 file 33,586 published names share
only 9,630 distinct last-four values, so the digits collide constantly,
and some names appear with more than one tax ID.
"""
from __future__ import annotations

import re

_LEGAL_SUFFIXES = {
    "INC", "INCORPORATED", "LLC", "L L C", "LLP", "LP", "LTD", "LIMITED",
    "CORP", "CORPORATION", "CO", "COMPANY", "PC", "PLLC", "PA", "NA",
}
_DBA = re.compile(r"\b(?:D\s*/?\s*B\s*/?\s*A|DOING BUSINESS AS)\b")


def _clean(text: str) -> str:
    text = text.upper().replace("&", " AND ")
    text = re.sub(r"[^A-Z0-9 ]+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_dba(name: str) -> tuple[str, str | None]:
    """'X LLC DBA Y' -> ('X LLC', 'Y')."""
    upper = (name or "").upper()
    m = _DBA.search(upper)
    if not m:
        return name.strip(), None
    legal = name[: m.start()].strip(" ,.-")
    trade = name[m.end():].strip(" ,.-")
    return legal, (trade or None)


def normalize_name(name: str) -> str:
    """Canonical comparison form of a legal name.

    'AIM INTELLIGENT MACHINES, INC.' and 'AIM INTELLIGENT MACHINES INC'
    both become 'AIM INTELLIGENT MACHINES'.
    """
    legal, _ = split_dba(name or "")
    words = _clean(legal).split()
    # Collapse spelled-out initials such as "L L C" before stripping suffixes.
    joined = " ".join(words)
    for spaced, solid in (("L L C", "LLC"), ("L L P", "LLP"), ("U S A", "USA"), ("U S", "US")):
        joined = re.sub(rf"\b{spaced}\b", solid, joined)
    words = joined.split()
    while words and words[-1] in _LEGAL_SUFFIXES:
        words.pop()
    return " ".join(words)


def tokens(text: str) -> list[str]:
    return normalize_name(text).split()


def employer_key(name: str, tax_id_last4: str) -> tuple[str, str]:
    return normalize_name(name), (tax_id_last4 or "").strip()
