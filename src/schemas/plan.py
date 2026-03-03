from datetime import date, datetime
from pydantic import BaseModel, Field


class PlanBase(BaseModel):
    name: str = Field(..., max_length=200)
    plan_type: str = Field(..., pattern="^(HMO|PPO|EPO|POS|HDHP)$")
    metal_tier: str | None = None
    plan_year: int

    in_network_deductible_individual: float = 0.0
    in_network_deductible_family: float = 0.0
    in_network_oop_max_individual: float = 0.0
    in_network_oop_max_family: float = 0.0
    in_network_coinsurance: float = Field(0.20, ge=0.0, le=1.0)
    in_network_copay_pcp: float = 25.0
    in_network_copay_specialist: float = 50.0
    in_network_copay_er: float = 250.0
    in_network_copay_urgent_care: float = 75.0

    oon_deductible_individual: float = 0.0
    oon_deductible_family: float = 0.0
    oon_oop_max_individual: float = 0.0
    oon_oop_max_family: float = 0.0
    oon_coinsurance: float = Field(0.40, ge=0.0, le=1.0)

    preventive_covered_100: bool = True
    effective_date: date
    termination_date: date | None = None


class PlanCreate(PlanBase):
    id: str = Field(..., max_length=20)


class PlanResponse(PlanBase):
    id: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PlanBenefitBase(BaseModel):
    service_category: str
    requires_prior_auth: bool = False
    requires_referral: bool = False
    is_covered: bool = True
    visit_limit_per_year: int | None = None
    dollar_limit_per_year: float | None = None
    waiting_period_days: int = 0
    copay_override: float | None = None
    coinsurance_override: float | None = None


class PlanBenefitCreate(PlanBenefitBase):
    plan_id: str


class PlanBenefitResponse(PlanBenefitBase):
    id: int
    plan_id: str

    model_config = {"from_attributes": True}
