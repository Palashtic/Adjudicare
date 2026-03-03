"""
Backfill script for claims adjudication engine.
- Backfills denial_reason/denial_code for denied claims with NULL values
- Creates admin users
- Creates work queue items
- Creates audit log entries
"""

import hashlib
import random
import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

from src.db.database import SessionLocal, init_db
from src.models.claim import Claim
from src.models.user import User, WorkQueueItem
from src.models.audit import AuditLog


# Denial reasons with distribution (weight, reason, code)
DENIAL_DISTRIBUTION = [
    (25, "Not medically necessary", "MN01"),
    (18, "Service not covered under plan", "SC01"),
    (15, "Prior authorization required but not obtained", "PA01"),
    (12, "Timely filing limit exceeded (>90 days)", "TF01"),
    (10, "Duplicate claim submission", "DU01"),
    (8, "Provider not in network", "NW01"),
    (5, "Invalid or missing diagnosis code", "DX01"),
    (4, "Exceeds benefit maximum", "BM01"),
    (3, "Coordination of benefits - other payer primary", "COB01"),
]


def _pick_denial_reason() -> tuple[str, str]:
    """Return (reason, code) using weighted random selection."""
    total = sum(w for w, _, _ in DENIAL_DISTRIBUTION)
    r = random.uniform(0, total)
    for weight, reason, code in DENIAL_DISTRIBUTION:
        r -= weight
        if r <= 0:
            return reason, code
    return DENIAL_DISTRIBUTION[0][1], DENIAL_DISTRIBUTION[0][2]


def _hash_password(plain: str) -> str:
    """Simple password hash for backfill (use bcrypt in production)."""
    return hashlib.sha256(f"cae_salt_{plain}".encode()).hexdigest()


def backfill_denial_reasons(db: Session) -> int:
    """Backfill denial_reason and denial_code for denied claims with NULL values."""
    claims = (
        db.query(Claim)
        .filter(
            and_(
                Claim.status == "denied",
                or_(Claim.denial_reason.is_(None), Claim.denial_reason == ""),
            )
        )
        .all()
    )
    count = 0
    BATCH = 100
    for i, claim in enumerate(claims):
        reason, code = _pick_denial_reason()
        claim.denial_reason = reason
        claim.denial_code = code
        count += 1
        if (i + 1) % BATCH == 0:
            db.commit()
            print(f"  Denial backfill: committed batch of {BATCH}")
    if count:
        db.commit()
    return count


