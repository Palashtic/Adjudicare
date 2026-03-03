# Adjudicare — Database Schema Documentation

Comprehensive documentation of the Adjudicare claims adjudication engine database schema: 15 tables, 327 columns, relationships, constraints, and service mappings.

---

## 1. Entity-Relationship Diagram (ASCII)

```
                                    ┌─────────────┐
                                    │    plans    │
                                    └──────┬──────┘
                                           │ 1
                                           │
                              ┌────────────┴────────────┐
                              │ *                       │
                    ┌─────────┴─────────┐     ┌─────────┴─────────┐
                    │     members       │     │ member_accumulators│
                    └─────────┬─────────┘     └──────────────────┘
                              │ *                       *
                              │ 1                       │ 1
         ┌────────────────────┼────────────────────┬────┴────────────────────────────────────┐
         │                    │                    │                                         │
         │ *                  │ *                  │ *                                       │ *
┌────────┴────────┐  ┌────────┴────────┐  ┌───────┴───────┐  ┌──────────────────┐  ┌─────────┴─────────┐
│     claims      │  │ prior_auths     │  │   referrals   │  │    appeals       │  │    grievances     │
└────────┬────────┘  └─────────────────┘  └──────────────┘  └────────┬─────────┘  └───────────────────┘
         │ 1                                                         │ *
         │ *                                                         │ 1
         │                                                           │
    ┌────┴────┐                                              ┌───────┴───────┐
    │ 1       │ 1                                            │    claims     │
    │         │                                              └───────────────┘
┌───┴───┐ ┌──┴──────────────┐
│claim_ │ │explanation_of_   │         ┌─────────────┐
│lines  │ │benefits          │         │  providers  │◄───────────────────────────────┐
└───────┘ └──────────────────┘         └──────┬──────┘                                │
                                             │ 1                                      │
                                             │ *                                      │
                                    ┌────────┴────────┐                               │
                                    │     claims      │───────────────────────────────┘
                                    └────────┬────────┘
                                             │
                                    ┌────────┴────────┐
                                    │   work_queue    │         ┌─────────────┐
                                    └────────┬────────┘         │    users    │
                                             │                  └──────┬──────┘
                                             │ assigned_to             │
                                             └─────────────────────────┘

┌──────────────────┐    ┌────────────────────┐
│   audit_logs      │    │ config_change_logs   │
│ (no FKs, append) │    │ (no FKs, append)     │
└──────────────────┘    └────────────────────┘
```

---

## 2. Summary Table — All 15 Tables

| # | Table | Columns | Purpose |
|---|-------|---------|---------|
| 1 | `claims` | 31 | Core claim records (header-level) |
| 2 | `claim_lines` | 15 | Line-level service details per claim |
| 3 | `members` | 21 | Insured individuals (enrollees) |
| 4 | `member_accumulators` | 8 | Deductible, OOP max, visit count tracking |
| 5 | `plans` | 27 | Insurance plan definitions |
| 6 | `providers` | 25 | Healthcare provider directory |
| 7 | `explanation_of_benefits` | 27 | EOB documents linked to claims |
| 8 | `prior_authorizations` | 33 | Prior auth requests and decisions |
| 9 | `referrals` | 13 | HMO referral tracking |
| 10 | `appeals` | 31 | Denial appeals with levels |
| 11 | `grievances` | 16 | Non-claim grievances |
| 12 | `audit_logs` | 19 | HIPAA audit trail |
| 13 | `config_change_logs` | 14 | Configuration change history |
| 14 | `users` | 26 | System users with RBAC |
| 15 | `work_queue` | 21 | Pend queue with SLA tracking |
| **Total** | | **327** | |

---

## 3. Foreign Key Relationships

| Child Table | Child Column | Parent Table | Parent Column |
|-------------|--------------|--------------|---------------|
| `claims` | `member_id` | `members` | `id` |
| `claims` | `provider_npi` | `providers` | `npi` |
| `claims` | `eob_id` | `explanation_of_benefits` | `id` |
| `claim_lines` | `claim_id` | `claims` | `id` |
| `members` | `plan_id` | `plans` | `id` |
| `members` | `pcp_provider_id` | `providers` | `npi` |
| `member_accumulators` | `member_id` | `members` | `id` |
| `prior_authorizations` | `member_id` | `members` | `id` |
| `prior_authorizations` | `provider_npi` | `providers` | `npi` |
| `referrals` | `member_id` | `members` | `id` |
| `appeals` | `claim_id` | `claims` | `id` |
| `appeals` | `member_id` | `members` | `id` |
| `grievances` | `member_id` | `members` | `id` |
| `work_queue` | `assigned_to` | `users` | `id` (logical, no FK constraint) |

