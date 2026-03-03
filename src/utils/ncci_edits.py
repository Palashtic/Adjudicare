"""
NCCI (National Correct Coding Initiative) edit tables.
Column 1/Column 2 code pairs define procedures that should not be billed
together unless an appropriate modifier is present.
MUE (Medically Unlikely Edit) defines maximum units per line per day.
"""

from dataclasses import dataclass


@dataclass
class NCCICodePair:
    column1: str          # comprehensive code
    column2: str          # component code (should not be billed with column1)
    effective_date: str
    deletion_date: str | None
    modifier_indicator: int  # 0=never allowed, 1=modifier allowed, 9=not applicable
    ptp_edit_rationale: str


@dataclass
class MUEEntry:
    cpt_code: str
    max_units: int
    mue_rationale: str  # A=anatomic, C=code descriptor, D=date of service, P=CMS policy


NCCI_PTP_EDITS: list[NCCICodePair] = [
    # E&M bundling
    NCCICodePair("99215", "99213", "2020-01-01", None, 0, "Mutually exclusive E&M levels"),
    NCCICodePair("99215", "99214", "2020-01-01", None, 0, "Mutually exclusive E&M levels"),
    NCCICodePair("99214", "99213", "2020-01-01", None, 0, "Mutually exclusive E&M levels"),
    NCCICodePair("99205", "99204", "2020-01-01", None, 0, "Mutually exclusive E&M levels"),
    NCCICodePair("99205", "99203", "2020-01-01", None, 0, "Mutually exclusive E&M levels"),

    # lab bundling
    NCCICodePair("80053", "80048", "2020-01-01", None, 0, "CMP includes basic metabolic panel"),
    NCCICodePair("80053", "80051", "2020-01-01", None, 0, "CMP includes electrolyte panel"),
    NCCICodePair("85025", "85027", "2020-01-01", None, 0, "CBC with diff includes automated diff"),

    # venipuncture bundling
    NCCICodePair("80053", "36415", "2020-01-01", None, 0, "Venipuncture bundled with lab panel"),
    NCCICodePair("85025", "36415", "2020-01-01", None, 0, "Venipuncture bundled with lab test"),

    # surgical bundling
    NCCICodePair("27447", "27446", "2020-01-01", None, 0, "Total knee includes partial knee"),
    NCCICodePair("27447", "20680", "2020-01-01", None, 1, "Hardware removal may be separate if modifier"),
    NCCICodePair("45380", "45378", "2020-01-01", None, 0, "Colonoscopy w/biopsy includes diagnostic"),
    NCCICodePair("43239", "43235", "2020-01-01", None, 0, "EGD w/biopsy includes diagnostic"),

    # radiology bundling
    NCCICodePair("71046", "71045", "2020-01-01", None, 0, "2-view chest includes single view"),
    NCCICodePair("70553", "70551", "2020-01-01", None, 0, "Brain MRI w/wo includes without contrast"),
    NCCICodePair("70553", "70552", "2020-01-01", None, 0, "Brain MRI w/wo includes with contrast"),

    # E&M + procedure (modifier -25 allowed)
    NCCICodePair("10060", "99213", "2020-01-01", None, 1, "I&D includes E&M unless modifier -25"),
    NCCICodePair("10060", "99214", "2020-01-01", None, 1, "I&D includes E&M unless modifier -25"),
    NCCICodePair("17000", "99213", "2020-01-01", None, 1, "Destruction includes E&M unless modifier -25"),

    # immunization
    NCCICodePair("90688", "90471", "2020-01-01", None, 1, "Vaccine includes admin unless separate service"),
]

MUE_TABLE: dict[str, MUEEntry] = {
    "99213": MUEEntry("99213", 1, "D"),
    "99214": MUEEntry("99214", 1, "D"),
    "99215": MUEEntry("99215", 1, "D"),
    "99203": MUEEntry("99203", 1, "D"),
    "99204": MUEEntry("99204", 1, "D"),
    "99205": MUEEntry("99205", 1, "D"),
    "99281": MUEEntry("99281", 1, "D"),
    "99283": MUEEntry("99283", 1, "D"),
    "99285": MUEEntry("99285", 1, "D"),
    "80053": MUEEntry("80053", 1, "D"),
    "85025": MUEEntry("85025", 1, "D"),
    "36415": MUEEntry("36415", 3, "D"),
    "71046": MUEEntry("71046", 1, "D"),
    "90471": MUEEntry("90471", 3, "D"),
    "90688": MUEEntry("90688", 1, "D"),
    "27447": MUEEntry("27447", 1, "A"),  # 1 per anatomic site
    "29881": MUEEntry("29881", 2, "A"),  # bilateral possible
    "10060": MUEEntry("10060", 3, "A"),
    "17000": MUEEntry("17000", 1, "C"),
    "45380": MUEEntry("45380", 1, "D"),
    "43239": MUEEntry("43239", 1, "D"),
    "93000": MUEEntry("93000", 3, "D"),
    "93306": MUEEntry("93306", 1, "D"),
    "70553": MUEEntry("70553", 1, "D"),
    "99291": MUEEntry("99291", 1, "D"),
}


def check_ptp_edit(code1: str, code2: str, has_modifier: bool = False) -> dict | None:
    """Check if two codes violate PTP (Procedure-to-Procedure) edits."""
    for edit in NCCI_PTP_EDITS:
        pair_match = (
            (edit.column1 == code1 and edit.column2 == code2) or
            (edit.column1 == code2 and edit.column2 == code1)
        )
        if pair_match:
            if edit.modifier_indicator == 0:
                return {
                    "violation": True,
                    "column1": edit.column1,
                    "column2": edit.column2,
                    "rationale": edit.ptp_edit_rationale,
                    "modifier_allowed": False,
                    "action": "deny_column2",
                }
            elif edit.modifier_indicator == 1 and not has_modifier:
                return {
                    "violation": True,
                    "column1": edit.column1,
                    "column2": edit.column2,
                    "rationale": edit.ptp_edit_rationale,
                    "modifier_allowed": True,
                    "action": "deny_unless_modifier",
                }
    return None


def check_mue(cpt_code: str, billed_units: int) -> dict | None:
    """Check if billed units exceed Medically Unlikely Edit limits."""
    mue = MUE_TABLE.get(cpt_code)
    if not mue:
        return None
    if billed_units > mue.max_units:
        return {
            "violation": True,
            "cpt_code": cpt_code,
            "billed_units": billed_units,
            "max_units": mue.max_units,
            "rationale": mue.mue_rationale,
            "action": "reduce_to_max",
        }
    return None


def run_all_ncci_edits(cpt_codes_with_units: list[tuple[str, int, str | None]]) -> list[dict]:
    """
    Run all NCCI edits on a list of (cpt_code, units, modifier) tuples.
    Returns list of violations found.
    """
    violations = []

    # check MUEs
    for cpt, units, modifier in cpt_codes_with_units:
        mue_result = check_mue(cpt, units)
        if mue_result:
            violations.append(mue_result)

    # check PTP edits for all code pairs
    codes = [(cpt, mod) for cpt, _, mod in cpt_codes_with_units]
    for i in range(len(codes)):
        for j in range(i + 1, len(codes)):
            has_mod = bool(codes[i][1]) or bool(codes[j][1])
            ptp_result = check_ptp_edit(codes[i][0], codes[j][0], has_mod)
            if ptp_result:
                violations.append(ptp_result)

    return violations