def backfill_users(db: Session) -> list[User]:
    """Create 8 admin users if they do not already exist."""
    users_spec = [
        {
            "username": "admin.johnson",
            "email": "admin.johnson@blitzyhealth.com",
            "first_name": "Robert",
            "last_name": "Johnson",
            "role": "admin",
            "department": "Operations",
            "specialties": "Claims Administration, Compliance",
            "max_claim_authority": 100_000,
            "total_claims_processed": 50000,
            "accuracy_rate": 0.98,
            "is_online": True,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": True,
            "can_modify_rules": True,
            "can_export_data": True,
        },
        {
            "username": "supervisor.martinez",
            "email": "supervisor.martinez@blitzyhealth.com",
            "first_name": "Maria",
            "last_name": "Martinez",
            "role": "supervisor",
            "department": "Claims",
            "specialties": "Supervision, Quality Assurance",
            "max_claim_authority": 50_000,
            "total_claims_processed": 35000,
            "accuracy_rate": 0.97,
            "is_online": True,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": True,
            "can_modify_rules": False,
            "can_export_data": True,
        },
        {
            "username": "adjuster.chen",
            "email": "adjuster.chen@blitzyhealth.com",
            "first_name": "Jennifer",
            "last_name": "Chen",
            "role": "adjuster",
            "department": "Claims",
            "specialties": "Professional Claims, E&M",
            "max_claim_authority": 25_000,
            "total_claims_processed": 12000,
            "accuracy_rate": 0.96,
            "is_online": True,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": False,
            "can_modify_rules": False,
            "can_export_data": False,
        },
        {
            "username": "adjuster.williams",
            "email": "adjuster.williams@blitzyhealth.com",
            "first_name": "David",
            "last_name": "Williams",
            "role": "adjuster",
            "department": "Claims",
            "specialties": "Institutional Claims, Facility",
            "max_claim_authority": 25_000,
            "total_claims_processed": 9500,
            "accuracy_rate": 0.94,
            "is_online": False,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": False,
            "can_modify_rules": False,
            "can_export_data": False,
        },
        {
            "username": "adjuster.patel",
            "email": "adjuster.patel@blitzyhealth.com",
            "first_name": "Priya",
            "last_name": "Patel",
            "role": "adjuster",
            "department": "Claims",
            "specialties": "Pharmacy, Prior Auth",
            "max_claim_authority": 25_000,
            "total_claims_processed": 8000,
            "accuracy_rate": 0.95,
            "is_online": True,
            "is_available": False,
            "can_view_phi": True,
            "can_approve_appeals": False,
            "can_modify_rules": False,
            "can_export_data": False,
        },
        {
            "username": "analyst.kim",
            "email": "analyst.kim@blitzyhealth.com",
            "first_name": "James",
            "last_name": "Kim",
            "role": "analyst",
            "department": "Analytics",
            "specialties": "Data Analysis, Reporting",
            "max_claim_authority": 5_000,
            "total_claims_processed": 5000,
            "accuracy_rate": 0.99,
            "is_online": True,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": False,
            "can_modify_rules": False,
            "can_export_data": True,
        },
        {
            "username": "auditor.garcia",
            "email": "auditor.garcia@blitzyhealth.com",
            "first_name": "Elena",
            "last_name": "Garcia",
            "role": "auditor",
            "department": "Compliance",
            "specialties": "Audit, Quality Review",
            "max_claim_authority": 10_000,
            "total_claims_processed": 15000,
            "accuracy_rate": 0.98,
            "is_online": False,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": False,
            "can_modify_rules": False,
            "can_export_data": True,
        },
        {
            "username": "member.services.taylor",
            "email": "member.services.taylor@blitzyhealth.com",
            "first_name": "Sarah",
            "last_name": "Taylor",
            "role": "member_services",
            "department": "Member Services",
            "specialties": "Member Inquiries, Appeals Support",
            "max_claim_authority": 2_500,
            "total_claims_processed": 7000,
            "accuracy_rate": 0.92,
            "is_online": True,
            "is_available": True,
            "can_view_phi": True,
            "can_approve_appeals": False,
            "can_modify_rules": False,
            "can_export_data": False,
        },
    ]

    created = []
    for spec in users_spec:
        existing = db.query(User).filter(User.username == spec["username"]).first()
        if existing:
            print(f"  User '{spec['username']}' already exists, skipping")
            created.append(existing)
            continue

        user = User(
            id=f"usr_{uuid.uuid4().hex[:12]}",
            username=spec["username"],
            email=spec["email"],
            first_name=spec["first_name"],
            last_name=spec["last_name"],
            password_hash=_hash_password("ChangeMe123!"),
            role=spec["role"],
            department=spec["department"],
            specialties=spec["specialties"],
            max_claim_authority=spec["max_claim_authority"],
            total_claims_processed=spec["total_claims_processed"],
            accuracy_rate=spec["accuracy_rate"],
            is_online=spec["is_online"],
            is_available=spec["is_available"],
            can_view_phi=spec["can_view_phi"],
            can_approve_appeals=spec["can_approve_appeals"],
            can_modify_rules=spec["can_modify_rules"],
            can_export_data=spec["can_export_data"],
        )
        db.add(user)
        created.append(user)
        print(f"  Created user: {spec['username']} ({spec['role']})")

    db.commit()
    return created


