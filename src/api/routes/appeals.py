"""Appeals API routes."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.appeal import Appeal
from src.services.appeal_service import AppealService

router = APIRouter(prefix="/appeals", tags=["Appeals"])


# --- Pydantic Schemas ---


class AppealCreate(BaseModel):
    """Request body for filing an appeal."""

    claim_id: str
    filed_by: str = "member"
    appeal_reason: str
    is_expedited: bool = False
    filed_by_name: str = ""
    contact_phone: str | None = None
    contact_email: str | None = None
    supporting_documentation: str | None = None
    clinical_rationale: str | None = None
    additional_icd10_codes: str | None = None


class AppealResponse(BaseModel):
    """Response model for appeal details."""

    id: str
    claim_id: str
    member_id: str
    appeal_level: int
    appeal_type: str
    status: str
    filed_by: str
    filed_by_name: str
    original_denial_reason: str
    appeal_reason: str
    resolution: str | None
    resolution_reason: str | None
    overturned_amount: float
    sla_deadline: str
    filed_date: str
    resolved_date: str | None

    class Config:
        from_attributes = True


class AppealResolution(BaseModel):
    """Request body for resolving an appeal."""

    resolution: str  # upheld, overturned, partial
    notes: str | None = None
    overturned_amount: float = 0.0


# --- Routes ---


@router.post("/", status_code=201)
def file_appeal(body: AppealCreate, db: Session = Depends(get_db)):
    """File an appeal for a denied claim."""
    from src.models.claim import Claim

    claim = db.query(Claim).filter(Claim.id == body.claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {body.claim_id} not found")
    try:
        svc = AppealService(db)
        appeal_type = "expedited" if body.is_expedited else "standard"
        appeal = svc.file_appeal(
            claim_id=body.claim_id,
            member_id=claim.member_id,
            appeal_reason=body.appeal_reason,
            filed_by=body.filed_by,
            filed_by_name=body.filed_by_name,
            appeal_type=appeal_type,
            contact_phone=body.contact_phone,
            contact_email=body.contact_email,
            supporting_documentation=body.supporting_documentation,
            clinical_rationale=body.clinical_rationale,
            additional_icd10_codes=body.additional_icd10_codes,
        )
        return {
            "id": appeal.id,
            "claim_id": appeal.claim_id,
            "member_id": appeal.member_id,
            "status": appeal.status,
            "appeal_type": appeal.appeal_type,
            "sla_deadline": str(appeal.sla_deadline),
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/stats")
def get_appeal_stats(db: Session = Depends(get_db)):
    """Appeal statistics."""
    try:
        svc = AppealService(db)
        stats = svc.get_appeal_stats()
        return {
            "total_appeals": stats.total_appeals,
            "open": stats.open,
            "resolved": stats.resolved,
            "overturn_rate": stats.overturn_rate,
            "avg_turnaround_days": stats.avg_turnaround_days,
            "overdue_count": stats.overdue_count,
            "by_denial_reason": stats.by_denial_reason,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{appeal_id}")
def get_appeal(appeal_id: str, db: Session = Depends(get_db)):
    """Get appeal details by ID."""
    appeal = db.query(Appeal).filter(Appeal.id == appeal_id).first()
    if not appeal:
        raise HTTPException(status_code=404, detail=f"Appeal {appeal_id} not found")
    return AppealResponse(
        id=appeal.id,
        claim_id=appeal.claim_id,
        member_id=appeal.member_id,
        appeal_level=appeal.appeal_level,
        appeal_type=appeal.appeal_type,
        status=appeal.status,
        filed_by=appeal.filed_by,
        filed_by_name=appeal.filed_by_name,
        original_denial_reason=appeal.original_denial_reason,
        appeal_reason=appeal.appeal_reason,
        resolution=appeal.resolution,
        resolution_reason=appeal.resolution_reason,
        overturned_amount=appeal.overturned_amount,
        sla_deadline=str(appeal.sla_deadline),
        filed_date=str(appeal.filed_date),
        resolved_date=str(appeal.resolved_date) if appeal.resolved_date else None,
    )


@router.post("/{appeal_id}/resolve")
def resolve_appeal(
    appeal_id: str,
    body: AppealResolution,
    db: Session = Depends(get_db),
):
    """Resolve an appeal (upheld, overturned, or partial)."""
    if body.resolution not in ("upheld", "overturned", "partial"):
        raise HTTPException(
            status_code=400,
            detail="resolution must be upheld, overturned, or partial",
        )
    try:
        svc = AppealService(db)
        appeal = svc.resolve_appeal(
            appeal_id=appeal_id,
            resolution=body.resolution,
            resolution_reason=body.notes,
            overturned_amount=body.overturned_amount,
        )
        return {
            "id": appeal.id,
            "status": appeal.status,
            "resolution": appeal.resolution,
            "message": "Appeal resolved",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{appeal_id}/escalate")
def escalate_appeal(appeal_id: str, db: Session = Depends(get_db)):
    """Escalate appeal to next level."""
    try:
        svc = AppealService(db)
        appeal = svc.escalate_appeal(appeal_id)
        return {
            "id": appeal.id,
            "appeal_level": appeal.appeal_level,
            "status": appeal.status,
            "message": "Appeal escalated",
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/claim/{claim_id}")
def list_claim_appeals(claim_id: str, db: Session = Depends(get_db)):
    """List appeals for a claim."""
    items = (
        db.query(Appeal)
        .filter(Appeal.claim_id == claim_id)
        .order_by(Appeal.filed_date.desc())
        .all()
    )
    return {
        "claim_id": claim_id,
        "count": len(items),
        "appeals": [
            {
                "id": a.id,
                "status": a.status,
                "appeal_level": a.appeal_level,
                "resolution": a.resolution,
                "filed_date": str(a.filed_date),
                "resolved_date": str(a.resolved_date) if a.resolved_date else None,
            }
            for a in items
        ],
    }
