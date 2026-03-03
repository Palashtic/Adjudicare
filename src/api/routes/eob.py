import json

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.eob import ExplanationOfBenefits
from src.schemas.eob import EOBResponse, EOBLineDetail

router = APIRouter(prefix="/eob", tags=["Explanation of Benefits"])


@router.get("/{eob_id}", response_model=EOBResponse)
def get_eob(eob_id: str, db: Session = Depends(get_db)):
    eob = db.query(ExplanationOfBenefits).filter(ExplanationOfBenefits.id == eob_id).first()
    if not eob:
        raise HTTPException(status_code=404, detail=f"EOB {eob_id} not found")

    line_details = []
    if eob.line_details:
        raw_lines = json.loads(eob.line_details)
        for line in raw_lines:
            line_details.append(EOBLineDetail(
                line_number=line["line_number"],
                cpt_code=line["cpt_code"],
                description=line["description"],
                charge_amount=line["charge_amount"],
                allowed_amount=line["allowed_amount"],
                plan_paid=line.get("plan_paid", 0),
                member_owes=line["charge_amount"] - line.get("plan_paid", 0),
                status=line["status"],
            ))

    return EOBResponse(
        id=eob.id,
        claim_id=eob.claim_id,
        member_id=eob.member_id,
        member_name=eob.member_name,
        plan_name=eob.plan_name,
        plan_id=eob.plan_id,
        provider_name=eob.provider_name,
        provider_npi=eob.provider_npi,
        service_date=eob.service_date,
        total_charges=eob.total_charges,
        plan_discount=eob.plan_discount,
        allowed_amount=eob.allowed_amount,
        applied_to_deductible=eob.applied_to_deductible,
        copay=eob.copay,
        coinsurance=eob.coinsurance,
        member_responsibility=eob.member_responsibility,
        plan_paid=eob.plan_paid,
        deductible_ytd=eob.deductible_ytd,
        deductible_remaining=eob.deductible_remaining,
        oop_ytd=eob.oop_ytd,
        oop_remaining=eob.oop_remaining,
        status=eob.status,
        denial_reason=eob.denial_reason,
        message=eob.message,
        generated_date=eob.generated_date,
        line_details=line_details,
    )


@router.get("/member/{member_id}", response_model=list[EOBResponse])
def list_member_eobs(
    member_id: str,
    limit: int = Query(20, le=100),
    db: Session = Depends(get_db),
):
    eobs = (
        db.query(ExplanationOfBenefits)
        .filter(ExplanationOfBenefits.member_id == member_id)
        .order_by(ExplanationOfBenefits.generated_date.desc())
        .limit(limit)
        .all()
    )
    results = []
    for eob in eobs:
        results.append(get_eob(eob.id, db))
    return results
