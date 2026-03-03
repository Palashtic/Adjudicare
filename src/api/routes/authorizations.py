"""Prior authorization API routes."""

from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.authorization import PriorAuthorization
from src.services.authorization_service import AuthorizationService

router = APIRouter(prefix="/authorizations", tags=["Prior Authorization"])


# --- Pydantic Schemas ---


class AuthorizationCreate(BaseModel):
    """Request body for creating an authorization."""

    member_id: str
    provider_npi: str
    primary_icd10: str
    requested_cpt_codes: str | list[str]
    requested_service_category: str
    service_start_date: date
    service_end_date: date
    requested_units: int = 1
    requested_visits: int = 1
    secondary_icd10: str | None = None
    requesting_provider_npi: str | None = None
    clinical_summary: str | None = None
    urgency: str = "standard"
    place_of_service: str = "11"


class AuthorizationResponse(BaseModel):
    """Response model for authorization details."""

    id: str
    member_id: str
    provider_npi: str
    status: str
    primary_icd10: str
    requested_cpt_codes: str
    requested_service_category: str
    requested_units: int
    requested_visits: int
    approved_units: int | None
    approved_visits: int | None
    service_start_date: date
    service_end_date: date
    expiration_date: date | None
    decision_date: date | None
    decision_reason: str | None

    class Config:
        from_attributes = True


class AuthorizationApprove(BaseModel):
    """Request body for approving an authorization."""

    approved_units: int | None = None
    approved_visits: int | None = None
    notes: str | None = None


class AuthorizationDeny(BaseModel):
    """Request body for denying an authorization."""

    reason: str


# --- Routes ---


@router.post("/", status_code=201)
def create_authorization(
    body: AuthorizationCreate,
    db: Session = Depends(get_db),
):
    """Create a new prior authorization request."""
    try:
        svc = AuthorizationService(db)
        opts = None
        if (
            body.secondary_icd10
            or body.requesting_provider_npi
            or body.clinical_summary
            or body.urgency != "standard"
            or body.place_of_service != "11"
        ):
            from src.services.authorization_service import CreateAuthOptions

            opts = CreateAuthOptions(
                secondary_icd10=body.secondary_icd10,
                requesting_provider_npi=body.requesting_provider_npi,
                clinical_summary=body.clinical_summary,
                urgency=body.urgency,
                place_of_service=body.place_of_service,
            )
        auth = svc.create_authorization(
            member_id=body.member_id,
            provider_npi=body.provider_npi,
            primary_icd10=body.primary_icd10,
            requested_cpt_codes=body.requested_cpt_codes,
            requested_service_category=body.requested_service_category,
            service_start_date=body.service_start_date,
            service_end_date=body.service_end_date,
            requested_units=body.requested_units,
            requested_visits=body.requested_visits,
            options=opts,
        )
        db.commit()
        db.refresh(auth)
        return {
            "id": auth.id,
            "member_id": auth.member_id,
            "provider_npi": auth.provider_npi,
            "status": auth.status,
            "requested_cpt_codes": auth.requested_cpt_codes,
            "requested_service_category": auth.requested_service_category,
        }
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{auth_id}")
def get_authorization(auth_id: str, db: Session = Depends(get_db)):
    """Get authorization details by ID."""
    auth = db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
    if not auth:
        raise HTTPException(status_code=404, detail=f"Authorization {auth_id} not found")
    return AuthorizationResponse(
        id=auth.id,
        member_id=auth.member_id,
        provider_npi=auth.provider_npi,
        status=auth.status,
        primary_icd10=auth.primary_icd10,
        requested_cpt_codes=auth.requested_cpt_codes,
        requested_service_category=auth.requested_service_category,
        requested_units=auth.requested_units,
        requested_visits=auth.requested_visits,
        approved_units=auth.approved_units,
        approved_visits=auth.approved_visits,
        service_start_date=auth.service_start_date,
        service_end_date=auth.service_end_date,
        expiration_date=auth.expiration_date,
        decision_date=auth.decision_date,
        decision_reason=auth.decision_reason,
    )


@router.post("/{auth_id}/approve")
def approve_authorization(
    auth_id: str,
    body: AuthorizationApprove,
    db: Session = Depends(get_db),
):
    """Approve a pending authorization with optional approved units/visits and notes."""
    svc = AuthorizationService(db)
    auth = svc.approve_authorization(
        auth_id=auth_id,
        approved_units=body.approved_units,
        approved_visits=body.approved_visits,
        decision_reason=body.notes,
    )
    if not auth:
        auth_check = db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
        if not auth_check:
            raise HTTPException(status_code=404, detail=f"Authorization {auth_id} not found")
        raise HTTPException(
            status_code=400,
            detail=f"Authorization {auth_id} cannot be approved (status: {auth_check.status})",
        )
    db.commit()
    db.refresh(auth)
    return {"id": auth.id, "status": auth.status, "message": "Authorization approved"}


@router.post("/{auth_id}/deny")
def deny_authorization(
    auth_id: str,
    body: AuthorizationDeny,
    db: Session = Depends(get_db),
):
    """Deny a pending authorization with reason."""
    svc = AuthorizationService(db)
    auth = svc.deny_authorization(auth_id=auth_id, denial_reason=body.reason)
    if not auth:
        auth_check = db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
        if not auth_check:
            raise HTTPException(status_code=404, detail=f"Authorization {auth_id} not found")
        raise HTTPException(
            status_code=400,
            detail=f"Authorization {auth_id} cannot be denied (status: {auth_check.status})",
        )
    db.commit()
    db.refresh(auth)
    return {"id": auth.id, "status": auth.status, "message": "Authorization denied"}


@router.get("/member/{member_id}")
def list_member_authorizations(member_id: str, db: Session = Depends(get_db)):
    """List all authorizations for a member."""
    items = (
        db.query(PriorAuthorization)
        .filter(PriorAuthorization.member_id == member_id)
        .order_by(PriorAuthorization.created_at.desc())
        .all()
    )
    return {
        "member_id": member_id,
        "count": len(items),
        "authorizations": [
            {
                "id": a.id,
                "status": a.status,
                "requested_service_category": a.requested_service_category,
                "service_start_date": str(a.service_start_date),
                "service_end_date": str(a.service_end_date),
            }
            for a in items
        ],
    }


@router.get("/{auth_id}/validate")
def validate_authorization(auth_id: str, db: Session = Depends(get_db)):
    """Validate if authorization is still valid for use."""
    auth = db.query(PriorAuthorization).filter(PriorAuthorization.id == auth_id).first()
    if not auth:
        raise HTTPException(status_code=404, detail=f"Authorization {auth_id} not found")

    valid = (
        auth.status == "approved"
        and not auth.is_expired
        and (auth.remaining_units > 0 or auth.remaining_visits > 0)
    )
    return {
        "id": auth_id,
        "valid": valid,
        "status": auth.status,
        "is_expired": auth.is_expired,
        "remaining_units": auth.remaining_units,
        "remaining_visits": auth.remaining_visits,
        "message": "Valid for use" if valid else "Not valid (wrong status, expired, or exhausted)",
    }