def backfill_work_queue(db: Session, adjuster_ids: list[str]) -> int:
    """Create 25 work queue items from denied/flagged claims."""
    # Get claims to use: denied or high fraud_score
    denied = (
        db.query(Claim)
        .filter(Claim.status == "denied")
        .limit(15)
        .all()
    )
    flagged = (
        db.query(Claim)
        .filter(
            and_(
                Claim.fraud_score >= 0.5,
                Claim.status.in_(["submitted", "pending_review", "flagged_fraud", "denied"]),
            )
        )
        .limit(15)
        .all()
    )
    all_claims = list({c.id: c for c in denied + flagged}.values())

    if not all_claims or not adjuster_ids:
        print("  Skipping work queue: no claims or adjusters")
        return 0

    # Build queue item specs: 8 fraud_review, 8 pend_review, 5 appeal, 4 qa_sample
    specs = []
    idx = 0

    for _ in range(8):
        if idx >= len(all_claims):
            break
        c = all_claims[idx]
        specs.append({
            "claim_id": c.id,
            "member_id": c.member_id,
            "provider_npi": c.provider_npi,
            "claim_amount": c.total_charge_amount or 0,
            "queue_type": "fraud_review",
            "pend_reason": "High fraud score - manual review required",
            "priority": random.randint(1, 2),
        })
        idx += 1

    for _ in range(8):
        if idx >= len(all_claims):
            break
        c = all_claims[idx % len(all_claims)]
        specs.append({
            "claim_id": c.id,
            "member_id": c.member_id,
            "provider_npi": c.provider_npi,
            "claim_amount": c.total_charge_amount or 0,
            "queue_type": "pend_review",
            "pend_reason": "Missing documentation or prior auth",
            "priority": random.randint(3, 5),
        })
        idx += 1

    for _ in range(5):
        if idx >= len(all_claims):
            break
        c = all_claims[idx % len(all_claims)]
        specs.append({
            "claim_id": c.id,
            "member_id": c.member_id,
            "provider_npi": c.provider_npi,
            "claim_amount": c.total_charge_amount or 0,
            "queue_type": "appeal",
            "pend_reason": "Member appealed denial",
            "priority": random.randint(2, 3),
        })
        idx += 1

    for _ in range(4):
        if idx >= len(all_claims):
            break
        c = all_claims[idx % len(all_claims)]
        specs.append({
            "claim_id": c.id,
            "member_id": c.member_id,
            "provider_npi": c.provider_npi,
            "claim_amount": c.total_charge_amount or 0,
            "queue_type": "qa_sample",
            "pend_reason": "Random QA audit sample",
            "priority": random.randint(7, 8),
        })
        idx += 1

    statuses = ["queued", "queued", "assigned", "assigned", "in_progress", "completed"]
    created = 0
    now = datetime.now(timezone.utc)

    for i, spec in enumerate(specs):
        # Check if we already have a work queue item for this claim+type
        existing = (
            db.query(WorkQueueItem)
            .filter(
                WorkQueueItem.claim_id == spec["claim_id"],
                WorkQueueItem.queue_type == spec["queue_type"],
            )
            .first()
        )
        if existing:
            continue

        status = random.choice(statuses)
        sla_hours = 24 if spec["queue_type"] == "fraud_review" else 48
        sla_deadline = now + timedelta(hours=sla_hours)

        assigned_to = None
        assigned_at = None
        started_at = None
        completed_at = None
        resolution = None

        if status in ("assigned", "in_progress", "completed"):
            assigned_to = random.choice(adjuster_ids)
            assigned_at = now - timedelta(hours=random.randint(1, 12))
        if status in ("in_progress", "completed"):
            started_at = (assigned_at or now) + timedelta(minutes=5)
        if status == "completed":
            completed_at = (started_at or now) + timedelta(minutes=random.randint(10, 60))
            resolution = random.choice(["approved", "denied", "partial"])

        item = WorkQueueItem(
            claim_id=spec["claim_id"],
            member_id=spec["member_id"],
            provider_npi=spec["provider_npi"],
            claim_amount=spec["claim_amount"],
            queue_type=spec["queue_type"],
            pend_reason=spec["pend_reason"],
            priority=spec["priority"],
            sla_deadline=sla_deadline,
            sla_hours=sla_hours,
            status=status,
            assigned_to=assigned_to,
            assigned_at=assigned_at,
            started_at=started_at,
            completed_at=completed_at,
            resolution=resolution,
            complexity_score=round(random.uniform(1.0, 2.0), 2),
        )
        db.add(item)
        created += 1

    db.commit()
    return created


