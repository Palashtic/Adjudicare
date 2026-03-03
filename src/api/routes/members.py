from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.member import Member, MemberAccumulator
from src.schemas.member import (
    MemberCreate,
    MemberResponse,
    MemberDetailResponse,
    MemberEligibilityResponse,
    AccumulatorResponse,
)
from src.services.eligibility_service import EligibilityService

router = APIRouter(prefix="/members", tags=["Members"])


@router.post("/", response_model=MemberResponse, status_code=201)
def create_member(member_data: MemberCreate, db: Session = Depends(get_db)):
    existing = db.query(Member).filter(Member.id == member_data.id).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Member {member_data.id} already exists")

    member = Member(**member_data.model_dump())
    db.add(member)
    db.commit()
    db.refresh(member)
    return member


@router.get("/{member_id}", response_model=MemberDetailResponse)
def get_member(member_id: str, db: Session = Depends(get_db)):
    member = db.query(Member).filter(Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail=f"Member {member_id} not found")

    accumulators = (
        db.query(MemberAccumulator)
        .filter(MemberAccumulator.member_id == member_id)
        .all()
    )

    return MemberDetailResponse(
        **{c.key: getattr(member, c.key) for c in Member.__table__.columns},
        accumulators=[
            AccumulatorResponse(
                accumulator_type=a.accumulator_type,
                network_tier=a.network_tier,
                accumulated_amount=a.accumulated_amount,
                limit_amount=a.limit_amount,
                remaining=a.remaining,
                is_met=a.is_met,
                plan_year=a.plan_year,
            )
            for a in accumulators
        ],
        age=member.age,
    )


@router.get("/{member_id}/eligibility", response_model=MemberEligibilityResponse)
def check_eligibility(
    member_id: str,
    service_date: date = Query(default_factory=date.today),
    db: Session = Depends(get_db),
):
    service = EligibilityService(db)
    return service.check_eligibility(member_id, service_date)


@router.get("/", response_model=list[MemberResponse])
def list_members(
    is_active: bool | None = None,
    plan_id: str | None = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: Session = Depends(get_db),
):
    query = db.query(Member)
    if is_active is not None:
        query = query.filter(Member.is_active == is_active)
    if plan_id:
        query = query.filter(Member.plan_id == plan_id)
    return query.offset(offset).limit(limit).all()
