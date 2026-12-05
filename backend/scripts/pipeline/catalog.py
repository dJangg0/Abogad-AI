"""The MVP seed corpus (HANDOFF.md, section 3): which statutes to load and where each comes from.

Sources
- "repacts": Republic Acts with plain-English summaries (repacts_with_summary.parquet).
- "consolidated": any document in consolidated.parquet, matched by basename.
- "lawphil": the full 1987 Constitution from lawphil.net. The copy in the BetterGov.PH
  dataset is missing Articles II and VIII-XVIII, so it is not used.

Slugs follow the handoff: "1987-const", "rpc", "civil-code", "labor-code", "ra-10173", ...
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

Source = Literal["repacts", "consolidated", "lawphil"]

CONSTITUTION_URL = "https://lawphil.net/consti/cons1987.html"


@dataclass(frozen=True)
class LawSpec:
    slug: str
    code_number: str  # shown to users, e.g. "Republic Act No. 10173"
    title: str
    category: str
    source: Source
    basename: str | None = None  # dataset basename, e.g. "ra_10173_2012"


MVP_LAWS: tuple[LawSpec, ...] = (
    LawSpec("1987-const", "1987 Constitution", "1987 Constitution of the Republic of the Philippines",
            "Constitutional", "lawphil"),
    LawSpec("rpc", "Act No. 3815", "Revised Penal Code", "Criminal", "consolidated", "act_3815_1930"),
    LawSpec("civil-code", "Republic Act No. 386", "Civil Code of the Philippines", "Civil",
            "repacts", "ra_386_1949"),
    LawSpec("labor-code", "Presidential Decree No. 442", "Labor Code of the Philippines", "Labor",
            "consolidated", "pd_442_1974"),
    LawSpec("ra-10173", "Republic Act No. 10173", "Data Privacy Act of 2012", "Special Penal",
            "repacts", "ra_10173_2012"),
    LawSpec("ra-10175", "Republic Act No. 10175", "Cybercrime Prevention Act of 2012", "Special Penal",
            "repacts", "ra_10175_2012"),
    LawSpec("ra-9262", "Republic Act No. 9262", "Anti-Violence Against Women and Their Children Act of 2004",
            "Special Penal", "repacts", "ra_9262_2004"),
    LawSpec("ra-11313", "Republic Act No. 11313", "Safe Spaces Act (Bawal Bastos Law)", "Special Penal",
            "repacts", "ra_11313_2019"),
    LawSpec("ra-7394", "Republic Act No. 7394", "The Consumer Act of the Philippines", "Commercial",
            "repacts", "ra_7394_1992"),
    LawSpec("ra-11232", "Republic Act No. 11232", "Revised Corporation Code of the Philippines", "Commercial",
            "repacts", "ra_11232_2019"),
)