*Note: `explanation_of_benefits.claim_id` is a unique reference to `claims.id` (1:1). `work_queue.claim_id` references `claims.id` logically but may not have an explicit FK. `grievances.related_claim_id` and `related_provider_npi` are logical references.*

---

## 4. Table Documentation

### 4.1 `claims` — Core Claim Records

**Purpose:** Stores header-level claim data for professional, institutional, pharmacy, dental, and vision claims. Central entity for adjudication workflow.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | Claim identifier |
| `member_id` | VARCHAR(20) | NOT NULL | **FK** → members.id | Insured member |
| `provider_npi` | VARCHAR(10) | NOT NULL | **FK** → providers.npi | Billing provider |
| `claim_type` | VARCHAR(20) | NOT NULL | | professional, institutional, pharmacy, dental, vision |
| `status` | VARCHAR(30) | NOT NULL | | submitted, validated, eligible, approved, denied, pending_review |
| `service_date` | DATE | NOT NULL | | Date of service |
| `submission_date` | DATE | NOT NULL | | Date claim was submitted |
| `adjudication_date` | DATE | NULL | | Date claim was adjudicated |
| `place_of_service` | VARCHAR(5) | NOT NULL | | Place of service code (e.g., 11=office) |
| `primary_icd10` | VARCHAR(10) | NOT NULL | | Primary diagnosis code |
| `secondary_icd10` | VARCHAR(10) | NULL | | Secondary diagnosis |
| `tertiary_icd10` | VARCHAR(10) | NULL | | Tertiary diagnosis |
| `total_charge_amount` | FLOAT | NOT NULL | | Total billed amount |
| `allowed_amount` | FLOAT | NOT NULL | | Plan-allowed amount |
| `paid_amount` | FLOAT | NOT NULL | | Amount paid by plan |
| `member_responsibility` | FLOAT | NOT NULL | | Member’s share |
| `copay_amount` | FLOAT | NOT NULL | | Copay portion |
| `coinsurance_amount` | FLOAT | NOT NULL | | Coinsurance portion |
| `deductible_amount` | FLOAT | NOT NULL | | Applied to deductible |
| `network_status` | VARCHAR(20) | NOT NULL | | in_network, out_of_network |
| `is_preventive` | BOOLEAN | NOT NULL | | Preventive service flag |
| `prior_auth_number` | VARCHAR(30) | NULL | | Prior authorization reference |
| `referral_number` | VARCHAR(30) | NULL | | Referral reference |
| `fraud_score` | FLOAT | NOT NULL | | Fraud risk score (0–1) |
| `fraud_flags` | TEXT | NULL | | Comma-separated fraud flags |
| `denial_reason` | VARCHAR(100) | NULL | | Denial reason text |
| `denial_code` | VARCHAR(10) | NULL | | Denial code |
| `eob_id` | VARCHAR(30) | NULL | **FK** → explanation_of_benefits.id | Linked EOB document |
| `notes` | TEXT | NULL | | Internal notes |
| `created_at` | DATETIME | NOT NULL | | Record creation |
| `updated_at` | DATETIME | NOT NULL | | Last update |

**Used by:** ClaimsProcessor, EligibilityService, FraudDetector, Pricer, BenefitCalculator, EOBGenerator, COBEngine, NCCIEditor, QueueManager, AppealService, AnalyticsService, SearchService

---

### 4.2 `claim_lines` — Line-Level Service Details

**Purpose:** Line-level CPT codes, charges, and adjudication results per claim.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | INTEGER | NOT NULL | **PK** AUTO | Surrogate key |
| `claim_id` | VARCHAR(30) | NOT NULL | **FK** → claims.id | Parent claim |
| `line_number` | INTEGER | NOT NULL | | Line sequence |
| `cpt_code` | VARCHAR(10) | NOT NULL | | Procedure code |
| `modifier` | VARCHAR(10) | NULL | | CPT modifier(s) |
| `quantity` | INTEGER | NOT NULL | | Quantity of service |
| `units` | VARCHAR(10) | NOT NULL | | Unit type (e.g., UN, SV) |
| `charge_amount` | FLOAT | NOT NULL | | Billed amount |
| `allowed_amount` | FLOAT | NOT NULL | | Allowed amount |
| `paid_amount` | FLOAT | NOT NULL | | Paid amount |
| `icd10_pointer` | VARCHAR(10) | NOT NULL | | Points to diagnosis (1, 2, 3) |
| `place_of_service` | VARCHAR(5) | NOT NULL | | Place of service code |
| `rendering_provider_npi` | VARCHAR(10) | NULL | | Rendering provider NPI |
| `adjudication_status` | VARCHAR(30) | NOT NULL | | Line-level status |
| `denial_reason` | VARCHAR(100) | NULL | | Line denial reason |

