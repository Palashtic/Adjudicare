"""
Seeds the database with realistic sample data for demonstration.
"""

from datetime import date
from sqlalchemy.orm import Session

from src.db.database import engine, SessionLocal, init_db
from src.models.member import Member, MemberAccumulator
from src.models.plan import Plan, PlanBenefit
from src.models.provider import Provider


def seed_plans(db: Session) -> None:
    plans = [
        Plan(
            id="PPO-GOLD-2026",
            name="UnitedHealth Gold PPO",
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
            description="Comprehensive PPO plan with broad network access and moderate cost sharing.",
        ),
        Plan(
            id="HMO-SILVER-2026",
            name="UnitedHealth Silver HMO",
            plan_type="HMO",
            metal_tier="silver",
            plan_year=2026,
            in_network_deductible_individual=2000.0,
            in_network_deductible_family=4000.0,
            in_network_oop_max_individual=7500.0,
            in_network_oop_max_family=15000.0,
            in_network_coinsurance=0.30,
            in_network_copay_pcp=30.0,
            in_network_copay_specialist=60.0,
            in_network_copay_er=300.0,
            in_network_copay_urgent_care=75.0,
            oon_deductible_individual=5000.0,
            oon_deductible_family=10000.0,
            oon_oop_max_individual=15000.0,
            oon_oop_max_family=30000.0,
            oon_coinsurance=0.50,
            preventive_covered_100=True,
            effective_date=date(2026, 1, 1),
            description="Cost-effective HMO plan requiring PCP referrals for specialty care.",
        ),
        Plan(
            id="HDHP-BRONZE-2026",
            name="UnitedHealth Bronze HDHP",
            plan_type="HDHP",
            metal_tier="bronze",
            plan_year=2026,
            in_network_deductible_individual=3500.0,
            in_network_deductible_family=7000.0,
            in_network_oop_max_individual=7500.0,
            in_network_oop_max_family=15000.0,
            in_network_coinsurance=0.20,
            in_network_copay_pcp=0.0,
            in_network_copay_specialist=0.0,
            in_network_copay_er=0.0,
            in_network_copay_urgent_care=0.0,
            oon_deductible_individual=7000.0,
            oon_deductible_family=14000.0,
            oon_oop_max_individual=15000.0,
            oon_oop_max_family=30000.0,
            oon_coinsurance=0.40,
            preventive_covered_100=True,
            effective_date=date(2026, 1, 1),
            description="High-deductible plan compatible with HSA. No copays; all costs apply to deductible.",
        ),
    ]

    for plan in plans:
        existing = db.query(Plan).filter(Plan.id == plan.id).first()
        if not existing:
            db.add(plan)

    db.flush()

    # add benefit rules
    benefit_configs = [
        ("PPO-GOLD-2026", "Surgery", True, False, True, None, None),
        ("PPO-GOLD-2026", "E&M", False, False, True, None, None),
        ("PPO-GOLD-2026", "Lab", False, False, True, None, None),
        ("PPO-GOLD-2026", "Radiology", False, False, True, None, None),
        ("PPO-GOLD-2026", "ER", False, False, True, None, None),
        ("PPO-GOLD-2026", "Preventive", False, False, True, None, None),
        ("PPO-GOLD-2026", "Telehealth", False, False, True, 15.0, None),
        ("PPO-GOLD-2026", "Immunization", False, False, True, 0.0, None),
        ("HMO-SILVER-2026", "Surgery", True, True, True, None, None),
        ("HMO-SILVER-2026", "E&M", False, False, True, None, None),
        ("HMO-SILVER-2026", "Lab", False, False, True, None, None),
        ("HMO-SILVER-2026", "Radiology", False, True, True, None, None),
        ("HMO-SILVER-2026", "ER", False, False, True, None, None),
        ("HMO-SILVER-2026", "Preventive", False, False, True, None, None),
        ("HMO-SILVER-2026", "Telehealth", False, False, True, 20.0, None),
        ("HDHP-BRONZE-2026", "Surgery", True, False, True, None, None),
        ("HDHP-BRONZE-2026", "E&M", False, False, True, None, None),
        ("HDHP-BRONZE-2026", "Lab", False, False, True, None, None),
        ("HDHP-BRONZE-2026", "Preventive", False, False, True, 0.0, 0.0),
    ]

    for plan_id, category, prior_auth, referral, covered, copay, coins in benefit_configs:
        existing = (
            db.query(PlanBenefit)
            .filter(PlanBenefit.plan_id == plan_id, PlanBenefit.service_category == category)
            .first()
        )
        if not existing:
            db.add(PlanBenefit(
                plan_id=plan_id,
                service_category=category,
                requires_prior_auth=prior_auth,
                requires_referral=referral,
                is_covered=covered,
                copay_override=copay,
                coinsurance_override=coins,
            ))

    db.flush()


