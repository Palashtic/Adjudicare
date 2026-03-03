"""
Synthetic data generator for the claims adjudication engine.
Creates realistic health insurance data at scale (millions of records).
"""

import argparse
import logging
import random
import uuid
from datetime import date, datetime, timedelta

import numpy as np

from src.db.database import SessionLocal, init_db, Base, engine
from src.models.claim import Claim, ClaimLine
from src.models.member import Member, MemberAccumulator
from src.models.plan import Plan, PlanBenefit
from src.models.provider import Provider
from src.utils.codes import SAMPLE_CPT_CODES, SAMPLE_ICD10_CODES
from src.utils.constants import ClaimStatus, ClaimType, NetworkStatus, PlaceOfService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Name lists for realistic data (50+ first names, 50+ last names)
FIRST_NAMES = [
    "James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda",
    "William", "Elizabeth", "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica",
    "Thomas", "Sarah", "Charles", "Karen", "Christopher", "Lisa", "Daniel", "Nancy",
    "Matthew", "Betty", "Anthony", "Margaret", "Mark", "Sandra", "Donald", "Ashley",
    "Steven", "Kimberly", "Paul", "Emily", "Andrew", "Donna", "Joshua", "Michelle",
    "Kenneth", "Carol", "Kevin", "Amanda", "Brian", "Dorothy", "George", "Melissa",
    "Timothy", "Deborah", "Ronald", "Stephanie", "Edward", "Rebecca", "Jason", "Sharon",
    "Ryan", "Laura", "Jacob", "Cynthia", "Gary", "Kathleen", "Nicholas", "Amy",
]

LAST_NAMES = [
    "Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis",
    "Rodriguez", "Martinez", "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson",
    "Thomas", "Taylor", "Moore", "Jackson", "Martin", "Lee", "Perez", "Thompson",
    "White", "Harris", "Sanchez", "Clark", "Ramirez", "Lewis", "Robinson", "Walker",
    "Young", "Allen", "King", "Wright", "Scott", "Torres", "Nguyen", "Hill",
    "Flores", "Green", "Adams", "Nelson", "Baker", "Hall", "Rivera", "Campbell",
    "Mitchell", "Carter", "Roberts", "Chen", "Phillips", "Evans", "Turner", "Parker",
    "Edwards", "Collins", "Stewart", "Morris", "Morales", "Murphy", "Cook", "Rogers",
    "Morgan", "Peterson", "Cooper", "Reed", "Bailey", "Bell", "Gomez", "Kelly",
]

# US cities with states (20+ major cities)
US_CITIES = [
    ("New York", "NY"), ("Los Angeles", "CA"), ("Chicago", "IL"), ("Houston", "TX"),
    ("Phoenix", "AZ"), ("Philadelphia", "PA"), ("San Antonio", "TX"), ("San Diego", "CA"),
    ("Dallas", "TX"), ("San Jose", "CA"), ("Austin", "TX"), ("Jacksonville", "FL"),
    ("Fort Worth", "TX"), ("Columbus", "OH"), ("Charlotte", "NC"), ("San Francisco", "CA"),
    ("Indianapolis", "IN"), ("Seattle", "WA"), ("Denver", "CO"), ("Boston", "MA"),
    ("Nashville", "TN"), ("Detroit", "MI"), ("Portland", "OR"), ("Las Vegas", "NV"),
]

# Provider specialties
PROVIDER_SPECIALTIES = [
    "Family Medicine", "Internal Medicine", "Cardiology", "Orthopedics", "Dermatology",
    "Emergency Medicine", "General Surgery", "Psychiatry", "OB/GYN", "Pediatrics",
    "Radiology", "Anesthesiology", "Neurology", "Pulmonology", "Gastroenterology",
    "Ophthalmology", "Urology", "ENT", "Oncology", "Rheumatology",
]

# CPT category to place of service mapping
CPT_TO_POS = {
    "E&M": PlaceOfService.OFFICE.value,
    "ER": PlaceOfService.EMERGENCY_ROOM.value,
    "Lab": PlaceOfService.LAB.value,
    "Radiology": PlaceOfService.OUTPATIENT_HOSPITAL.value,
    "Immunization": PlaceOfService.OFFICE.value,
    "Preventive": PlaceOfService.OFFICE.value,
    "Telehealth": PlaceOfService.TELEHEALTH.value,
    "Surgery": PlaceOfService.AMBULATORY_SURGICAL.value,
}

