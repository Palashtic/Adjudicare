"""
RBRVS (Resource-Based Relative Value Scale) and Medicare Physician Fee Schedule.
Each CPT code has Work RVU, Practice Expense RVU, and Malpractice RVU components
that are multiplied by a conversion factor to determine the Medicare allowed amount.
"""

from dataclasses import dataclass


@dataclass
class RVUEntry:
    cpt_code: str
    description: str
    work_rvu: float
    pe_rvu_facility: float     # practice expense in facility setting
    pe_rvu_nonfacility: float  # practice expense in office setting
    mp_rvu: float              # malpractice
    total_rvu_facility: float
    total_rvu_nonfacility: float
    global_period: str  # 000, 010, 090, XXX, YYY, ZZZ
    status: str  # A=active, R=restricted, I=inactive


CONVERSION_FACTOR_2026 = 32.74  # CMS Physician Fee Schedule Conversion Factor

GPCI_DEFAULT = {
    "work": 1.000,
    "pe": 1.000,
    "mp": 1.000,
}

RBRVS_TABLE: dict[str, RVUEntry] = {
    "99213": RVUEntry("99213", "Office visit, est, low", 1.30, 0.87, 1.92, 0.09, 2.26, 3.31, "XXX", "A"),
    "99214": RVUEntry("99214", "Office visit, est, moderate", 1.92, 1.19, 2.67, 0.13, 3.24, 4.72, "XXX", "A"),
    "99215": RVUEntry("99215", "Office visit, est, high", 2.80, 1.59, 3.52, 0.18, 4.57, 6.50, "XXX", "A"),
    "99203": RVUEntry("99203", "Office visit, new, low", 1.60, 1.07, 2.38, 0.11, 2.78, 4.09, "XXX", "A"),
    "99204": RVUEntry("99204", "Office visit, new, moderate", 2.60, 1.59, 3.43, 0.17, 4.36, 6.20, "XXX", "A"),
    "99205": RVUEntry("99205", "Office visit, new, high", 3.50, 2.03, 4.30, 0.22, 5.75, 8.02, "XXX", "A"),
    "99281": RVUEntry("99281", "ED visit, minor", 0.48, 0.86, 0.86, 0.05, 1.39, 1.39, "XXX", "A"),
    "99283": RVUEntry("99283", "ED visit, moderate", 1.60, 2.30, 2.30, 0.14, 4.04, 4.04, "XXX", "A"),
    "99285": RVUEntry("99285", "ED visit, high severity", 3.80, 4.45, 4.45, 0.30, 8.55, 8.55, "XXX", "A"),
    "99386": RVUEntry("99386", "Preventive, new, 40-64", 2.43, 1.52, 3.45, 0.16, 4.11, 6.04, "XXX", "A"),
    "99396": RVUEntry("99396", "Preventive, est, 40-64", 2.00, 1.30, 3.00, 0.13, 3.43, 5.13, "XXX", "A"),
    "80053": RVUEntry("80053", "Comprehensive metabolic panel", 0.00, 0.00, 1.41, 0.03, 0.03, 1.44, "XXX", "A"),
    "85025": RVUEntry("85025", "CBC with differential", 0.00, 0.00, 0.98, 0.02, 0.02, 1.00, "XXX", "A"),
    "71046": RVUEntry("71046", "Chest X-ray, 2 views", 0.18, 0.56, 0.88, 0.04, 0.78, 1.10, "XXX", "A"),
    "73030": RVUEntry("73030", "X-ray shoulder, 2 views", 0.17, 0.53, 0.84, 0.03, 0.73, 1.04, "XXX", "A"),
    "90471": RVUEntry("90471", "Immunization admin", 0.17, 0.27, 0.60, 0.02, 0.46, 0.79, "XXX", "A"),
    "90688": RVUEntry("90688", "Flu vaccine, quadrivalent", 0.00, 0.00, 0.00, 0.00, 0.00, 0.00, "XXX", "A"),
    "36415": RVUEntry("36415", "Venipuncture", 0.00, 0.00, 0.29, 0.01, 0.01, 0.30, "XXX", "A"),
    "27447": RVUEntry("27447", "Total knee arthroplasty", 20.72, 11.76, 11.76, 3.91, 36.39, 36.39, "090", "A"),
    "29881": RVUEntry("29881", "Knee arthroscopy, meniscectomy", 7.93, 6.47, 12.70, 1.20, 15.60, 21.83, "090", "A"),
    "99441": RVUEntry("99441", "Telephone E/M, 5-10 min", 0.50, 0.39, 0.70, 0.04, 0.93, 1.24, "XXX", "A"),
    "99442": RVUEntry("99442", "Telephone E/M, 11-20 min", 1.00, 0.65, 1.21, 0.07, 1.72, 2.28, "XXX", "A"),
    "99291": RVUEntry("99291", "Critical care, first 30-74 min", 4.50, 3.26, 3.26, 0.35, 8.11, 8.11, "XXX", "A"),
    "10060": RVUEntry("10060", "I&D of abscess, simple", 1.22, 0.85, 2.87, 0.15, 2.22, 4.24, "010", "A"),
    "17000": RVUEntry("17000", "Destruction of lesion, first", 0.61, 0.43, 1.56, 0.08, 1.12, 2.25, "010", "A"),
    "43239": RVUEntry("43239", "Upper GI endoscopy with biopsy", 3.62, 4.58, 7.34, 0.34, 8.54, 11.30, "000", "A"),
    "45380": RVUEntry("45380", "Colonoscopy with biopsy", 4.57, 5.12, 8.19, 0.46, 10.15, 13.22, "000", "A"),
    "93000": RVUEntry("93000", "Electrocardiogram, complete", 0.17, 0.11, 0.70, 0.01, 0.29, 0.88, "XXX", "A"),
    "93306": RVUEntry("93306", "Echocardiogram, complete", 1.30, 1.55, 4.53, 0.08, 2.93, 5.91, "XXX", "A"),
    "70553": RVUEntry("70553", "Brain MRI with/without contrast", 1.63, 5.74, 5.74, 0.12, 7.49, 7.49, "XXX", "A"),
}


