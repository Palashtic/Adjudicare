import sys
import os
import pytest
from datetime import date
from sqlalchemy import create_engine, StaticPool
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from src.db.database import Base, get_db
from src.models.member import Member, MemberAccumulator
from src.models.plan import Plan, PlanBenefit
from src.models.provider import Provider
from src.models.claim import Claim, ClaimLine
from src.models.eob import ExplanationOfBenefits
from src.models.authorization import PriorAuthorization, Referral
from src.models.appeal import Appeal, Grievance
from src.models.audit import AuditLog, ConfigChangeLog
from src.models.user import User, WorkQueueItem

TEST_ENGINE = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestSession = sessionmaker(bind=TEST_ENGINE)


@pytest.fixture(autouse=True)
def setup_db():
    Base.metadata.create_all(TEST_ENGINE)
    session = TestSession()
    _seed_test_data(session)
    session.close()
    yield
    Base.metadata.drop_all(TEST_ENGINE)


@pytest.fixture
def db_session(setup_db):
    session = TestSession()
    yield session
    session.rollback()
    session.close()


def _seed_test_data(db):
    plan = Plan(
        id="TEST-PPO",
        name="Test PPO Gold",
        plan_type="PPO",
        metal_tier="gold",
        plan_year=2026,
        in_network_deductible_individual=500.0,
        in_network_deductible_family=1000.0,
        in_network_oop_max_individual=4000.0,
        in_network_oop_max_family=8000.0,
        in_network_coinsurance=0.20,
        in_network_copay_pcp=25.0,
        in_network_copay_specialist=50.0,
        in_network_copay_er=250.0,
        in_network_copay_urgent_care=75.0,
        oon_deductible_individual=1500.0,
        oon_deductible_family=3000.0,
        oon_oop_max_individual=8000.0,
        oon_oop_max_family=16000.0,
        oon_coinsurance=0.40,
        preventive_covered_100=True,
        effective_date=date(2026, 1, 1),
    )
    db.add(plan)

    for category in ["E&M", "Lab", "Radiology", "Surgery", "Preventive", "ER", "Telehealth"]:
        db.add(PlanBenefit(
            plan_id="TEST-PPO",
            service_category=category,
            requires_prior_auth=(category == "Surgery"),
            is_covered=True,
        ))

    provider = Provider(
        npi="1111111111",
        first_name="Test",
        last_name="Doctor",
        provider_type="physician",
        specialty="Family Medicine",
        network_status="in_network",
        network_tier="tier1",
        contracted_rate_modifier=1.0,
        is_active=True,
        contract_effective_date=date(2025, 1, 1),
    )
    db.add(provider)

    oon_provider = Provider(
        npi="2222222222",
        first_name="Out",
        last_name="Network",
        provider_type="physician",
        specialty="Dermatology",
        network_status="out_of_network",
        contracted_rate_modifier=0.60,
        is_active=True,
    )
    db.add(oon_provider)

    member = Member(
        id="TEST-MBR-001",
        first_name="Jane",
        last_name="Doe",
        date_of_birth=date(1990, 5, 15),
        gender="F",
        plan_id="TEST-PPO",
        effective_date=date(2026, 1, 1),
        is_active=True,
    )
    db.add(member)

    terminated = Member(
        id="TEST-MBR-TERM",
        first_name="Termed",
        last_name="Member",
        date_of_birth=date(1985, 1, 1),
        gender="M",
        plan_id="TEST-PPO",
        effective_date=date(2025, 1, 1),
        termination_date=date(2025, 12, 31),
        is_active=False,
    )
    db.add(terminated)

    db.add(MemberAccumulator(
        member_id="TEST-MBR-001",
        plan_year=2026,
        accumulator_type="deductible",
        network_tier="in_network",
        accumulated_amount=0.0,
        limit_amount=500.0,
    ))
    db.add(MemberAccumulator(
        member_id="TEST-MBR-001",
        plan_year=2026,
        accumulator_type="out_of_pocket_max",
        network_tier="in_network",
        accumulated_amount=0.0,
        limit_amount=4000.0,
    ))

    db.commit()


@pytest.fixture
def app(setup_db):
    from src.main import app as fastapi_app

    def override_get_db():
        session = TestSession()
        try:
            yield session
        finally:
            session.close()

    fastapi_app.dependency_overrides[get_db] = override_get_db
    yield fastapi_app
    fastapi_app.dependency_overrides.clear()


@pytest.fixture
def client(app):
    from fastapi.testclient import TestClient
    return TestClient(app)