# ICD-10 codes with weights (higher = more common)
ICD10_WEIGHTS = [
    8, 7, 9, 6, 5, 4, 3, 7, 6, 8, 9, 5, 4, 5, 6, 7, 3, 4, 5, 6,
]

BATCH_SIZE = 5000


class SyntheticDataGenerator:
    """Generates synthetic health insurance data at scale."""

    def __init__(
        self,
        num_members: int = 10000,
        num_providers: int = 500,
        num_claims: int = 100000,
        seed: int = 42,
    ):
        self.num_members = num_members
        self.num_providers = num_providers
        self.num_claims = num_claims
        self.seed = seed
        random.seed(seed)
        self._rng = np.random.default_rng(seed)

        self._plan_ids: list[str] = []
        self._provider_npis: list[str] = []
        self._member_ids: list[str] = []
        self._member_data: dict[str, dict] = {}  # member_id -> {plan_id, pcp_npi, ...}

    def generate_all(self) -> None:
        """Orchestrates full generation: plans -> providers -> members -> claims -> accumulators."""
        logger.info("Starting full synthetic data generation")
        init_db()

        self._generate_plans()
        self._generate_providers(self.num_providers)
        self._generate_members(self.num_members)
        self._generate_claims(self.num_claims)
        self._generate_accumulators()

        logger.info("Synthetic data generation complete")

    def _generate_plans(self) -> None:
        """Create the three plan types: PPO Gold, HMO Silver, HDHP Bronze."""
        logger.info("Generating plans")
        db = SessionLocal()
        try:
            existing = db.query(Plan).count()
            if existing > 0:
                self._plan_ids = [p.id for p in db.query(Plan).all()]
                logger.info("Plans already exist (%d), skipping creation", existing)
                return

            plan_year = 2026
            plans_data = [
                {
                    "id": "PPO-GOLD-2026",
                    "name": "PPO Gold",
                    "plan_type": "PPO",
                    "metal_tier": "gold",
                    "plan_year": plan_year,
                    "in_network_deductible_individual": 500.0,
                    "in_network_deductible_family": 1000.0,
                    "in_network_oop_max_individual": 5000.0,
                    "in_network_oop_max_family": 10000.0,
                    "in_network_coinsurance": 0.20,
                    "in_network_copay_pcp": 20.0,
                    "in_network_copay_specialist": 40.0,
                    "in_network_copay_er": 200.0,
                    "in_network_copay_urgent_care": 60.0,
                    "oon_deductible_individual": 1000.0,
                    "oon_oop_max_individual": 10000.0,
                    "oon_coinsurance": 0.40,
                    "effective_date": date(2025, 1, 1),
                    "preventive_covered_100": True,
                },
                {
                    "id": "HMO-SILVER-2026",
                    "name": "HMO Silver",
                    "plan_type": "HMO",
                    "metal_tier": "silver",
                    "plan_year": plan_year,
                    "in_network_deductible_individual": 1500.0,
                    "in_network_deductible_family": 3000.0,
                    "in_network_oop_max_individual": 7500.0,
                    "in_network_oop_max_family": 15000.0,
                    "in_network_coinsurance": 0.25,
                    "in_network_copay_pcp": 30.0,
                    "in_network_copay_specialist": 60.0,
                    "in_network_copay_er": 350.0,
                    "in_network_copay_urgent_care": 90.0,
                    "oon_deductible_individual": 0.0,
                    "oon_oop_max_individual": 0.0,
                    "oon_coinsurance": 0.0,
                    "effective_date": date(2025, 1, 1),
                    "preventive_covered_100": True,
                },
                {
                    "id": "HDHP-BRONZE-2026",
                    "name": "HDHP Bronze",
                    "plan_type": "HDHP",
                    "metal_tier": "bronze",
                    "plan_year": plan_year,
                    "in_network_deductible_individual": 6000.0,
                    "in_network_deductible_family": 12000.0,
                    "in_network_oop_max_individual": 8000.0,
                    "in_network_oop_max_family": 16000.0,
                    "in_network_coinsurance": 0.30,
                    "in_network_copay_pcp": 0.0,
                    "in_network_copay_specialist": 0.0,
                    "in_network_copay_er": 0.0,
                    "in_network_copay_urgent_care": 0.0,
                    "oon_deductible_individual": 12000.0,
                    "oon_oop_max_individual": 16000.0,
                    "oon_coinsurance": 0.50,
                    "effective_date": date(2025, 1, 1),
                    "preventive_covered_100": True,
                },
            ]

            for p in plans_data:
                plan = Plan(**p)
                db.add(plan)
                self._plan_ids.append(plan.id)
                # Add basic plan benefits
                for cat in ["E&M", "Lab", "Radiology", "Preventive", "Immunization"]:
                    benefit = PlanBenefit(
                        plan_id=plan.id,
                        service_category=cat,
                        requires_prior_auth=False,
                        requires_referral=(plan.plan_type == "HMO" and cat != "E&M"),
                        is_covered=True,
                    )
                    db.add(benefit)

            db.commit()
            logger.info("Created %d plans", len(self._plan_ids))
        finally:
            db.close()

    def generate_providers(self, n: int) -> None:
        """Generate n providers with realistic attributes."""
        self._generate_providers(n)

    def _generate_providers(self, n: int) -> None:
        logger.info("Generating %d providers", n)
        used_npis: set[str] = set()
        providers: list[Provider] = []
        provider_types_weights = ["physician", "physician", "physician", "facility", "lab"]

        for i in range(n):
            while True:
                npi = f"{random.randint(1000000000, 9999999999)}"
                if npi not in used_npis:
                    used_npis.add(npi)
                    break

            city, state = random.choice(US_CITIES)
            provider_type = random.choice(provider_types_weights)

            if provider_type == "physician":
                first_name = random.choice(FIRST_NAMES)
                last_name = random.choice(LAST_NAMES)
                org_name = None
            elif provider_type == "facility":
                first_name = None
                last_name = None
                org_name = f"{city} {random.choice(['Medical Center', 'Hospital', 'Surgical Center'])}"
            else:
                first_name = None
                last_name = None
                org_name = f"{city} Lab & Diagnostics"

            # Network status: 85% in_network, 10% tier2, 5% out_of_network
            r = random.random()
            if r < 0.85:
                network_status = NetworkStatus.IN_NETWORK.value
                network_tier = "tier1"
            elif r < 0.95:
                network_status = NetworkStatus.TIER2.value
                network_tier = "tier2"
            else:
                network_status = NetworkStatus.OUT_OF_NETWORK.value
                network_tier = "out_of_network"

            contracted_rate = round(random.uniform(0.6, 1.3), 3)
            fraud_score = random.betavariate(2, 10) if random.random() < 0.05 else random.betavariate(1, 15)

            cred_date = date(2023, random.randint(1, 12), random.randint(1, 28))

            provider = Provider(
                npi=npi,
                first_name=first_name,
                last_name=last_name,
                organization_name=org_name,
                provider_type=provider_type,
                specialty=random.choice(PROVIDER_SPECIALTIES) if provider_type == "physician" else None,
                taxonomy_code=f"207R{random.randint(10000, 99999)}" if provider_type == "physician" else None,
                address_line1=f"{random.randint(1, 9999)} Main St",
                city=city,
                state=state,
                zip_code=f"{random.randint(10000, 99999)}",
                phone=f"555-{random.randint(100, 999)}-{random.randint(1000, 9999)}",
                network_status=network_status,
                network_tier=network_tier,
                contracted_rate_modifier=contracted_rate,
                credentialing_date=cred_date,
                contract_effective_date=cred_date,
                fraud_score=round(fraud_score, 4),
            )
            providers.append(provider)
            self._provider_npis.append(npi)

        db = SessionLocal()
        try:
            for i in range(0, len(providers), BATCH_SIZE):
                batch = providers[i : i + BATCH_SIZE]
                db.bulk_save_objects(batch)
                db.commit()
                if (i + BATCH_SIZE) % 10000 == 0 or i + len(batch) >= len(providers):
                    logger.info("Inserted %d / %d providers", min(i + len(batch), len(providers)), n)
        finally:
            db.close()

        logger.info("Generated %d providers", n)

    def generate_members(self, n: int) -> None:
        """Generate n members with realistic attributes."""
        self._generate_members(n)

    def _generate_members(self, n: int) -> None:
        logger.info("Generating %d members", n)
        if not self._provider_npis:
            raise ValueError("Generate providers before members (for PCP assignment)")

        # Plan distribution: 40% PPO Gold, 35% HMO Silver, 25% HDHP Bronze
        preferred_order = ["PPO-GOLD-2026", "HMO-SILVER-2026", "HDHP-BRONZE-2026"]
        available = [p for p in preferred_order if p in self._plan_ids]
        if not available:
            available = self._plan_ids
        weights = [40, 35, 25][: len(available)]
        if len(weights) < len(available):
            weights = weights + [25] * (len(available) - len(weights))
        plan_choices = []
        for pid, w in zip(available, weights):
            plan_choices.extend([pid] * w)

        # Age weights: more 25-65
        def sample_age() -> int:
            r = random.random()
            if r < 0.05:
                return random.randint(0, 24)
            elif r < 0.75:
                return random.randint(25, 65)
            else:
                return random.randint(66, 90)

        members: list[Member] = []
        for i in range(n):
            member_id = f"MEM-{i + 1:08d}"
            first_name = random.choice(FIRST_NAMES)
            last_name = random.choice(LAST_NAMES)
            age = sample_age()
            birth_year = date.today().year - age
            dob = date(birth_year, random.randint(1, 12), random.randint(1, 28))
            gender = random.choice(["M", "F"])

            plan_id = random.choice(plan_choices)
            # Random effective date in 2025-2026
            effective_date = date(
                2025 if random.random() < 0.6 else 2026,
                random.randint(1, 12),
                random.randint(1, 28),
            )
            termination_date = None
            if random.random() < 0.05:
                termination_date = effective_date + timedelta(days=random.randint(30, 365))
            is_active = termination_date is None

            city, state = random.choice(US_CITIES)
            pcp_npi = random.choice(self._provider_npis) if random.random() < 0.9 else None

            member = Member(
                id=member_id,
                first_name=first_name,
                last_name=last_name,
                date_of_birth=dob,
                gender=gender,
                ssn_last_four=f"{random.randint(1000, 9999)}" if random.random() < 0.8 else None,
                address_line1=f"{random.randint(1, 9999)} Oak Ave",
                city=city,
                state=state,
                zip_code=f"{random.randint(10000, 99999)}",
                plan_id=plan_id,
                group_number=f"GRP{random.randint(1000, 9999)}",
                subscriber_id=f"SUB{random.randint(10000, 99999)}",
                relationship_to_subscriber="self",
                effective_date=effective_date,
                termination_date=termination_date,
                is_active=is_active,
                pcp_provider_id=pcp_npi,
            )
            members.append(member)
            self._member_ids.append(member_id)
            self._member_data[member_id] = {
                "plan_id": plan_id,
                "pcp_npi": pcp_npi,
                "effective_date": effective_date,
                "termination_date": termination_date,
                "is_active": is_active,
            }

        db = SessionLocal()
        try:
            for i in range(0, len(members), BATCH_SIZE):
                batch = members[i : i + BATCH_SIZE]
                db.bulk_save_objects(batch)
                db.commit()
                if (i + BATCH_SIZE) % 10000 == 0 or i + len(batch) >= len(members):
                    logger.info("Inserted %d / %d members", min(i + len(batch), len(members)), n)
        finally:
            db.close()

        logger.info("Generated %d members", n)

    def generate_claims(self, n: int) -> None:
        """Generate n claims with realistic attributes."""
        self._generate_claims(n)

    def _generate_claims(self, n: int) -> None:
        logger.info("Generating %d claims", n)
        if not self._member_ids or not self._provider_npis:
            raise ValueError("Generate members and providers before claims")

        icd10_codes = list(SAMPLE_ICD10_CODES.keys())
        cpt_codes = list(SAMPLE_CPT_CODES.keys())

        # Status distribution: 70% approved, 15% denied, 10% pending, 5% flagged
        status_choices = (
            [ClaimStatus.APPROVED.value] * 70
            + [ClaimStatus.DENIED.value] * 15
            + [ClaimStatus.PENDING_REVIEW.value] * 10
            + [ClaimStatus.FLAGGED_FRAUD.value] * 5
        )

        # Service date: weighted toward recent months
        def sample_service_date() -> date:
            days_ago = int(self._rng.exponential(90))
            days_ago = min(days_ago, 365)
            return date.today() - timedelta(days=days_ago)

        inserted = 0
        for batch_start in range(0, n, BATCH_SIZE):
            batch_size_actual = min(BATCH_SIZE, n - batch_start)
            claims_batch: list[Claim] = []
            lines_batch: list[ClaimLine] = []

            for _ in range(batch_size_actual):
                claim_id = f"CLM-{uuid.uuid4().hex[:20].upper()}"
                member_id = random.choice(self._member_ids)
                provider_npi = random.choice(self._provider_npis)

                service_date = sample_service_date()
                submission_date = service_date + timedelta(days=random.randint(0, 30))

                # Weighted ICD-10
                weights = ICD10_WEIGHTS[: len(icd10_codes)]
                primary_icd10 = random.choices(icd10_codes, weights=weights, k=1)[0]
                secondary_icd10 = random.choice(icd10_codes) if random.random() < 0.3 else None

                num_lines = random.randint(1, 5)
                total_charge = 0.0
                total_allowed = 0.0
                total_paid = 0.0
                total_member_resp = 0.0
                line_charge = 0.0
                line_allowed = 0.0
                line_paid = 0.0
                line_member = 0.0

                for line_num in range(num_lines):
                    cpt = random.choice(cpt_codes)
                    cpt_info = SAMPLE_CPT_CODES[cpt]
                    avg_cost = cpt_info["avg_cost"]
                    charge_amount = round(avg_cost * random.uniform(0.8, 2.5), 2)
                    category = cpt_info.get("category", "E&M")
                    pos = CPT_TO_POS.get(category, PlaceOfService.OFFICE.value)

                    allowed_amount = round(charge_amount * random.uniform(0.6, 1.0), 2)
                    paid_amount = allowed_amount if random.random() < 0.85 else 0.0
                    member_resp = round(allowed_amount * random.uniform(0.0, 0.3), 2)

                    line = ClaimLine(
                        claim_id=claim_id,
                        line_number=line_num + 1,
                        cpt_code=cpt,
                        modifier=None,
                        quantity=1,
                        charge_amount=charge_amount,
                        allowed_amount=allowed_amount,
                        paid_amount=paid_amount,
                        icd10_pointer="1",
                        place_of_service=pos,
                        adjudication_status=ClaimStatus.APPROVED.value if paid_amount > 0 else ClaimStatus.DENIED.value,
                    )
                    lines_batch.append(line)
                    line_charge += charge_amount
                    line_allowed += allowed_amount
                    line_paid += paid_amount
                    line_member += member_resp

                total_charge = line_charge
                total_allowed = line_allowed
                total_paid = line_paid
                total_member_resp = line_member

                status = random.choice(status_choices)
                if status in (ClaimStatus.DENIED.value, ClaimStatus.PENDING_REVIEW.value):
                    total_paid = 0.0
                    total_member_resp = 0.0

                fraud_score = round(float(np.clip(self._rng.normal(0.1, 0.15), 0, 1)), 4)
                if random.random() < 0.03:
                    fraud_score = round(random.uniform(0.5, 0.95), 4)

                copay_amt = round(total_allowed * 0.1, 2) if total_paid > 0 else 0.0
                coins_amt = round(total_allowed * 0.15, 2) if total_paid > 0 else 0.0
                ded_amt = round(total_allowed * 0.05, 2) if total_paid > 0 else 0.0

                claim = Claim(
                    id=claim_id,
                    member_id=member_id,
                    provider_npi=provider_npi,
                    claim_type=ClaimType.PROFESSIONAL.value,
                    status=status,
                    service_date=service_date,
                    submission_date=submission_date,
                    adjudication_date=submission_date + timedelta(days=random.randint(1, 5)) if status != ClaimStatus.PENDING_REVIEW.value else None,
                    place_of_service=CPT_TO_POS.get("E&M", PlaceOfService.OFFICE.value),
                    primary_icd10=primary_icd10,
                    secondary_icd10=secondary_icd10,
                    tertiary_icd10=None,
                    total_charge_amount=round(total_charge, 2),
                    allowed_amount=round(total_allowed, 2),
                    paid_amount=round(total_paid, 2),
                    member_responsibility=round(total_member_resp, 2),
                    copay_amount=copay_amt,
                    coinsurance_amount=coins_amt,
                    deductible_amount=ded_amt,
                    network_status=NetworkStatus.IN_NETWORK.value,
                    is_preventive=primary_icd10 in ("Z00.00", "Z23"),
                    fraud_score=fraud_score,
                )
                claims_batch.append(claim)

            db = SessionLocal()
            try:
                db.bulk_save_objects(claims_batch)
                db.bulk_save_objects(lines_batch)
                db.commit()
                inserted += len(claims_batch)
                if inserted % 10000 == 0 or inserted >= n:
                    logger.info("Inserted %d / %d claims", inserted, n)
            finally:
                db.close()

            claims_batch.clear()
            lines_batch.clear()

        logger.info("Generated %d claims", n)

    def generate_accumulators(self) -> None:
        """Create deductible and OOP max accumulators for all active members."""
        self._generate_accumulators()

    def _generate_accumulators(self) -> None:
        logger.info("Generating accumulators for active members")
        db = SessionLocal()
        try:
            from src.models.plan import Plan

            active_members = [
                (mid, data) for mid, data in self._member_data.items() if data.get("is_active", True)
            ]
            plan_year = 2026

            accumulators: list[MemberAccumulator] = []
            for member_id, data in active_members:
                plan_id = data["plan_id"]
                plan = db.query(Plan).filter(Plan.id == plan_id).first()
                if not plan:
                    continue
                ded_ind = plan.in_network_deductible_individual
                oop_ind = plan.in_network_oop_max_individual
                if ded_ind > 0:
                    acc = MemberAccumulator(
                        member_id=member_id,
                        plan_year=plan_year,
                        accumulator_type="deductible",
                        network_tier="in_network",
                        accumulated_amount=round(random.uniform(0, min(ded_ind * 0.5, 2000)), 2),
                        limit_amount=ded_ind,
                    )
                    accumulators.append(acc)
                if oop_ind > 0:
                    acc = MemberAccumulator(
                        member_id=member_id,
                        plan_year=plan_year,
                        accumulator_type="out_of_pocket_max",
                        network_tier="in_network",
                        accumulated_amount=round(random.uniform(0, min(oop_ind * 0.4, 3000)), 2),
                        limit_amount=oop_ind,
                    )
                    accumulators.append(acc)

            for i in range(0, len(accumulators), BATCH_SIZE):
                batch = accumulators[i : i + BATCH_SIZE]
                db.bulk_save_objects(batch)
                db.commit()
                logger.info("Inserted %d / %d accumulators", min(i + len(batch), len(accumulators)), len(accumulators))

            logger.info("Generated %d accumulators", len(accumulators))
        finally:
            db.close()