**Used by:** ClaimsProcessor, NCCIEditor, Pricer, EOBGenerator

---

### 4.3 `members` — Insured Individuals

**Purpose:** Enrollee demographics, coverage, PCP assignment, and effective dates.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(20) | NOT NULL | **PK** | Member identifier |
| `first_name` | VARCHAR(100) | NOT NULL | | First name |
| `last_name` | VARCHAR(100) | NOT NULL | | Last name |
| `date_of_birth` | DATE | NOT NULL | | Date of birth |
| `gender` | VARCHAR(1) | NOT NULL | | M, F, O |
| `ssn_last_four` | VARCHAR(4) | NULL | | Last 4 of SSN |
| `address_line1` | VARCHAR(200) | NULL | | Street address |
| `address_line2` | VARCHAR(200) | NULL | | Apt, suite, etc. |
| `city` | VARCHAR(100) | NULL | | City |
| `state` | VARCHAR(2) | NULL | | State code |
| `zip_code` | VARCHAR(10) | NULL | | ZIP |
| `plan_id` | VARCHAR(20) | NOT NULL | **FK** → plans.id | Enrolled plan |
| `group_number` | VARCHAR(20) | NULL | | Employer/group number |
| `subscriber_id` | VARCHAR(20) | NULL | | Subscriber ID |
| `relationship_to_subscriber` | VARCHAR(20) | NOT NULL | | self, spouse, child, other |
| `effective_date` | DATE | NOT NULL | | Coverage start |
| `termination_date` | DATE | NULL | | Coverage end |
| `is_active` | BOOLEAN | NOT NULL | | Active status |
| `pcp_provider_id` | VARCHAR(20) | NULL | **FK** → providers.npi | PCP assignment |
| `created_at` | DATETIME | NOT NULL | | Record creation |
| `updated_at` | DATETIME | NOT NULL | | Last update |

**Used by:** EligibilityService, BenefitCalculator, AuthorizationService, ClaimsProcessor, COBEngine, FraudDetector, AppealService, SearchService

---

### 4.4 `member_accumulators` — Deductible/OOP Tracking

**Purpose:** Year-to-date spend toward deductible, OOP maximum, and visit counts by plan year.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | INTEGER | NOT NULL | **PK** AUTO | Surrogate key |
| `member_id` | VARCHAR(20) | NOT NULL | **FK** → members.id | Member |
| `plan_year` | INTEGER | NOT NULL | | Plan year |
| `accumulator_type` | VARCHAR(30) | NOT NULL | | deductible, oop_max, visit_count |
| `network_tier` | VARCHAR(20) | NOT NULL | | in_network, out_of_network |
| `accumulated_amount` | FLOAT | NOT NULL | | YTD amount used |
| `limit_amount` | FLOAT | NOT NULL | | Deductible/OOP max limit |
| `last_updated` | DATETIME | NOT NULL | | Last update |

**Used by:** BenefitCalculator, ClaimsProcessor

---

### 4.5 `plans` — Insurance Plan Definitions

