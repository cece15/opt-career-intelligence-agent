"""USCIS Source Adapter (Adapter pattern).

Turns a USCIS H-1B Employer Data Hub export into canonical FilingRow
records. The rest of the system never sees USCIS column names, so a
change in the file layout is absorbed here and nowhere else (ADR-003).
"""
from __future__ import annotations

import csv
import hashlib
import io
from dataclasses import dataclass
from pathlib import Path

# The six petition categories in the FY2026 file. Each has an approval
# and a denial column.
CATEGORIES = (
    "new_employment",
    "continuation",
    "change_same_employer",
    "new_concurrent",
    "change_of_employer",
    "amended",
)

_FY2026_COLUMNS = {
    "Fiscal Year": "fiscal_year",
    "Employer (Petitioner) Name": "employer_name",
    "Tax ID": "tax_id_last4",
    "Industry (NAICS) Code": "naics",
    "Petitioner City": "city",
    "Petitioner State": "state",
    "Petitioner Zip Code": "zip",
    "New Employment Approval": "new_employment_approval",
    "New Employment Denial": "new_employment_denial",
    "Continuation Approval": "continuation_approval",
    "Continuation Denial": "continuation_denial",
    "Change with Same Employer Approval": "change_same_employer_approval",
    "Change with Same Employer Denial": "change_same_employer_denial",
    "New Concurrent Approval": "new_concurrent_approval",
    "New Concurrent Denial": "new_concurrent_denial",
    "Change of Employer Approval": "change_of_employer_approval",
    "Change of Employer Denial": "change_of_employer_denial",
    "Amended Approval": "amended_approval",
    "Amended Denial": "amended_denial",
}

COUNT_FIELDS = tuple(f"{c}_{k}" for c in CATEGORIES for k in ("approval", "denial"))


class SchemaError(ValueError):
    """The file does not have the columns this adapter knows."""


@dataclass(frozen=True)
class SourceFile:
    file_name: str
    sha256: str
    fiscal_years: tuple[int, ...]
    row_count: int
    retrieved_note: str


@dataclass(frozen=True)
class FilingRow:
    line: int
    fiscal_year: int
    employer_name: str  # as published; "" when USCIS suppressed it
    tax_id_last4: str
    naics: str
    city: str
    state: str
    zip: str
    counts: tuple[int, ...]  # in COUNT_FIELDS order

    def count(self, field: str) -> int:
        return self.counts[COUNT_FIELDS.index(field)]


def _to_int(value: str, line: int, column: str) -> int:
    text = (value or "").strip().replace(",", "")
    if text == "":
        return 0
    try:
        number = int(text)
    except ValueError as exc:
        raise SchemaError(f"line {line}: '{column}' is not a whole number: {value!r}") from exc
    if number < 0:
        raise SchemaError(f"line {line}: '{column}' is negative")
    return number


class USCISFileAdapter:
    """Reads a Data Hub export (UTF-16, tab-separated)."""

    def __init__(self, path: str | Path, retrieved_note: str = "") -> None:
        self.path = Path(path)
        self.retrieved_note = retrieved_note

    def load(self) -> tuple[SourceFile, list[FilingRow]]:
        raw = self.path.read_bytes()
        digest = hashlib.sha256(raw).hexdigest()
        text = raw.decode("utf-16")
        reader = csv.DictReader(io.StringIO(text), delimiter="\t")
        header = [h.strip() for h in (reader.fieldnames or [])]
        missing = [c for c in _FY2026_COLUMNS if c not in header]
        if missing:
            raise SchemaError(f"unknown file layout; missing columns: {missing}")
        reader.fieldnames = header

        rows: list[FilingRow] = []
        for i, rec in enumerate(reader, start=1):
            m = {_FY2026_COLUMNS[k]: (rec.get(k) or "").strip() for k in _FY2026_COLUMNS}
            counts = tuple(
                _to_int(m[f], i, f) for f in COUNT_FIELDS
            )
            rows.append(
                FilingRow(
                    line=i,
                    fiscal_year=_to_int(m["fiscal_year"], i, "fiscal_year"),
                    employer_name=m["employer_name"],
                    tax_id_last4=m["tax_id_last4"],
                    naics=m["naics"],
                    city=m["city"],
                    state=m["state"],
                    zip=m["zip"],
                    counts=counts,
                )
            )
        years = tuple(sorted({r.fiscal_year for r in rows}))
        source = SourceFile(
            file_name=self.path.name,
            sha256=digest,
            fiscal_years=years,
            row_count=len(rows),
            retrieved_note=self.retrieved_note,
        )
        return source, rows
