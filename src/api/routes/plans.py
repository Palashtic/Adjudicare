from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from src.db.database import get_db
from src.models.plan import Plan, PlanBenefit
from src.schemas.plan import (
    PlanCreate,
    PlanResponse,
    PlanBenefitCreate,
    PlanBenefitResponse,
)

router = APIRouter(prefix="/plans", tags=["Plans"])


@router.post("/", response_model=PlanResponse, status_code=201)
def create_plan(plan_data: PlanCreate, db: Session = Depends(get_db)):
    existing = db.query(Plan).filter(Plan.id == plan_data.id).first()
    if existing:
        raise HTTPException(status_code=409, detail=f"Plan {plan_data.id} already exists")
    plan = Plan(**plan_data.model_dump())
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan


@router.get("/{plan_id}", response_model=PlanResponse)
def get_plan(plan_id: str, db: Session = Depends(get_db)):
    plan = db.query(Plan).filter(Plan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Plan {plan_id} not found")
    return plan


@router.get("/", response_model=list[PlanResponse])
def list_plans(
    plan_type: str | None = None,
    is_active: bool | None = None,
    limit: int = Query(50, le=200),
    db: Session = Depends(get_db),
):
    query = db.query(Plan)
    if plan_type:
        query = query.filter(Plan.plan_type == plan_type)
    if is_active is not None:
        query = query.filter(Plan.is_active == is_active)
    return query.limit(limit).all()


@router.post("/{plan_id}/benefits", response_model=PlanBenefitResponse, status_code=201)
def add_plan_benefit(plan_id: str, benefit_data: PlanBenefitCreate, db: Session = Depends(get_db)):
    plan = db.query(Plan).filter(Plan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Plan {plan_id} not found")

    benefit = PlanBenefit(plan_id=plan_id, **benefit_data.model_dump(exclude={"plan_id"}))
    db.add(benefit)
    db.commit()
    db.refresh(benefit)
    return benefit


@router.get("/{plan_id}/benefits", response_model=list[PlanBenefitResponse])
def list_plan_benefits(plan_id: str, db: Session = Depends(get_db)):
    plan = db.query(Plan).filter(Plan.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail=f"Plan {plan_id} not found")
    return db.query(PlanBenefit).filter(PlanBenefit.plan_id == plan_id).all()
