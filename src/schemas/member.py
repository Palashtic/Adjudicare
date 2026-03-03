from datetime import date, datetime
from pydantic import BaseModel, Field


class MemberBase(BaseModel):
    first_name: str = Field(..., max_length=100)
    last_name: str = Field(..., max_length=100)
    date_of_birth: date
    gender: str = Field(..., max_length=1, pattern="^[MFU]$")
    plan_id: str
    group_number: str | None = None
    subscriber_id: str | None = None
    relationship_to_subscriber: str = "self"
    effective_date: date
    termination_date: date | None = None
    address_line1: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None
    pcp_provider_id: str | None = None


class MemberCreate(MemberBase):
    id: str = Field(..., max_length=20)


class MemberResponse(MemberBase):
    id: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class MemberEligibilityResponse(BaseModel):
    member_id: str
    is_eligible: bool
    plan_id: str
    plan_name: str
    effective_date: date
    termination_date: date | None
    reason: str | None = None


class AccumulatorResponse(BaseModel):
    accumulator_type: str
    network_tier: str
    accumulated_amount: float
    limit_amount: float
    remaining: float
    is_met: bool
    plan_year: int

    model_config = {"from_attributes": True}


class MemberDetailResponse(MemberResponse):
    accumulators: list[AccumulatorResponse] = []
    age: int