def seed_providers(db: Session) -> None:
    providers = [
        Provider(
            npi="1234567890",
            first_name="Sarah",
            last_name="Chen",
            provider_type="physician",
            specialty="Family Medicine",
            taxonomy_code="207Q00000X",
            address_line1="100 Medical Center Dr",
            city="Minneapolis",
            state="MN",
            zip_code="55401",
            phone="612-555-0100",
            network_status="in_network",
            network_tier="tier1",
            contracted_rate_modifier=1.0,
            contract_effective_date=date(2025, 1, 1),
        ),
        Provider(
            npi="2345678901",
            first_name="James",
            last_name="Williams",
            provider_type="physician",
            specialty="Cardiology",
            taxonomy_code="207RC0000X",
            address_line1="200 Heart Center Blvd",
            city="Eden Prairie",
            state="MN",
            zip_code="55344",
            phone="952-555-0200",
            network_status="in_network",
            network_tier="tier1",
            contracted_rate_modifier=1.15,
            contract_effective_date=date(2025, 1, 1),
        ),
        Provider(
            npi="3456789012",
            organization_name="HealthPartners Urgent Care",
            provider_type="facility",
            specialty="Urgent Care",
            address_line1="300 Urgency Way",
            city="Bloomington",
            state="MN",
            zip_code="55431",
            phone="952-555-0300",
            network_status="in_network",
            network_tier="tier1",
            contracted_rate_modifier=1.0,
            contract_effective_date=date(2025, 1, 1),
        ),
        Provider(
            npi="4567890123",
            organization_name="Metro Emergency Center",
            provider_type="facility",
            specialty="Emergency Medicine",
            address_line1="400 Emergency Ln",
            city="St. Paul",
            state="MN",
            zip_code="55101",
            phone="651-555-0400",
            network_status="in_network",
            network_tier="tier1",
            contracted_rate_modifier=1.30,
            contract_effective_date=date(2025, 1, 1),
        ),
        Provider(
            npi="5678901234",
            first_name="Maria",
            last_name="Rodriguez",
            provider_type="physician",
            specialty="Orthopedic Surgery",
            taxonomy_code="207X00000X",
            address_line1="500 Bone & Joint Pkwy",
            city="Minnetonka",
            state="MN",
            zip_code="55345",
            phone="952-555-0500",
            network_status="in_network",
            network_tier="tier2",
            contracted_rate_modifier=1.20,
            contract_effective_date=date(2025, 1, 1),
        ),
        Provider(
            npi="6789012345",
            first_name="Robert",
            last_name="Kim",
            provider_type="physician",
            specialty="Dermatology",
            address_line1="600 Skin Care Ave",
            city="Wayzata",
            state="MN",
            zip_code="55391",
            network_status="out_of_network",
            contracted_rate_modifier=0.60,
        ),
    ]

    for provider in providers:
        existing = db.query(Provider).filter(Provider.npi == provider.npi).first()
        if not existing:
            db.add(provider)

    db.flush()