def calculate_medicare_allowed(
    cpt_code: str,
    is_facility: bool = False,
    gpci: dict | None = None,
    modifier: str | None = None,
) -> dict | None:
    entry = RBRVS_TABLE.get(cpt_code)
    if not entry:
        return None

    g = gpci or GPCI_DEFAULT

    work_adjusted = entry.work_rvu * g["work"]
    pe_rvu = entry.pe_rvu_facility if is_facility else entry.pe_rvu_nonfacility
    pe_adjusted = pe_rvu * g["pe"]
    mp_adjusted = entry.mp_rvu * g["mp"]

    total_rvu = work_adjusted + pe_adjusted + mp_adjusted

    # apply modifier adjustments
    modifier_factor = 1.0
    if modifier == "26":  # professional component only
        total_rvu = work_adjusted + mp_adjusted
    elif modifier == "TC":  # technical component only
        total_rvu = pe_adjusted
    elif modifier == "50":  # bilateral (150%)
        modifier_factor = 1.5
    elif modifier == "52":  # reduced services (50%)
        modifier_factor = 0.5
    elif modifier == "80":  # assistant surgeon (16%)
        modifier_factor = 0.16

    allowed = round(total_rvu * CONVERSION_FACTOR_2026 * modifier_factor, 2)

    return {
        "cpt_code": cpt_code,
        "description": entry.description,
        "work_rvu": entry.work_rvu,
        "pe_rvu": pe_rvu,
        "mp_rvu": entry.mp_rvu,
        "total_rvu": round(total_rvu, 4),
        "conversion_factor": CONVERSION_FACTOR_2026,
        "modifier": modifier,
        "modifier_factor": modifier_factor,
        "medicare_allowed": allowed,
        "global_period": entry.global_period,
        "setting": "facility" if is_facility else "non-facility",
    }


def get_global_period(cpt_code: str) -> str | None:
    entry = RBRVS_TABLE.get(cpt_code)
    return entry.global_period if entry else None
