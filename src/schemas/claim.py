from datetime import date, datetime
from pydantic import BaseModel, Field, model_validator


class ClaimLineCreate(BaseModel):
    cpt_code: str = Field(..., min_length=5, max_length=5)
    modifier: str | None = None
    quantity: int = Field(1, ge=1)
    charge_amount: float = Field(..., gt=0)
    icd10_pointer: str = "1"
    place_of_service: str = "11"
    rendering_provider_npi: str | None = None


class ClaimCreate(BaseModel):
    member_id: str
    provider_npi: str
    claim_type: str = Field("professional", pattern="^(professional|institutional|pharmacy|dental|vision)$")
    service_date: date
    place_of_service: str = "11"
    primary_icd10: str
    secondary_icd10: str | None = None
    tertiary_icd10: str | None = None
    prior_auth_number: str | None = None
    referral_number: str | None = None
    lines: list[ClaimLineCreate] = Field(..., min_length=1)

    @model_validator(mode="after")
    def validate_service_date(self):
        from dateutil.relativedelta import relativedelta
        max_future = date.today() + relativedelta(months=6)
        if self.service_date > max_future:
            raise ValueError("Service date cannot be more than 6 months in the future")
        return self


class ClaimLineResponse(BaseModel):
    line_number: int
    cpt_code: str
    modifier: str | None
    quantity: int
    charge_amount: float
    allowed_amount: float
    paid_amount: float
    adjudication_status: str
    denial_reason: str | None

    model_config = {"from_attributes": True}


class ClaimResponse(BaseModel):
    id: str
    member_id: str
    provider_npi: str
    claim_type: str
    status: str
    service_date: date
    submission_date: date

    primary_icd10: str
    secondary_icd10: str | None
    place_of_service: str
    network_status: str
    is_preventive: bool

    total_charge_amount: float
    allowed_amount: float
    paid_amount: float
    member_responsibility: float
    copay_amount: float
    coinsurance_amount: float
    deductible_amount: float

    fraud_score: float
    denial_reason: str | None

    lines: list[ClaimLineResponse] = []
    created_at: datetime

    model_config = {"from_attributes": True}


class ClaimSummary(BaseModel):
    id: str
    member_id: str
    provider_npi: str
    status: str
    service_date: date
    primary_icd10: str | None = None
    denial_reason: str | None = None
    total_charge_amount: float
    allowed_amount: float = 0
    paid_amount: float
    member_responsibility: float
    fraud_score: float

    model_config = {"from_attributes": True}


class AdjudicationResult(BaseModel):
    claim_id: str
    status: str
    action: str
    total_charges: float
    allowed_amount: float
    plan_paid: float
    member_responsibility: float
    copay: float
    coinsurance: float
    deductible_applied: float
    fraud_score: float
    fraud_flags: list[str]
    denial_reason: str | None = None
    eob_id: str | None = None
    processing_notes: list[str] = []
