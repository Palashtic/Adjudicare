"""
Reference data for ICD-10 and CPT code validation.
In production this would connect to CMS code databases; here we use
a representative subset for demonstration purposes.
"""

VALID_ICD10_PREFIXES = {
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
    "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T",
    "U", "V", "W", "X", "Y", "Z",
}

SAMPLE_ICD10_CODES: dict[str, str] = {
    "E11.9": "Type 2 diabetes mellitus without complications",
    "I10": "Essential (primary) hypertension",
    "J06.9": "Acute upper respiratory infection, unspecified",
    "M54.5": "Low back pain",
    "K21.0": "Gastro-esophageal reflux disease with esophagitis",
    "F32.1": "Major depressive disorder, single episode, moderate",
    "J45.20": "Mild intermittent asthma, uncomplicated",
    "E78.5": "Hyperlipidemia, unspecified",
    "N39.0": "Urinary tract infection, site not specified",
    "R10.9": "Unspecified abdominal pain",
    "Z00.00": "Encounter for general adult medical examination without abnormal findings",
    "Z23": "Encounter for immunization",
    "G43.909": "Migraine, unspecified, not intractable, without status migrainosus",
    "L70.0": "Acne vulgaris",
    "J02.9": "Acute pharyngitis, unspecified",
    "S62.001A": "Unspecified fracture of navicular bone of right wrist, initial encounter",
    "I25.10": "Atherosclerotic heart disease of native coronary artery without angina pectoris",
    "E03.9": "Hypothyroidism, unspecified",
    "B34.9": "Viral infection, unspecified",
    "R50.9": "Fever, unspecified",
}

SAMPLE_CPT_CODES: dict[str, dict] = {
    "99213": {"description": "Office visit, established patient, low complexity", "avg_cost": 130.00, "category": "E&M"},
    "99214": {"description": "Office visit, established patient, moderate complexity", "avg_cost": 200.00, "category": "E&M"},
    "99215": {"description": "Office visit, established patient, high complexity", "avg_cost": 300.00, "category": "E&M"},
    "99203": {"description": "Office visit, new patient, low complexity", "avg_cost": 175.00, "category": "E&M"},
    "99204": {"description": "Office visit, new patient, moderate complexity", "avg_cost": 275.00, "category": "E&M"},
    "99281": {"description": "Emergency department visit, minor", "avg_cost": 250.00, "category": "ER"},
    "99283": {"description": "Emergency department visit, moderate", "avg_cost": 750.00, "category": "ER"},
    "99285": {"description": "Emergency department visit, high severity", "avg_cost": 2500.00, "category": "ER"},
    "99386": {"description": "Preventive visit, new patient, 40-64 years", "avg_cost": 350.00, "category": "Preventive"},
    "90471": {"description": "Immunization administration", "avg_cost": 25.00, "category": "Immunization"},
    "90688": {"description": "Influenza vaccine, quadrivalent", "avg_cost": 45.00, "category": "Immunization"},
    "80053": {"description": "Comprehensive metabolic panel", "avg_cost": 50.00, "category": "Lab"},
    "85025": {"description": "Complete blood count with differential", "avg_cost": 35.00, "category": "Lab"},
    "71046": {"description": "Chest X-ray, 2 views", "avg_cost": 125.00, "category": "Radiology"},
    "73030": {"description": "X-ray shoulder, minimum 2 views", "avg_cost": 100.00, "category": "Radiology"},
    "99441": {"description": "Telephone E/M, 5-10 minutes", "avg_cost": 50.00, "category": "Telehealth"},
    "99442": {"description": "Telephone E/M, 11-20 minutes", "avg_cost": 90.00, "category": "Telehealth"},
    "36415": {"description": "Collection of venous blood by venipuncture", "avg_cost": 15.00, "category": "Lab"},
    "27447": {"description": "Total knee arthroplasty", "avg_cost": 35000.00, "category": "Surgery"},
    "29881": {"description": "Arthroscopy, knee, surgical, with meniscectomy", "avg_cost": 8500.00, "category": "Surgery"},
}

PREVENTIVE_CPT_CODES = {"99386", "99387", "99396", "99397", "90471", "90688", "Z00.00", "Z23"}

HIGH_COST_THRESHOLD = 10_000.00


def validate_icd10(code: str) -> bool:
    if not code or len(code) < 3:
        return False
    prefix = code[0].upper()
    if prefix not in VALID_ICD10_PREFIXES:
        return False
    rest = code[1:].replace(".", "")
    if not rest:
        return False
    if not rest[0].isdigit():
        return False
    return True


def validate_cpt(code: str) -> bool:
    if not code or len(code) != 5:
        return False
    return code.isdigit()


def get_cpt_details(code: str) -> dict | None:
    return SAMPLE_CPT_CODES.get(code)


def is_preventive_service(cpt_code: str, icd10_codes: list[str]) -> bool:
    if cpt_code in PREVENTIVE_CPT_CODES:
        return True
    return any(code in PREVENTIVE_CPT_CODES for code in icd10_codes)
