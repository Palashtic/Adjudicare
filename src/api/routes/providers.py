from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from src.db.database import get_db
from src.models.provider import Provider

router = APIRouter(prefix="/providers", tags=["Providers"])


class ProviderCreate(BaseModel):
    npi: str = Field(..., min_length=10, max_length=10)
    first_name: str | None = None
    last_name: str | None = None
    organization_name: str | None = None
    provider_type: str
    specialty: str | None = None
    network_status: str = "in_network"
    network_tier: str = "tier1"
    contracted_rate_modifier: float = Field(1.0, ge=0.1, le=3.0)
    address_line1: str | None = None
    city: str | None = None
    state: str | None = None
    zip_code: str | None = None


class ProviderResponse(BaseModel):
    npi: str
    first_name: str | None
    last_name: str | None
    organization_name: str | None
    provider_type: str
    specialty: str | None
    network_status: str
    network_tier: str
    contracted_rate_modifier: float
    is_active: bool
    accepting_new_patients: bool
    total_claims_count: int
    average_claim_amount: float
    fraud_score: float

    model_config = {"from_attributes": True}


@router.post("/", response_model=ProviderResponse, status_code=201)
def create_provider(provider_data: ProviderCreate, db: Session = Depends(get_db)):
    existing = db.query(Provider).filter(Provider.npi == provider_data.npi).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Provider {provider_data.npi} already exists")
    provider = Provider(**provider_data.model_dump())
    db.add(provider)
    db.commit()
    db.refresh(provider)
    return provider


@router.get("/{npi}", response_model=ProviderResponse)
def get_provider(npi: str, db: Session = Depends(get_db)):
    provider = db.query(Provider).filter(Provider.npi == npi).first()
    if not provider:
        raise HTTPException(status_code=404, detail=f"Provider {npi} not found")
    return provider


@router.get("/", response_model=list[ProviderResponse])
def list_providers(
    network_status: str | None = None,
    specialty: str | None = None,
    provider_type: str | None = None,
    is_active: bool | None = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Provider)
    if network_status:
        query = query.filter(Provider.network_status == network_status)
    if specialty:
        query = query.filter(Provider.specialty.ilike(f"%{specialty}%"))
    if provider_type:
        query = query.filter(Provider.provider_type == provider_type)
    if is_active is not None:
        query = query.filter(Provider.is_active == is_active)
    return query.limit(limit).all()
