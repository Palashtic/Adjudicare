from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.claim import Claim
from src.schemas.claim import ClaimCreate, ClaimResponse, ClaimSummary, AdjudicationResult
from src.services.claims_processor import ClaimsProcessor

router = APIRouter(prefix="/claims", tags=["Claims"])


@router.post("/", response_model=AdjudicationResult, status_code=201)
def submit_and_adjudicate_claim(claim_data: ClaimCreate, db: Session = Depends(get_db)):
    processor = ClaimsProcessor(db)
    result = processor.submit_and_process(claim_data)
    return result


@router.post("/submit", response_model=ClaimResponse, status_code=201)
def submit_claim_only(claim_data: ClaimCreate, db: Session = Depends(get_db)):
    processor = ClaimsProcessor(db)
    claim = processor.submit_claim(claim_data)
    db.commit()
    db.refresh(claim)
    return claim


@router.post("/{claim_id}/adjudicate", response_model=AdjudicationResult)
def adjudicate_claim(claim_id: str, db: Session = Depends(get_db)):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    if claim.status not in ("submitted", "validated", "eligible"):
        raise HTTPException(
            status_code=400,
            detail=f"Claim {claim_id} cannot be adjudicated (status: {claim.status})",
        )
    processor = ClaimsProcessor(db)
    return processor.process_claim(claim)


@router.get("/{claim_id}/reasoning")
def get_claim_reasoning(claim_id: str, db: Session = Depends(get_db)):
    """Get explainable AI reasoning for why a claim was approved/denied."""
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    from src.services.explainable_adjudicator import ExplainableAdjudicator
    adjudicator = ExplainableAdjudicator(db)
    reasoning = adjudicator.explain_claim(claim)
    return {
        "claim_id": reasoning.claim_id,
        "recommendation": reasoning.recommendation,
        "confidence": reasoning.confidence,
        "approval_probability": reasoning.approval_probability,
        "denial_probability": reasoning.denial_probability,
        "overall_score": reasoning.overall_score,
        "risk_level": reasoning.risk_level,
        "summary": reasoning.summary,
        "model_metrics": {
            "model_name": reasoning.model_metrics.model_name,
            "accuracy": reasoning.model_metrics.accuracy,
            "r2_score": reasoning.model_metrics.r2_score,
            "precision": reasoning.model_metrics.precision,
            "recall": reasoning.model_metrics.recall,
            "f1_score": reasoning.model_metrics.f1_score,
            "training_samples": reasoning.model_metrics.training_samples,
            "feature_count": reasoning.model_metrics.feature_count,
        } if reasoning.model_metrics else None,
        "feature_explanations": [
            {
                "feature": f.feature_name,
                "value": f.feature_value,
                "weight": f.weight,
                "contribution": f.contribution,
                "direction": f.direction,
                "description": f.description,
            }
            for f in reasoning.feature_explanations
        ],
        "rule_evaluations": [
            {
                "rule": r.rule_name,
                "passed": r.passed,
                "weight": r.weight,
                "score": r.score,
                "reason": r.reason,
                "category": r.category,
            }
            for r in reasoning.rule_evaluations
        ],
        "similar_claims": {
            "total_similar": reasoning.similar_claims.total_similar,
            "approved_count": reasoning.similar_claims.approved_count,
            "denied_count": reasoning.similar_claims.denied_count,
            "approval_rate": reasoning.similar_claims.approval_rate,
            "avg_charged": reasoning.similar_claims.avg_charged,
            "avg_paid": reasoning.similar_claims.avg_paid,
            "avg_fraud_score": reasoning.similar_claims.avg_fraud_score,
        } if reasoning.similar_claims else None,
        "top_approval_reasons": reasoning.top_approval_reasons,
        "top_denial_risks": reasoning.top_denial_risks,
    }


@router.get("/{claim_id}", response_model=ClaimResponse)
def get_claim(claim_id: str, db: Session = Depends(get_db)):
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        raise HTTPException(status_code=404, detail=f"Claim {claim_id} not found")
    return claim


@router.get("/", response_model=list[ClaimSummary])
def list_claims(
    member_id: str | None = None,
    status: str | None = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(Claim)
    if member_id:
        query = query.filter(Claim.member_id == member_id)
    if status:
        query = query.filter(Claim.status == status)
    claims = query.order_by(Claim.created_at.desc()).offset(offset).limit(limit).all()
    return claims


@router.get("/stats/summary")
def claims_summary(db: Session = Depends(get_db)):
    from sqlalchemy import func

    total = db.query(func.count(Claim.id)).scalar()
    approved = db.query(func.count(Claim.id)).filter(Claim.status == "approved").scalar()
    denied = db.query(func.count(Claim.id)).filter(Claim.status == "denied").scalar()
    pending = db.query(func.count(Claim.id)).filter(Claim.status == "pending_review").scalar()
    total_paid = db.query(func.sum(Claim.paid_amount)).filter(Claim.status == "approved").scalar() or 0
    total_charged = db.query(func.sum(Claim.total_charge_amount)).scalar() or 0
    avg_fraud_score = db.query(func.avg(Claim.fraud_score)).scalar() or 0

    return {
        "total_claims": total,
        "approved": approved,
        "denied": denied,
        "pending_review": pending,
        "total_charged": round(total_charged, 2),
        "total_paid": round(total_paid, 2),
        "savings_rate": round(1 - (total_paid / total_charged), 4) if total_charged > 0 else 0,
        "avg_fraud_score": round(avg_fraud_score, 4),
    }
