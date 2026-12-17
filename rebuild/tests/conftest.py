import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from h1b import build  # noqa: E402
from h1b.adapter import USCISFileAdapter  # noqa: E402
from h1b.engine import QueryEngine, QueryRouter  # noqa: E402
from h1b.repository import EmployerRepository  # noqa: E402

HEADER = ("Line by line\tFiscal Year\tEmployer (Petitioner) Name\tTax ID\tIndustry (NAICS) Code\tPetitioner City\t"
          "Petitioner State\tPetitioner Zip Code\tNew Employment Approval\tNew Employment Denial\tContinuation Approval\t"
          "Continuation Denial\tChange with Same Employer Approval\tChange with Same Employer Denial\t"
          "New Concurrent Approval\tNew Concurrent Denial\tChange of Employer Approval\tChange of Employer Denial\t"
          "Amended Approval\tAmended Denial")

# A small fixture file with every hard case the real file has.
FIXTURE_ROWS = [
    # same employer, two offices, two spellings -> one employer (FR-6)
    "1\t2026\tAIM INTELLIGENT MACHINES INC\t1111\t54 - Professional, Scientific, and Technical Services\tDETROIT\tMI\t48201\t1\t0\t2\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    "2\t2026\tAIM INTELLIGENT MACHINES, INC.\t1111\t54 - Professional, Scientific, and Technical Services\tAUSTIN\tTX\t78701\t3\t1\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    # same last four digits, different employer -> must stay separate
    "3\t2026\tBETA HEALTH LLC\t1111\t62 - Health Care and Social Assistance\tLANSING\tMI\t48933\t5\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    # whole-word trap: METALS must not match "Meta"
    "4\t2026\tMETA PLATFORMS INC\t2222\t51 - Information\tMENLO PARK\tCA\t94025\t10\t1\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    "5\t2026\tAA METALS INC\t3333\t31-33 - Manufacturing\tHOUSTON\tTX\t77001\t2\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    # comma-formatted count, as USCIS writes counts over 999
    "6\t2026\tBIG SPONSOR CORP\t4444\t54 - Professional, Scientific, and Technical Services\tSEATTLE\tWA\t98101\t\"1,323\"\t8\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
    # USCIS suppressed the name
    "7\t2026\t\t5555\t54 - Professional, Scientific, and Technical Services\tCANTON\tMI\t48187\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t1\t0",
    # DBA: legal name before, trade name after
    "8\t2026\tHAIER US APPLIANCE SOLUTIONS INC DBA GE APPLIANCES\t6666\t31-33 - Manufacturing\tLOUISVILLE\tKY\t40225\t4\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0",
]


@pytest.fixture(scope="session")
def fixture_file(tmp_path_factory):
    p = tmp_path_factory.mktemp("data") / "fixture.csv"
    p.write_bytes(("\n".join([HEADER, *FIXTURE_ROWS]) + "\n").encode("utf-16"))
    return p


@pytest.fixture(scope="session")
def small(fixture_file):
    source, rows = USCISFileAdapter(fixture_file, "test fixture").load()
    return QueryRouter(QueryEngine(EmployerRepository(source, rows)))


@pytest.fixture(scope="session")
def real():
    return build()
