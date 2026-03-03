from enum import Enum


class ClaimStatus(str, Enum):
    SUBMITTED = "submitted"
    VALIDATED = "validated"
    ELIGIBLE = "eligible"
    ADJUDICATED = "adjudicated"
    APPROVED = "approved"
    DENIED = "denied"
    PENDING_REVIEW = "pending_review"
    FLAGGED_FRAUD = "flagged_fraud"
    PAID = "paid"


class ClaimType(str, Enum):
    PROFESSIONAL = "professional"
    INSTITUTIONAL = "institutional"
    PHARMACY = "pharmacy"
    DENTAL = "dental"
    VISION = "vision"


class PlaceOfService(str, Enum):
    OFFICE = "11"
    HOME = "12"
    INPATIENT_HOSPITAL = "21"
    OUTPATIENT_HOSPITAL = "22"
    EMERGENCY_ROOM = "23"
    AMBULATORY_SURGICAL = "24"
    URGENT_CARE = "20"
    TELEHEALTH = "02"
    PHARMACY = "01"
    LAB = "81"


class NetworkStatus(str, Enum):
    IN_NETWORK = "in_network"
    OUT_OF_NETWORK = "out_of_network"
    TIER1 = "tier1"
    TIER2 = "tier2"


class DenialReason(str, Enum):
    NOT_ELIGIBLE = "member_not_eligible"
    NOT_COVERED = "service_not_covered"
    PRIOR_AUTH_REQUIRED = "prior_authorization_required"
    DUPLICATE_CLAIM = "duplicate_claim"
    TIMELY_FILING = "timely_filing_exceeded"
    INVALID_PROVIDER = "invalid_provider"
    EXCEEDS_MAXIMUM = "exceeds_plan_maximum"
    INVALID_CODE = "invalid_diagnosis_or_procedure_code"
    COORDINATION_OF_BENEFITS = "coordination_of_benefits"
    FRAUD_DETECTED = "fraud_detected"


class AdjudicationAction(str, Enum):
    PAY = "pay"
    DENY = "deny"
    PEND = "pend"
    REDUCE = "reduce"


TIMELY_FILING_DAYS = 365

ACCUMULATOR_TYPES = ["deductible", "out_of_pocket_max", "copay", "coinsurance"]