**Purpose:** Plan cost-sharing (deductibles, copays, coinsurance, OOP max) and plan metadata.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(20) | NOT NULL | **PK** | Plan identifier |
| `name` | VARCHAR(200) | NOT NULL | | Plan name |
| `plan_type` | VARCHAR(10) | NOT NULL | | HMO, PPO, HDHP, EPO, POS |
| `metal_tier` | VARCHAR(20) | NULL | | Bronze, Silver, Gold, Platinum |
| `plan_year` | INTEGER | NOT NULL | | Plan year |
| `in_network_deductible_individual` | FLOAT | NOT NULL | | Individual deductible |
| `in_network_deductible_family` | FLOAT | NOT NULL | | Family deductible |
| `in_network_oop_max_individual` | FLOAT | NOT NULL | | Individual OOP max |
| `in_network_oop_max_family` | FLOAT | NOT NULL | | Family OOP max |
| `in_network_coinsurance` | FLOAT | NOT NULL | | Member coinsurance % |
| `in_network_copay_pcp` | FLOAT | NOT NULL | | PCP copay |
| `in_network_copay_specialist` | FLOAT | NOT NULL | | Specialist copay |
| `in_network_copay_er` | FLOAT | NOT NULL | | ER copay |
| `in_network_copay_urgent_care` | FLOAT | NOT NULL | | Urgent care copay |
| `oon_deductible_individual` | FLOAT | NOT NULL | | OON individual deductible |
| `oon_deductible_family` | FLOAT | NOT NULL | | OON family deductible |
| `oon_oop_max_individual` | FLOAT | NOT NULL | | OON individual OOP max |
| `oon_oop_max_family` | FLOAT | NOT NULL | | OON family OOP max |
| `oon_coinsurance` | FLOAT | NOT NULL | | OON coinsurance % |
| `annual_benefit_maximum` | FLOAT | NULL | | Annual max benefit |
| `lifetime_maximum` | FLOAT | NULL | | Lifetime max |
| `preventive_covered_100` | BOOLEAN | NOT NULL | | Preventive at no cost share |
| `effective_date` | DATE | NOT NULL | | Plan effective date |
| `termination_date` | DATE | NULL | | Plan termination date |
| `is_active` | BOOLEAN | NOT NULL | | Active status |
| `description` | TEXT | NULL | | Plan description |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** EligibilityService, BenefitCalculator, Pricer, AuthorizationService, EOBGenerator

---

### 4.6 `providers` — Healthcare Provider Directory

**Purpose:** Provider demographics, network status, specialty, and contract information.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `npi` | VARCHAR(10) | NOT NULL | **PK** | National Provider Identifier |
| `first_name` | VARCHAR(100) | NULL | | First name (individual) |
| `last_name` | VARCHAR(100) | NULL | | Last name (individual) |
| `organization_name` | VARCHAR(200) | NULL | | Organization name |
| `provider_type` | VARCHAR(50) | NOT NULL | | physician, facility, lab, pharmacy |
| `specialty` | VARCHAR(100) | NULL | | Specialty |
| `taxonomy_code` | VARCHAR(20) | NULL | | Taxonomy code |
| `address_line1` | VARCHAR(200) | NULL | | Street address |
| `city` | VARCHAR(100) | NULL | | City |
| `state` | VARCHAR(2) | NULL | | State code |
| `zip_code` | VARCHAR(10) | NULL | | ZIP |
| `phone` | VARCHAR(15) | NULL | | Phone |
| `network_status` | VARCHAR(20) | NOT NULL | | in_network, out_of_network |
| `network_tier` | VARCHAR(20) | NOT NULL | | tier1, tier2 |
| `contracted_rate_modifier` | FLOAT | NOT NULL | | Rate modifier (e.g., 1.0) |
| `accepting_new_patients` | BOOLEAN | NOT NULL | | Accepting new patients |
| `is_active` | BOOLEAN | NOT NULL | | Active status |
| `credentialing_date` | DATE | NULL | | Credentialing date |
| `contract_effective_date` | DATE | NULL | | Contract start |
| `contract_termination_date` | DATE | NULL | | Contract end |
| `average_claim_amount` | FLOAT | NOT NULL | | Avg claim amount |
| `total_claims_count` | INTEGER | NOT NULL | | Total claims processed |
| `fraud_score` | FLOAT | NOT NULL | | Provider fraud risk |
| `notes` | TEXT | NULL | | Internal notes |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** ClaimsProcessor, Pricer, AuthorizationService, FraudDetector, EOBGenerator, SearchService, ProviderProfiler

---

### 4.7 `explanation_of_benefits` — EOB Documents

**Purpose:** Generated EOB documents with cost breakdown, YTD totals, and line details.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | EOB identifier |
| `claim_id` | VARCHAR(30) | NOT NULL | UNIQUE → claims.id | Associated claim (1:1) |
| `member_id` | VARCHAR(20) | NOT NULL | | Member ID |
| `member_name` | VARCHAR(200) | NOT NULL | | Member name |
| `plan_name` | VARCHAR(200) | NOT NULL | | Plan name |
| `plan_id` | VARCHAR(20) | NOT NULL | | Plan ID |
| `provider_name` | VARCHAR(200) | NOT NULL | | Provider name |
| `provider_npi` | VARCHAR(10) | NOT NULL | | Provider NPI |
| `service_date` | DATE | NOT NULL | | Service date |
| `total_charges` | FLOAT | NOT NULL | | Total charges |
| `plan_discount` | FLOAT | NOT NULL | | Plan discount |
| `allowed_amount` | FLOAT | NOT NULL | | Allowed amount |
| `applied_to_deductible` | FLOAT | NOT NULL | | Applied to deductible |
| `copay` | FLOAT | NOT NULL | | Copay amount |
| `coinsurance` | FLOAT | NOT NULL | | Coinsurance amount |
| `member_responsibility` | FLOAT | NOT NULL | | Member responsibility |
| `plan_paid` | FLOAT | NOT NULL | | Plan paid amount |
| `deductible_ytd` | FLOAT | NOT NULL | | Deductible YTD |
| `deductible_remaining` | FLOAT | NOT NULL | | Deductible remaining |
| `oop_ytd` | FLOAT | NOT NULL | | OOP YTD |
| `oop_remaining` | FLOAT | NOT NULL | | OOP remaining |
| `status` | VARCHAR(30) | NOT NULL | | EOB status |
| `denial_reason` | TEXT | NULL | | Denial reason |
| `message` | TEXT | NULL | | Message to member |
| `line_details` | TEXT | NULL | | Line-level details (JSON/text) |
| `generated_date` | DATE | NOT NULL | | Generation date |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** EOBGenerator, ClaimsProcessor

