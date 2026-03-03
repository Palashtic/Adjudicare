from datetime import date
from pydantic import BaseModel


class EOBLineDetail(BaseModel):
    line_number: int
    cpt_code: str
    description: str
    charge_amount: float
    allowed_amount: float
    plan_paid: float
    member_owes: float
    status: str
    notes: str | None = None


class EOBResponse(BaseModel):
    id: str
    claim_id: str
    member_id: str
    member_name: str
    plan_name: str
    plan_id: str

    provider_name: str
    provider_npi: str
    service_date: date

    total_charges: float
    plan_discount: float
    allowed_amount: float

    applied_to_deductible: float
    copay: float
    coinsurance: float
    member_responsibility: float
    plan_paid: float

    deductible_ytd: float
    deductible_remaining: float
    oop_ytd: float
    oop_remaining: float

    status: str
    denial_reason: str | None
    message: str | None
    generated_date: date

    line_details: list[EOBLineDetail] = []

    model_config = {"from_attributes": True}
