# Claims Adjudication Engine — API Reference

**Base URL:** `http://localhost:8000` (default)

**API Version:** v1 (`/api/v1`)

---

## Table of Contents

1. [Claims](#claims)
2. [Members](#members)
3. [Plans](#plans)
4. [Providers](#providers)
5. [EOB (Explanation of Benefits)](#eob-explanation-of-benefits)
6. [Analytics](#analytics)
7. [Prior Authorization](#prior-authorization)
8. [Appeals](#appeals)
9. [Admin](#admin)
10. [Search](#search)
11. [System](#system)

---

## Claims

### POST /api/v1/claims/

Submit a claim and immediately adjudicate it.

**Request Body:**

```json
{
  "member_id": "string",
  "provider_npi": "string (10 digits)",
  "claim_type": "professional|institutional|pharmacy|dental|vision",
  "service_date": "YYYY-MM-DD",
  "place_of_service": "string (default: 11)",
  "primary_icd10": "string",
  "secondary_icd10": "string | null",
  "tertiary_icd10": "string | null",
  "prior_auth_number": "string | null",
  "referral_number": "string | null",
  "lines": [
    {
      "cpt_code": "string (5 chars)",
      "modifier": "string | null",
      "quantity": 1,
      "charge_amount": 0.0,
      "icd10_pointer": "1",
      "place_of_service": "11",
      "rendering_provider_npi": "string | null"
    }
  ]
}
```

**Response Fields:** `claim_id`, `status`, `action`, `total_charges`, `allowed_amount`, `plan_paid`, `member_responsibility`, `copay`, `coinsurance`, `deductible_applied`, `fraud_score`, `fraud_flags`, `denial_reason`, `eob_id`, `processing_notes`

---

### POST /api/v1/claims/submit

Submit a claim without adjudication.

**Request Body:** Same as `POST /api/v1/claims/`

**Response Fields:** Full `ClaimResponse` (id, member_id, provider_npi, claim_type, status, service_date, lines, etc.)

---

### POST /api/v1/claims/{claim_id}/adjudicate

Adjudicate an existing submitted claim.

**Path Parameters:** `claim_id` (string)

**Response Fields:** Same as `POST /api/v1/claims/` (AdjudicationResult)

---

### GET /api/v1/claims/{claim_id}

Get claim by ID.

**Response Fields:** `id`, `member_id`, `provider_npi`, `claim_type`, `status`, `service_date`, `total_charge_amount`, `allowed_amount`, `paid_amount`, `lines`, `fraud_score`, etc.

---

### GET /api/v1/claims/

List claims with optional filters.

**Query Parameters:**
- `member_id` (string, optional)
- `status` (string, optional)
- `limit` (int, default 50, max 200)
- `offset` (int, default 0)

**Response:** Array of `ClaimSummary` (id, member_id, status, service_date, total_charge_amount, paid_amount, member_responsibility, fraud_score)

---

### GET /api/v1/claims/stats/summary

Claim statistics summary.

**Response Fields:** `total_claims`, `approved`, `denied`, `pending_review`, `total_charged`, `total_paid`, `savings_rate`, `avg_fraud_score`

---

## Members

### POST /api/v1/members/

Create a new member.

**Request Body:**

```json
{
  "id": "string (max 20)",
  "first_name": "string",
  "last_name": "string",
  "date_of_birth": "YYYY-MM-DD",
  "gender": "M|F|U",
  "plan_id": "string",
  "group_number": "string | null",
  "subscriber_id": "string | null",
  "relationship_to_subscriber": "self",
  "effective_date": "YYYY-MM-DD",
  "termination_date": "YYYY-MM-DD | null",
  "address_line1": "string | null",
  "city": "string | null",
  "state": "string | null",
  "zip_code": "string | null",
  "pcp_provider_id": "string | null"
}
```

**Response Fields:** Full member record with `id`, `is_active`, `created_at`

---

### GET /api/v1/members/{member_id}

Get member details including accumulators.

**Response Fields:** Full member + `accumulators` (array), `age`

---

### GET /api/v1/members/{member_id}/eligibility

Check member eligibility for a service date.

**Query Parameters:** `service_date` (YYYY-MM-DD, default: today)

**Response Fields:** `member_id`, `is_eligible`, `plan_id`, `plan_name`, `effective_date`, `termination_date`, `reason`

---

### GET /api/v1/members/

List members with optional filters.

**Query Parameters:**
- `is_active` (bool, optional)
- `plan_id` (string, optional)
- `limit` (int, default 50, max 200)
- `offset` (int, default 0)

---

## Plans

### POST /api/v1/plans/

Create a new plan.

**Request Body:**

```json
{
  "id": "string (max 20)",
  "name": "string",
  "plan_type": "HMO|PPO|EPO|POS|HDHP",
  "metal_tier": "string | null",
  "plan_year": 0,
  "in_network_deductible_individual": 0.0,
  "in_network_deductible_family": 0.0,
  "in_network_oop_max_individual": 0.0,
  "in_network_oop_max_family": 0.0,
  "in_network_coinsurance": 0.2,
  "in_network_copay_pcp": 25.0,
  "in_network_copay_specialist": 50.0,
  "in_network_copay_er": 250.0,
  "preventive_covered_100": true,
  "effective_date": "YYYY-MM-DD",
  "termination_date": "YYYY-MM-DD | null"
}
```

**Response Fields:** Full plan record

---

### GET /api/v1/plans/{plan_id}

Get plan by ID.

---

### GET /api/v1/plans/

List plans.

**Query Parameters:** `plan_type`, `is_active`, `limit`

---

### POST /api/v1/plans/{plan_id}/benefits

Add a benefit to a plan.

**Request Body:**

```json
{
  "plan_id": "string",
  "service_category": "string",
  "requires_prior_auth": false,
  "requires_referral": false,
  "is_covered": true,
  "visit_limit_per_year": null,
  "dollar_limit_per_year": null,
  "waiting_period_days": 0,
  "copay_override": null,
  "coinsurance_override": null
}
```

**Response Fields:** `id`, `plan_id`, `service_category`, etc.

---

### GET /api/v1/plans/{plan_id}/benefits

List plan benefits.

---

## Providers

### POST /api/v1/providers/

Create a new provider.

**Request Body:**

```json
{
  "npi": "string (10 digits)",
  "first_name": "string | null",
  "last_name": "string | null",
  "organization_name": "string | null",
  "provider_type": "string",
  "specialty": "string | null",
  "network_status": "in_network",
  "network_tier": "tier1",
  "contracted_rate_modifier": 1.0,
  "address_line1": "string | null",
  "city": "string | null",
  "state": "string | null",
  "zip_code": "string | null"
}
```

**Response Fields:** `npi`, `provider_type`, `network_status`, `total_claims_count`, `average_claim_amount`, `fraud_score`, etc.

---

### GET /api/v1/providers/{npi}

Get provider by NPI.

---

### GET /api/v1/providers/

List providers.

**Query Parameters:** `network_status`, `specialty`, `provider_type`, `is_active`, `limit`

---

## EOB (Explanation of Benefits)

### GET /api/v1/eob/{eob_id}

Get EOB by ID.

**Response Fields:** `id`, `claim_id`, `member_id`, `member_name`, `plan_name`, `provider_name`, `provider_npi`, `service_date`, `total_charges`, `allowed_amount`, `plan_paid`, `member_responsibility`, `deductible_ytd`, `oop_ytd`, `status`, `line_details`, etc.

---

### GET /api/v1/eob/member/{member_id}

List EOBs for a member.

**Query Parameters:** `limit` (default 20, max 100)

---

## Analytics

### GET /api/v1/analytics/dashboard

Executive dashboard with claim and financial metrics.

**Query Parameters:** `date_from`, `date_to` (YYYY-MM-DD, default: last 30 days)

**Response Fields:** `total_claims`, `approved`, `denied`, `pending`, `total_charged`, `total_allowed`, `total_paid`, `savings_rate`, `mlr`, `avg_fraud_score`, `pmpm`, `claims_by_status`, `claims_by_type`

---

### GET /api/v1/analytics/kpis

Operational KPIs.

**Query Parameters:** `date_from`, `date_to`

**Response Fields:** `first_pass_rate`, `avg_turnaround_hours`, `pend_rate`, `denial_rate`, `appeal_rate`, `overturn_rate`, `clean_claim_rate`, `avg_adjuster_handle_time`

---

### GET /api/v1/analytics/financial

Financial summary.

**Query Parameters:** `date_from`, `date_to`

**Response Fields:** `total_charged`, `total_allowed`, `total_paid`, `network_discount`, `member_deductibles`, `member_copays`, `plan_savings_pct`, `top_cost_categories`

---

### GET /api/v1/analytics/trends

Claims trend data by period.

**Query Parameters:** `period` (daily|weekly|monthly), `months_back` (default 12, max 60)

**Response Fields:** `period`, `months_back`, `data` (array of period, count, amount, metric_value)

---

### GET /api/v1/analytics/denials

Denial analysis with provider and plan context.

**Response Fields:** `data` (reason, count, percentage, avg_amount, top_providers, top_plans)

---

### GET /api/v1/analytics/providers/leaderboard

Provider leaderboard by claims and paid amount.

**Query Parameters:** `limit` (default 20, max 100)

---

### GET /api/v1/analytics/plans/comparison

Plan comparison by claims and cost.

---

### GET /api/v1/analytics/utilization

Utilization by service category.

---

## Prior Authorization

### POST /api/v1/authorizations/

Create a prior authorization request.

**Request Body:**

```json
{
  "member_id": "string",
  "provider_npi": "string",
  "primary_icd10": "string",
  "requested_cpt_codes": "string | array",
  "requested_service_category": "string",
  "service_start_date": "YYYY-MM-DD",
  "service_end_date": "YYYY-MM-DD",
  "requested_units": 1,
  "requested_visits": 1,
  "secondary_icd10": "string | null",
  "requesting_provider_npi": "string | null",
  "clinical_summary": "string | null",
  "urgency": "standard",
  "place_of_service": "11"
}
```

**Response Fields:** `id`, `member_id`, `provider_npi`, `status`, `requested_cpt_codes`, `requested_service_category`

---

### GET /api/v1/authorizations/{auth_id}

Get authorization details.

**Response Fields:** Full authorization record including approved_units, approved_visits, expiration_date, decision_date

---

### POST /api/v1/authorizations/{auth_id}/approve

Approve a pending authorization.

**Request Body:** `{ "approved_units": null, "approved_visits": null, "notes": null }`

---

### POST /api/v1/authorizations/{auth_id}/deny

Deny a pending authorization.

**Request Body:** `{ "reason": "string" }`

---

### GET /api/v1/authorizations/member/{member_id}

List authorizations for a member.

**Response Fields:** `member_id`, `count`, `authorizations` (array)

---

### GET /api/v1/authorizations/{auth_id}/validate

Check if authorization is valid for use.

**Response Fields:** `id`, `valid`, `status`, `is_expired`, `remaining_units`, `remaining_visits`, `message`

---

## Appeals

### POST /api/v1/appeals/

File an appeal for a denied claim.

**Request Body:**

```json
{
  "claim_id": "string",
  "filed_by": "member",
  "appeal_reason": "string",
  "is_expedited": false,
  "filed_by_name": "",
  "contact_phone": "string | null",
  "contact_email": "string | null",
  "supporting_documentation": "string | null",
  "clinical_rationale": "string | null",
  "additional_icd10_codes": "string | null"
}
```

**Response Fields:** `id`, `claim_id`, `member_id`, `status`, `appeal_type`, `sla_deadline`

---

### GET /api/v1/appeals/stats

Appeal statistics.

**Response Fields:** `total_appeals`, `open`, `resolved`, `overturn_rate`, `avg_turnaround_days`, `overdue_count`, `by_denial_reason`

---

### GET /api/v1/appeals/{appeal_id}

Get appeal details.

**Response Fields:** Full appeal record including original_denial_reason, appeal_reason, resolution, overturned_amount

---

### POST /api/v1/appeals/{appeal_id}/resolve

Resolve an appeal.

**Request Body:** `{ "resolution": "upheld|overturned|partial", "notes": null, "overturned_amount": 0.0 }`

---

### POST /api/v1/appeals/{appeal_id}/escalate

Escalate appeal to next level.

---

### GET /api/v1/appeals/claim/{claim_id}

List appeals for a claim.

**Response Fields:** `claim_id`, `count`, `appeals` (array)

---

## Admin

### GET /api/v1/admin/queue/stats

Queue statistics.

**Response Fields:** `total_items`, `queued`, `assigned`, `in_progress`, `completed`, `overdue`, `avg_wait_minutes`, `avg_handle_minutes`, `items_by_type`, `items_by_priority`

---

### GET /api/v1/admin/queue/items

List queue items.

**Query Parameters:** `status`, `user_id`, `limit` (default 50, max 200), `offset`

**Response Fields:** `count`, `items` (id, claim_id, queue_type, status, assigned_to, priority, sla_deadline, is_overdue)

---

### POST /api/v1/admin/queue/{item_id}/assign

Assign a queue item to a user.

**Request Body:** `{ "user_id": "string" }`

---

### POST /api/v1/admin/queue/{item_id}/complete

Complete a queue item.

**Request Body:** `{ "resolution": "string", "notes": "string | null" }`

---

### POST /api/v1/admin/queue/{item_id}/escalate

Escalate a queue item.

**Request Body:** `{ "reason": "string" }`

---

### POST /api/v1/admin/queue/rebalance

Rebalance queues by redistributing items.

**Response Fields:** `rebalanced_count`, `message`

---

### GET /api/v1/admin/audit

Query audit logs.

**Query Parameters:** `date_from`, `date_to`, `actor_id`, `event_type`, `resource_type`, `limit` (default 1000, max 5000)

**Response Fields:** `count`, `logs` (id, timestamp, event_type, actor_id, action, resource_type, resource_id, description)

---

### GET /api/v1/admin/audit/phi/{member_id}

PHI access report for a member.

**Query Parameters:** `date_from`, `date_to`

**Response Fields:** `member_id`, `access_count`, `unique_actors`, `accesses` (array)

---

## Search

### GET /api/v1/search/

Global search across claims, members, providers.

**Query Parameters:**
- `query` (required, min 1 char)
- `entity_types` (optional, comma-separated: claim, member, provider)
- `limit` (default 20, max 100)

**Response Fields:** `query`, `total_results`, `results` (entity_type, entity_id, display_name, match_field, score, preview)

---

### GET /api/v1/search/claims

Search claims only.

**Query Parameters:** `query`, `limit`

---

### GET /api/v1/search/members

Search members only.

**Query Parameters:** `query`, `limit`

---

### GET /api/v1/search/providers

Search providers only.

**Query Parameters:** `query`, `limit`

---

## System

### GET /

Root endpoint with API overview.

**Response Fields:** `name`, `version`, `docs`, `endpoints`

---

### GET /health

Health check.

**Response Fields:** `status`, `version`

---

# Full cURL Examples

## Example 1: Submit and Adjudicate a Claim

**Request:**

```bash
curl -X POST "http://localhost:8000/api/v1/claims/" \
  -H "Content-Type: application/json" \
  -d '{
    "member_id": "MEM001",
    "provider_npi": "1234567890",
    "claim_type": "professional",
    "service_date": "2025-02-15",
    "place_of_service": "11",
    "primary_icd10": "J06.9",
    "secondary_icd10": null,
    "tertiary_icd10": null,
    "prior_auth_number": null,
    "referral_number": null,
    "lines": [
      {
        "cpt_code": "99213",
        "modifier": null,
        "quantity": 1,
        "charge_amount": 185.00,
        "icd10_pointer": "1",
        "place_of_service": "11",
        "rendering_provider_npi": null
      }
    ]
  }'
```

**Sample Response (201 Created):**

```json
{
  "claim_id": "CLM-A1B2C3D4E5F6",
  "status": "approved",
  "action": "pay",
  "total_charges": 185.00,
  "allowed_amount": 92.50,
  "plan_paid": 74.00,
  "member_responsibility": 18.50,
  "copay": 25.0,
  "coinsurance": 0.0,
  "deductible_applied": 0.0,
  "fraud_score": 0.1234,
  "fraud_flags": [],
  "denial_reason": null,
  "eob_id": "EOB-xyz123",
  "processing_notes": [
    "Processing claim CLM-A1B2C3D4E5F6",
    "Eligibility verified",
    "Network status: in_network",
    "All 5 business rules passed",
    "NCCI edits: all clear",
    "Prior authorization validated: AUTH-001",
    "Fraud score: 0.1234 (below threshold)",
    "Claim approved",
    "EOB generated: EOB-xyz123"
  ]
}
```

---

## Example 2: Create a Prior Authorization

**Request:**

```bash
curl -X POST "http://localhost:8000/api/v1/authorizations/" \
  -H "Content-Type: application/json" \
  -d '{
    "member_id": "MEM002",
    "provider_npi": "9876543210",
    "primary_icd10": "M17.11",
    "requested_cpt_codes": "27447",
    "requested_service_category": "surgery",
    "service_start_date": "2025-03-01",
    "service_end_date": "2025-03-15",
    "requested_units": 1,
    "requested_visits": 1,
    "urgency": "standard",
    "clinical_summary": "Unilateral osteoarthritis, total knee replacement recommended"
  }'
```

**Sample Response (201 Created):**

```json
{
  "id": "AUTH-7f3a2b1c",
  "member_id": "MEM002",
  "provider_npi": "9876543210",
  "status": "pending",
  "requested_cpt_codes": "27447",
  "requested_service_category": "surgery"
}
```

---

## Example 3: File an Appeal for a Denied Claim

**Request:**

```bash
curl -X POST "http://localhost:8000/api/v1/appeals/" \
  -H "Content-Type: application/json" \
  -d '{
    "claim_id": "CLM-DENIED001",
    "filed_by": "provider",
    "appeal_reason": "Prior authorization was obtained but not attached to claim at submission. Auth number: AUTH-xyz789. Clinical documentation supports medical necessity.",
    "is_expedited": false,
    "filed_by_name": "Dr. Jane Smith",
    "contact_phone": "555-123-4567",
    "contact_email": "jane.smith@clinic.com",
    "clinical_rationale": "Patient has documented bilateral knee osteoarthritis with failed conservative treatment. TKR meets plan medical policy criteria.",
    "additional_icd10_codes": "M17.12"
  }'
```

**Sample Response (201 Created):**

```json
{
  "id": "APL-abc123def",
  "claim_id": "CLM-DENIED001",
  "member_id": "MEM002",
  "status": "open",
  "appeal_type": "standard",
  "sla_deadline": "2025-03-30 23:59:59"
}
```
