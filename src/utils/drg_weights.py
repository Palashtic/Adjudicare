"""
MS-DRG (Medicare Severity Diagnosis Related Group) weights and logic.
In production, this would be the full CMS DRG table (~800 DRGs);
here we model a representative subset with the grouping logic.
"""

from dataclasses import dataclass


@dataclass
class DRGEntry:
    drg_code: str
    description: str
    weight: float
    geometric_mean_los: float  # average length of stay in days
    arithmetic_mean_los: float
    mdc: int  # Major Diagnostic Category
    drg_type: str  # medical, surgical


MS_DRG_TABLE: dict[str, DRGEntry] = {
    "470": DRGEntry("470", "Major hip and knee joint replacement without MCC", 1.7388, 2.2, 2.8, 8, "surgical"),
    "471": DRGEntry("471", "Major hip and knee joint replacement with MCC", 2.6347, 4.1, 5.2, 8, "surgical"),
    "469": DRGEntry("469", "Major hip and knee joint replacement with CC", 2.0297, 2.9, 3.6, 8, "surgical"),
    "291": DRGEntry("291", "Heart failure and shock with MCC", 1.4256, 4.6, 5.6, 5, "medical"),
    "292": DRGEntry("292", "Heart failure and shock with CC", 0.9131, 3.4, 4.1, 5, "medical"),
    "293": DRGEntry("293", "Heart failure and shock without CC/MCC", 0.6561, 2.5, 3.0, 5, "medical"),
    "190": DRGEntry("190", "COPD with MCC", 1.1858, 3.8, 4.7, 4, "medical"),
    "191": DRGEntry("191", "COPD with CC", 0.8565, 3.0, 3.5, 4, "medical"),
    "192": DRGEntry("192", "COPD without CC/MCC", 0.6658, 2.5, 2.9, 4, "medical"),
    "065": DRGEntry("065", "Intracranial hemorrhage or cerebral infarction with MCC", 1.7864, 4.8, 6.0, 1, "medical"),
    "066": DRGEntry("066", "Intracranial hemorrhage or cerebral infarction with CC", 1.0339, 3.2, 4.0, 1, "medical"),
    "193": DRGEntry("193", "Pneumonia with MCC", 1.2985, 4.2, 5.2, 4, "medical"),
    "194": DRGEntry("194", "Pneumonia with CC", 0.8413, 3.2, 3.8, 4, "medical"),
    "195": DRGEntry("195", "Pneumonia without CC/MCC", 0.6256, 2.5, 2.9, 4, "medical"),
    "871": DRGEntry("871", "Septicemia or severe sepsis without MV >96 hours with MCC", 1.8673, 5.5, 6.9, 18, "medical"),
    "872": DRGEntry("872", "Septicemia or severe sepsis without MV >96 hours without MCC", 1.0320, 3.6, 4.3, 18, "medical"),
    "683": DRGEntry("683", "Renal failure with CC", 0.8843, 3.4, 4.1, 11, "medical"),
    "684": DRGEntry("684", "Renal failure without CC/MCC", 0.5955, 2.5, 2.9, 11, "medical"),
    "743": DRGEntry("743", "Uterine and adnexa procedures for non-malignancy without CC/MCC", 1.0612, 1.8, 2.3, 13, "surgical"),
    "766": DRGEntry("766", "Cesarean section without CC/MCC", 0.9316, 2.4, 2.8, 14, "surgical"),
    "775": DRGEntry("775", "Vaginal delivery without complicating diagnoses", 0.5723, 1.8, 2.1, 14, "medical"),
    "247": DRGEntry("247", "Percutaneous cardiovascular procedure with drug-eluting stent without MCC", 2.0183, 2.1, 2.6, 5, "surgical"),
    "460": DRGEntry("460", "Spinal fusion except cervical without MCC", 3.0257, 2.8, 3.5, 8, "surgical"),
}

CMS_BASE_RATE_2026 = 6544.83  # national average base payment rate
WAGE_INDEX_DEFAULT = 1.0000  # national average; production would use CBSA-specific


def calculate_drg_payment(
    drg_code: str,
    hospital_base_rate: float | None = None,
    wage_index: float | None = None,
    cost_outlier_threshold: float = 32_508.0,
    total_charges: float = 0.0,
    cost_to_charge_ratio: float = 0.35,
) -> dict:
    drg = MS_DRG_TABLE.get(drg_code)
    if not drg:
        return {"error": f"DRG {drg_code} not found", "payment": 0.0}

    base_rate = hospital_base_rate or CMS_BASE_RATE_2026
    wi = wage_index or WAGE_INDEX_DEFAULT

    labor_share = 0.6868
    nonlabor_share = 1.0 - labor_share
    adjusted_rate = base_rate * (labor_share * wi + nonlabor_share)

    drg_payment = round(adjusted_rate * drg.weight, 2)

    # cost outlier calculation
    estimated_cost = total_charges * cost_to_charge_ratio
    outlier_payment = 0.0
    if estimated_cost > (drg_payment + cost_outlier_threshold):
        outlier_payment = round(0.80 * (estimated_cost - drg_payment - cost_outlier_threshold), 2)

    total_payment = drg_payment + outlier_payment

    return {
        "drg_code": drg_code,
        "drg_description": drg.description,
        "drg_weight": drg.weight,
        "base_rate": base_rate,
        "wage_index": wi,
        "adjusted_base_rate": round(adjusted_rate, 2),
        "drg_payment": drg_payment,
        "outlier_payment": outlier_payment,
        "total_payment": round(total_payment, 2),
        "geometric_mean_los": drg.geometric_mean_los,
        "drg_type": drg.drg_type,
        "mdc": drg.mdc,
    }


ICD10_TO_DRG_MAP: dict[str, list[str]] = {
    "I50.9": ["291", "292", "293"],   # heart failure
    "J44.1": ["190", "191", "192"],   # COPD
    "J18.9": ["193", "194", "195"],   # pneumonia
    "A41.9": ["871", "872"],          # sepsis
    "I63.9": ["065", "066"],          # stroke
    "N17.9": ["683", "684"],          # renal failure
    "M17.11": ["469", "470", "471"],  # knee osteoarthritis
    "M16.11": ["469", "470", "471"],  # hip osteoarthritis
}


def suggest_drg(primary_icd10: str, has_mcc: bool = False, has_cc: bool = False) -> str | None:
    candidates = ICD10_TO_DRG_MAP.get(primary_icd10)
    if not candidates:
        return None
    if has_mcc and len(candidates) >= 1:
        return candidates[0]
    elif has_cc and len(candidates) >= 2:
        return candidates[1]
    elif len(candidates) >= 3:
        return candidates[2]
    return candidates[-1]