def seed_members(db: Session) -> None:
    members = [
        Member(
            id="MBR-001",
            first_name="John",
            last_name="Smith",
            date_of_birth=date(1985, 3, 15),
            gender="M",
            ssn_last_four="1234",
            address_line1="123 Main St",
            city="Minneapolis",
            state="MN",
            zip_code="55401",
            plan_id="PPO-GOLD-2026",
            group_number="GRP-100",
            subscriber_id="SUB-001",
            effective_date=date(2026, 1, 1),
            pcp_provider_id="1234567890",
        ),
        Member(
            id="MBR-002",
            first_name="Emily",
            last_name="Johnson",
            date_of_birth=date(1992, 7, 22),
            gender="F",
            ssn_last_four="5678",
            address_line1="456 Oak Ave",
            city="St. Paul",
            state="MN",
            zip_code="55102",
            plan_id="HMO-SILVER-2026",
            group_number="GRP-200",
            subscriber_id="SUB-002",
            effective_date=date(2026, 1, 1),
            pcp_provider_id="1234567890",
        ),
        Member(
            id="MBR-003",
            first_name="Michael",
            last_name="Davis",
            date_of_birth=date(1978, 11, 5),
            gender="M",
            address_line1="789 Elm Blvd",
            city="Eden Prairie",
            state="MN",
            zip_code="55344",
            plan_id="HDHP-BRONZE-2026",
            group_number="GRP-300",
            subscriber_id="SUB-003",
            effective_date=date(2026, 1, 1),
        ),
        Member(
            id="MBR-004",
            first_name="Sarah",
            last_name="Wilson",
            date_of_birth=date(2000, 1, 30),
            gender="F",
            address_line1="321 Pine St",
            city="Bloomington",
            state="MN",
            zip_code="55431",
            plan_id="PPO-GOLD-2026",
            group_number="GRP-100",
            subscriber_id="SUB-004",
            effective_date=date(2026, 1, 1),
            pcp_provider_id="1234567890",
        ),
        Member(
            id="MBR-TERM",
            first_name="Alex",
            last_name="Terminated",
            date_of_birth=date(1990, 6, 15),
            gender="M",
            plan_id="PPO-GOLD-2026",
            effective_date=date(2025, 1, 1),
            termination_date=date(2025, 12, 31),
            is_active=False,
        ),
    ]

    for member in members:
        existing = db.query(Member).filter(Member.id == member.id).first()
        if not existing:
            db.add(member)

    db.flush()

    # create accumulators for active members
    active_member_ids = ["MBR-001", "MBR-002", "MBR-003", "MBR-004"]
    plans_map = {
        "MBR-001": ("PPO-GOLD-2026", 500.0, 4000.0),
        "MBR-002": ("HMO-SILVER-2026", 2000.0, 7500.0),
        "MBR-003": ("HDHP-BRONZE-2026", 3500.0, 7500.0),
        "MBR-004": ("PPO-GOLD-2026", 500.0, 4000.0),
    }

    for member_id in active_member_ids:
        _, ded_limit, oop_limit = plans_map[member_id]

        for acc_type, limit in [("deductible", ded_limit), ("out_of_pocket_max", oop_limit)]:
            existing = (
                db.query(MemberAccumulator)
                .filter(
                    MemberAccumulator.member_id == member_id,
                    MemberAccumulator.plan_year == 2026,
                    MemberAccumulator.accumulator_type == acc_type,
                )
                .first()
            )
            if not existing:
                db.add(MemberAccumulator(
                    member_id=member_id,
                    plan_year=2026,
                    accumulator_type=acc_type,
                    network_tier="in_network",
                    accumulated_amount=0.0,
                    limit_amount=limit,
                ))

    db.flush()


def seed_all():
    init_db()
    db = SessionLocal()
    try:
        seed_plans(db)
        seed_providers(db)
        seed_members(db)
        db.commit()
        print("Database seeded successfully.")
    except Exception as e:
        db.rollback()
        print(f"Seeding failed: {e}")
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed_all()