---

### 4.8 `prior_authorizations` — Prior Auth Requests/Decisions

**Purpose:** Prior authorization requests, approvals, denials, units/visits, and validity windows.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | Auth identifier |
| `member_id` | VARCHAR(20) | NOT NULL | **FK** → members.id | Member |
| `provider_npi` | VARCHAR(10) | NOT NULL | **FK** → providers.npi | Rendering provider |
| `requesting_provider_npi` | VARCHAR(10) | NULL | | Requesting provider |
| `status` | VARCHAR(30) | NOT NULL | | pending, approved, denied |
| `urgency` | VARCHAR(20) | NOT NULL | | standard, urgent, retrospective |
| `auth_type` | VARCHAR(30) | NOT NULL | | prior_auth, concurrent, retrospective |
| `primary_icd10` | VARCHAR(10) | NOT NULL | | Primary diagnosis |
| `secondary_icd10` | VARCHAR(10) | NULL | | Secondary diagnosis |
| `requested_cpt_codes` | TEXT | NOT NULL | | Comma-separated CPT codes |
| `requested_service_category` | VARCHAR(50) | NOT NULL | | Service category |
| `clinical_summary` | TEXT | NULL | | Clinical summary |
| `medical_necessity_notes` | TEXT | NULL | | Medical necessity notes |
| `requested_units` | INTEGER | NOT NULL | | Requested units |
| `approved_units` | INTEGER | NULL | | Approved units |
| `requested_visits` | INTEGER | NOT NULL | | Requested visits |
| `approved_visits` | INTEGER | NULL | | Approved visits |
| `estimated_cost` | FLOAT | NOT NULL | | Estimated cost |
| `approved_amount` | FLOAT | NULL | | Approved amount |
| `service_start_date` | DATE | NOT NULL | | Service start date |
| `service_end_date` | DATE | NOT NULL | | Service end date |
| `decision_date` | DATE | NULL | | Decision date |
| `expiration_date` | DATE | NULL | | Auth expiration |
| `decision_reason` | TEXT | NULL | | Decision reason |
| `denial_reason_code` | VARCHAR(20) | NULL | | Denial code |
| `reviewer_id` | VARCHAR(20) | NULL | | Reviewer user ID |
| `review_type` | VARCHAR(20) | NOT NULL | | auto, clinical, peer, iro |
| `place_of_service` | VARCHAR(5) | NOT NULL | | Place of service |
| `facility_npi` | VARCHAR(10) | NULL | | Facility NPI |
| `used_units` | INTEGER | NOT NULL | | Units used to date |
| `used_visits` | INTEGER | NOT NULL | | Visits used to date |
| `created_at` | DATETIME | NOT NULL | | Record creation |
| `updated_at` | DATETIME | NOT NULL | | Last update |

**Used by:** AuthorizationService, ClaimsProcessor

---

### 4.9 `referrals` — HMO Referral Tracking

**Purpose:** Referrals from PCP to specialists for HMO plans.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | Referral identifier |
| `member_id` | VARCHAR(20) | NOT NULL | **FK** → members.id | Member |
| `referring_provider_npi` | VARCHAR(10) | NOT NULL | | Referring provider NPI |
| `referred_to_provider_npi` | VARCHAR(10) | NULL | | Referred-to provider NPI |
| `referred_to_specialty` | VARCHAR(100) | NOT NULL | | Specialty referred to |
| `primary_icd10` | VARCHAR(10) | NOT NULL | | Primary diagnosis |
| `reason` | TEXT | NULL | | Referral reason |
| `status` | VARCHAR(20) | NOT NULL | | active, expired, used |
| `authorized_visits` | INTEGER | NOT NULL | | Authorized visits |
| `used_visits` | INTEGER | NOT NULL | | Visits used |
| `effective_date` | DATE | NOT NULL | | Effective date |
| `expiration_date` | DATE | NOT NULL | | Expiration date |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** AuthorizationService

