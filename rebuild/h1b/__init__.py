"""OPT Career Intelligence Agent 2.0: grounded H-1B employer lookup."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from .adapter import USCISFileAdapter
from .engine import QueryEngine, QueryRouter
from .repository import EmployerRepository, Filters

DATA_FILE = Path(__file__).resolve().parents[2] / "h1b_employer_data.csv"
RETRIEVED_NOTE = "added to the repository on 20 June 2026"


@lru_cache(maxsize=1)
def build(path: str | None = None) -> QueryRouter:
    source, rows = USCISFileAdapter(path or DATA_FILE, RETRIEVED_NOTE).load()
    return QueryRouter(QueryEngine(EmployerRepository(source, rows)))


__all__ = ["build", "Filters", "QueryEngine", "QueryRouter", "EmployerRepository", "USCISFileAdapter"]
