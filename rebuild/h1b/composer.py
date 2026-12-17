"""Answer Composer with the grounding check (FR-4, FR-5, NFR-2, ADR-001).

Every answer carries a citation. Before an answer leaves the system,
every number in its text is compared with the numbers the query
actually returned. One unknown number and the answer is rejected.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

_NUMBER = re.compile(r"(?<![A-Za-z])\d[\d,]*(?:\.\d+)?")


@dataclass
class Answer:
    text: str
    citation: str
    kind: str  # lookup | rank | top | choose | not_found | out_of_scope | unknown
    records: list[dict] = field(default_factory=list)
    allowed_numbers: set[str] = field(default_factory=set)
    grounded: bool = True


class GroundingError(ValueError):
    pass


def numbers_in(text: str) -> list[str]:
    return [n.replace(",", "") for n in _NUMBER.findall(text)]


def allowed_from(values) -> set[str]:
    out: set[str] = set()
    for v in values:
        if v is None:
            continue
        if isinstance(v, float):
            out.add(f"{v:.1f}")
            if v == int(v):
                out.add(str(int(v)))
        elif isinstance(v, int):
            out.add(str(v))
        else:
            out.update(numbers_in(str(v)))
    return out


def check_grounding(text: str, allowed: set[str]) -> None:
    unknown = [n for n in numbers_in(text) if n not in allowed]
    if unknown:
        raise GroundingError(f"numbers not in the retrieved records: {sorted(set(unknown))}")


def fmt(n: int) -> str:
    return f"{n:,}"