---

### 4.10 `appeals` — Denial Appeals with Levels

**Purpose:** Appeals of denied claims, with levels and resolution tracking.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | Appeal identifier |
| `claim_id` | VARCHAR(30) | NOT NULL | **FK** → claims.id | Appealed claim |
| `member_id` | VARCHAR(20) | NOT NULL | **FK** → members.id | Member |
| `appeal_level` | INTEGER | NOT NULL | | 1=first, 2=second, 3=external/IRO |
| `appeal_type` | VARCHAR(30) | NOT NULL | | standard, expedited, external |
| `status` | VARCHAR(30) | NOT NULL | | submitted, under_review, resolved_upheld, resolved_overturned, etc. |
| `filed_by` | VARCHAR(20) | NOT NULL | | member, provider, authorized_representative |
| `filed_by_name` | VARCHAR(200) | NOT NULL | | Filer name |
| `contact_phone` | VARCHAR(15) | NULL | | Contact phone |
| `contact_email` | VARCHAR(200) | NULL | | Contact email |
| `original_denial_reason` | TEXT | NOT NULL | | Original denial reason |
| `original_denial_code` | VARCHAR(20) | NULL | | Original denial code |
| `original_denied_amount` | FLOAT | NOT NULL | | Original denied amount |
| `appeal_reason` | TEXT | NOT NULL | | Appeal reason |
| `supporting_documentation` | TEXT | NULL | | Supporting docs |
| `clinical_rationale` | TEXT | NULL | | Clinical rationale |
| `additional_icd10_codes` | VARCHAR(100) | NULL | | Additional ICD-10 codes |
| `assigned_reviewer_id` | VARCHAR(20) | NULL | | Reviewer user ID |
| `reviewer_specialty` | VARCHAR(100) | NULL | | Reviewer specialty |
| `review_notes` | TEXT | NULL | | Review notes |
| `resolution` | VARCHAR(30) | NULL | | upheld, overturned, partial |
| `resolution_reason` | TEXT | NULL | | Resolution reason |
| `overturned_amount` | FLOAT | NOT NULL | | Amount overturned |
| `sla_deadline` | DATE | NOT NULL | | SLA deadline |
| `filed_date` | DATE | NOT NULL | | Filing date |
| `acknowledged_date` | DATE | NULL | | Acknowledgment date |
| `resolved_date` | DATE | NULL | | Resolution date |
| `priority` | INTEGER | NOT NULL | | 1=highest, 10=lowest |
| `is_expedited` | BOOLEAN | NOT NULL | | Expedited flag |
| `created_at` | DATETIME | NOT NULL | | Record creation |
| `updated_at` | DATETIME | NOT NULL | | Last update |

**Used by:** AppealService, ClaimsProcessor (re-adjudication)

---

### 4.11 `grievances` — Non-Claim Grievances

**Purpose:** Quality-of-care, access, billing, and other non-claim grievances.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | Grievance identifier |
| `member_id` | VARCHAR(20) | NOT NULL | **FK** → members.id | Member |
| `category` | VARCHAR(50) | NOT NULL | | quality_of_care, access, billing, customer_service, network, benefits, other |
| `subcategory` | VARCHAR(50) | NULL | | Subcategory |
| `description` | TEXT | NOT NULL | | Description |
| `desired_resolution` | TEXT | NULL | | Desired resolution |
| `status` | VARCHAR(30) | NOT NULL | | open, in_progress, resolved |
| `priority` | INTEGER | NOT NULL | | Priority (1–10) |
| `assigned_to` | VARCHAR(20) | NULL | | Assigned user ID |
| `resolution` | TEXT | NULL | | Resolution text |
| `filed_date` | DATE | NOT NULL | | Filing date |
| `resolved_date` | DATE | NULL | | Resolution date |
| `sla_deadline` | DATE | NOT NULL | | SLA deadline |
| `related_claim_id` | VARCHAR(30) | NULL | | Related claim (logical) |
| `related_provider_npi` | VARCHAR(10) | NULL | | Related provider |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** AppealService (grievance workflow)

---

### 4.12 `audit_logs` — HIPAA Audit Trail