def backfill_audit_logs(
    db: Session,
    user_ids: list[str],
    claim_ids: list[str],
    member_ids: list[str],
) -> int:
    """Create 50 audit log entries over the last 7 days."""
    # claim_action events
    actions_view = [{"event_type": "claim_action", "action": "view", "resource_type": "claim"}]
    actions_approve = [{"event_type": "claim_action", "action": "approve", "resource_type": "claim"}]
    actions_deny = [{"event_type": "claim_action", "action": "deny", "resource_type": "claim"}]

    # phi_access
    phi_events = [
        {"event_type": "phi_access", "action": "view", "resource_type": "member"},
        {"event_type": "phi_access", "action": "search", "resource_type": "member"},
    ]

    # login/logout
    auth_events = [
        {"event_type": "login", "action": "login", "resource_type": "report"},
        {"event_type": "logout", "action": "logout", "resource_type": "report"},
    ]

    # config_change
    config_events = [
        {"event_type": "config_change", "action": "update", "resource_type": "plan"},
        {"event_type": "config_change", "action": "update", "resource_type": "report"},
    ]

    all_event_specs = (
        actions_view * 12
        + actions_approve * 8
        + actions_deny * 5
        + phi_events * 6
        + auth_events * 8
        + config_events * 4
    )
    random.shuffle(all_event_specs)
    event_specs = all_event_specs[:50]

    now = datetime.now(timezone.utc)
    base_time = now - timedelta(days=7)
    created = 0

    for spec in event_specs:
        ts = base_time + timedelta(seconds=random.randint(0, 7 * 24 * 3600))
        actor_id = random.choice(user_ids)
        actor_role = random.choice(["admin", "supervisor", "adjuster", "analyst", "auditor"])

        resource_id = None
        if spec["resource_type"] == "claim" and claim_ids:
            resource_id = random.choice(claim_ids)
        elif spec["resource_type"] == "member" and member_ids:
            resource_id = random.choice(member_ids)

        desc_map = {
            ("claim_action", "view"): f"Viewed claim {resource_id or 'N/A'}",
            ("claim_action", "approve"): f"Approved claim {resource_id or 'N/A'}",
            ("claim_action", "deny"): f"Denied claim {resource_id or 'N/A'}",
            ("phi_access", "view"): f"Viewed member record {resource_id or 'N/A'}",
            ("phi_access", "search"): "Searched member records",
            ("login", "login"): "User logged in",
            ("logout", "logout"): "User logged out",
            ("config_change", "update"): f"Updated {spec['resource_type']} configuration",
        }
        desc = desc_map.get(
            (spec["event_type"], spec["action"]),
            f"{spec['action']} on {spec['resource_type']}",
        )

        phi_accessed = spec["event_type"] == "phi_access" or (
            spec["event_type"] == "claim_action" and spec["action"] in ("view", "approve", "deny")
        )

        entry = AuditLog(
            timestamp=ts,
            event_type=spec["event_type"],
            actor_id=actor_id,
            actor_role=actor_role,
            actor_ip=f"192.168.1.{random.randint(1, 254)}",
            action=spec["action"],
            resource_type=spec["resource_type"],
            resource_id=resource_id,
            description=desc,
            phi_accessed=phi_accessed,
            success=True,
        )
        db.add(entry)
        created += 1

    db.commit()
    return created


def main():
    print("Initializing database...")
    init_db()

    db = SessionLocal()
    try:
        print("\n1. Backfilling denial_reason for denied claims...")
        n_denial = backfill_denial_reasons(db)
        print(f"   Updated {n_denial} claims with denial reasons.\n")

        print("2. Creating admin users...")
        users = backfill_users(db)
        print(f"   Total users: {len(users)}\n")

        adjuster_ids = [u.id for u in users if u.role == "adjuster"]
        if not adjuster_ids:
            adjuster_ids = [u.id for u in users][:3]

        print("3. Creating work queue items...")
        n_queue = backfill_work_queue(db, adjuster_ids)
        print(f"   Created {n_queue} work queue items.\n")

        claim_ids = [r.id for r in db.query(Claim.id).limit(100).all()]
        member_ids = list(
            {c.member_id for c in db.query(Claim.member_id).distinct().limit(50).all()}
        )

        print("4. Creating audit log entries...")
        n_audit = backfill_audit_logs(db, [u.id for u in users], claim_ids, member_ids)
        print(f"   Created {n_audit} audit log entries.\n")

        print("Backfill complete.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