def main():
    parser = argparse.ArgumentParser(description="Synthetic data generator for claims adjudication engine")
    parser.add_argument("--members", type=int, default=10000, help="Number of members to generate")
    parser.add_argument("--providers", type=int, default=500, help="Number of providers to generate")
    parser.add_argument("--claims", type=int, default=100000, help="Number of claims to generate")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    parser.add_argument("--claims-only", action="store_true", help="Only generate claims (assumes plans, providers, members exist)")
    parser.add_argument("--accumulators-only", action="store_true", help="Only generate accumulators")
    args = parser.parse_args()

    gen = SyntheticDataGenerator(
        num_members=args.members,
        num_providers=args.providers,
        num_claims=args.claims,
        seed=args.seed,
    )

    if args.accumulators_only:
        db = SessionLocal()
        try:
            from src.models.member import Member
            members = db.query(Member).filter(Member.is_active == True).all()
            gen._member_ids = [m.id for m in members]
            gen._member_data = {}
            for m in members:
                gen._member_data[m.id] = {
                    "plan_id": m.plan_id,
                    "pcp_npi": m.pcp_provider_id,
                    "effective_date": m.effective_date,
                    "termination_date": m.termination_date,
                    "is_active": m.is_active,
                }
        finally:
            db.close()
        gen._generate_accumulators()
        return

    if args.claims_only:
        db = SessionLocal()
        try:
            from src.models.member import Member
            from src.models.provider import Provider
            members = db.query(Member).all()
            providers = db.query(Provider).all()
            gen._member_ids = [m.id for m in members]
            gen._provider_npis = [p.npi for p in providers]
            gen._member_data = {}
            for m in members:
                gen._member_data[m.id] = {
                    "plan_id": m.plan_id,
                    "pcp_npi": m.pcp_provider_id,
                    "effective_date": m.effective_date,
                    "termination_date": m.termination_date,
                    "is_active": m.is_active,
                }
        finally:
            db.close()
        gen._generate_claims(args.claims)
        return

    gen.generate_all()


if __name__ == "__main__":
    main()