**Purpose:** Immutable audit trail for PHI access, claim actions, and system events.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | INTEGER | NOT NULL | **PK** AUTO | Surrogate key |
| `timestamp` | DATETIME | NOT NULL | INDEX | Event timestamp |
| `event_type` | VARCHAR(50) | NOT NULL | INDEX | phi_access, claim_action, config_change, login, logout, export, search |
| `actor_id` | VARCHAR(50) | NOT NULL | INDEX | User/system actor |
| `actor_role` | VARCHAR(30) | NOT NULL | | Actor role |
| `actor_ip` | VARCHAR(45) | NULL | | Actor IP |
| `actor_user_agent` | VARCHAR(500) | NULL | | User agent |
| `action` | VARCHAR(50) | NOT NULL | | view, create, update, delete, approve, deny, export |
| `resource_type` | VARCHAR(30) | NOT NULL | INDEX | claim, member, provider, plan, eob, authorization, appeal |
| `resource_id` | VARCHAR(50) | NULL | INDEX | Resource identifier |
| `description` | TEXT | NOT NULL | | Event description |
| `detail` | TEXT | NULL | | JSON of changed fields |
| `phi_accessed` | BOOLEAN | NOT NULL | | PHI accessed flag |
| `break_glass` | BOOLEAN | NOT NULL | | Break-glass access |
| `break_glass_reason` | TEXT | NULL | | Break-glass reason |
| `request_id` | VARCHAR(50) | NULL | | Request correlation ID |
| `session_id` | VARCHAR(100) | NULL | | Session ID |
| `success` | BOOLEAN | NOT NULL | | Success flag |
| `error_message` | TEXT | NULL | | Error message if failed |

**Used by:** AuditService

---

### 4.13 `config_change_logs` — Configuration Change History

**Purpose:** Change history for rules, plans, fee schedules, and other configuration.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | INTEGER | NOT NULL | **PK** AUTO | Surrogate key |
| `timestamp` | DATETIME | NOT NULL | | Change timestamp |
| `config_type` | VARCHAR(30) | NOT NULL | | rule, plan, fee_schedule, benefit, provider_contract, system_setting |
| `config_id` | VARCHAR(50) | NOT NULL | | Config identifier |
| `config_version` | INTEGER | NOT NULL | | Version number |
| `changed_by` | VARCHAR(50) | NOT NULL | | User who changed |
| `change_reason` | TEXT | NULL | | Change reason |
| `change_ticket` | VARCHAR(50) | NULL | | Change ticket reference |
| `before_value` | TEXT | NULL | | JSON before snapshot |
| `after_value` | TEXT | NOT NULL | | JSON after snapshot |
| `diff` | TEXT | NULL | | JSON diff |
| `effective_date` | DATETIME | NULL | | Effective date |
| `approved_by` | VARCHAR(50) | NULL | | Approver |
| `approved_at` | DATETIME | NULL | | Approval timestamp |

**Used by:** AuditService

---

### 4.14 `users` — System Users with RBAC

**Purpose:** System users (adjusters, supervisors, analysts, admins) with roles and permissions.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | VARCHAR(30) | NOT NULL | **PK** | User identifier |
| `username` | VARCHAR(50) | NOT NULL | UNIQUE | Username |
| `email` | VARCHAR(200) | NOT NULL | UNIQUE | Email |
| `first_name` | VARCHAR(100) | NOT NULL | | First name |
| `last_name` | VARCHAR(100) | NOT NULL | | Last name |
| `password_hash` | VARCHAR(200) | NOT NULL | | Password hash |
| `role` | VARCHAR(30) | NOT NULL | | admin, supervisor, adjuster, analyst, auditor, member_services, provider_relations, readonly |
| `department` | VARCHAR(50) | NULL | | Department |
| `supervisor_id` | VARCHAR(30) | NULL | | Supervisor user ID |
| `specialties` | TEXT | NULL | | Comma-separated specialties |
| `max_claim_authority` | FLOAT | NOT NULL | | Max claim approval authority |
| `can_view_phi` | BOOLEAN | NOT NULL | | PHI access |
| `can_approve_appeals` | BOOLEAN | NOT NULL | | Appeal approval |
| `can_modify_rules` | BOOLEAN | NOT NULL | | Rule modification |
| `can_export_data` | BOOLEAN | NOT NULL | | Data export |
| `is_active` | BOOLEAN | NOT NULL | | Active status |
| `is_online` | BOOLEAN | NOT NULL | | Online status |
| `is_available` | BOOLEAN | NOT NULL | | Available for queue |
| `current_queue_depth` | INTEGER | NOT NULL | | Current queue depth |
| `max_queue_depth` | INTEGER | NOT NULL | | Max queue depth |
| `claims_processed_today` | INTEGER | NOT NULL | | Claims processed today |
| `total_claims_processed` | INTEGER | NOT NULL | | Total claims processed |
| `accuracy_rate` | FLOAT | NOT NULL | | Accuracy rate |
| `avg_handle_time_seconds` | FLOAT | NOT NULL | | Avg handle time |
| `last_login` | DATETIME | NULL | | Last login |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** QueueManager, AppealService, AuditService, Admin API

---

### 4.15 `work_queue` — Pend Queue with SLA Tracking

**Purpose:** Items pending human review, assigned to adjusters, with SLA tracking.

| Column | Type | Nullable | Constraints | Description |
|--------|------|----------|-------------|-------------|
| `id` | INTEGER | NOT NULL | **PK** AUTO | Surrogate key |
| `claim_id` | VARCHAR(30) | NOT NULL | INDEX | Claim ID |
| `assigned_to` | VARCHAR(30) | NULL | INDEX | Assigned user ID |
| `queue_type` | VARCHAR(30) | NOT NULL | | pend_review, fraud_review, appeal, auth_review, qa_sample, escalation |
| `pend_reason` | VARCHAR(100) | NOT NULL | | Pend reason |
| `priority` | INTEGER | NOT NULL | INDEX | 1=highest, 10=lowest |
| `complexity_score` | FLOAT | NOT NULL | | Complexity score |
| `claim_amount` | FLOAT | NOT NULL | | Claim amount |
| `member_id` | VARCHAR(20) | NOT NULL | | Member ID |
| `provider_npi` | VARCHAR(10) | NOT NULL | | Provider NPI |
| `sla_deadline` | DATETIME | NOT NULL | INDEX | SLA deadline |
| `sla_hours` | INTEGER | NOT NULL | | SLA hours |
| `status` | VARCHAR(20) | NOT NULL | | queued, assigned, in_progress, completed, escalated |
| `assigned_at` | DATETIME | NULL | | Assignment time |
| `started_at` | DATETIME | NULL | | Start time |
| `completed_at` | DATETIME | NULL | | Completion time |
| `resolution` | VARCHAR(30) | NULL | | Resolution |
| `resolution_notes` | TEXT | NULL | | Resolution notes |
| `escalated_from` | VARCHAR(30) | NULL | | Prior assignee |
| `escalation_reason` | TEXT | NULL | | Escalation reason |
| `created_at` | DATETIME | NOT NULL | | Record creation |

**Used by:** QueueManager

---

## 5. Service-to-Table Mapping

| Service | Primary Tables Used | Description |
|---------|--------------------|-------------|
| **ClaimsProcessor** | claims, claim_lines, members, providers, plans, member_accumulators, explanation_of_benefits | Core adjudication pipeline |
| **EligibilityService** | members, plans | Coverage verification |
| **BenefitCalculator** | members, plans, member_accumulators | Deductible, copay, OOP calculation |
| **Pricer** | claims, claim_lines, providers, plans | RBRVS/DRG/fee schedule pricing |
| **NCCIEditor** | claim_lines | NCCI edit validation |
| **AuthorizationService** | members, providers, prior_authorizations, referrals | Prior auth and referral checks |
| **FraudDetector** | claims, members, providers | Fraud scoring |
| **EOBGenerator** | claims, explanation_of_benefits, members, plans, providers | EOB document generation |
| **AppealService** | appeals, claims, grievances | Appeals and grievance workflow |
| **QueueManager** | work_queue, claims, users | Pend queue management |
| **AuditService** | audit_logs, config_change_logs | Audit trail |
| **AnalyticsService** | claims, claim_lines, members, providers, plans | Analytics and reporting |
| **SearchService** | claims, members, providers | Full-text/fuzzy search |
| **COBEngine** | members, claims | Coordination of benefits |
| **ProviderProfiler** | claims, providers | Provider analytics |
| **RiskStratifier** | claims | Risk stratification |

---

## 6. Indexes (from Models)

| Table | Indexed Columns |
|-------|-----------------|
| `audit_logs` | timestamp, event_type, actor_id, resource_type, resource_id |
| `work_queue` | claim_id, assigned_to, priority, sla_deadline |
| `claims` | (via FKs: member_id, provider_npi, eob_id) |
| `claim_lines` | claim_id (FK) |
| `appeals` | claim_id, member_id (FKs) |

---

*Last updated: Based on SQLAlchemy models in `src/models/`.*
