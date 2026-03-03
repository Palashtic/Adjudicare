# Adjudicare — Architecture Documentation

## System Overview

**Adjudicare** is an enterprise-grade, Python-based platform designed to replace legacy mainframe systems (Facets, QNXT, AMISYS) with a real-time, AI-native, cloud-first claims processing solution. It provides a full end-to-end pipeline: EDI ingestion, eligibility verification, NCCI edits, RBRVS/DRG pricing, benefit calculation, ML fraud detection, COB processing, prior authorization, appeals workflow, EOB/835 remittance generation, and real-time analytics.

---

## Architecture Diagram — 10-Step Processing Pipeline

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                         CLAIMS ADJUDICATION PIPELINE                                          │
└─────────────────────────────────────────────────────────────────────────────────────────────┘

  EDI 837 / FHIR / REST
           │
           ▼
  ┌────────────────┐
  │   INGESTION    │  Parse and normalize claim data from multiple formats
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │  VALIDATION    │  Schema validation, data quality checks, duplicate detection
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │  ELIGIBILITY   │  Member coverage verification, effective/termination dates, plan lookup
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │  NCCI EDITS    │  National Correct Coding Initiative, PTP edits, MUE validation
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │ AUTHORIZATION  │  Prior auth check, referral validation, service category rules
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │    PRICING     │  RBRVS / DRG / Fee Schedule / % of Medicare / UCR
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │ BENEFIT CALC   │  Deductible, copay, coinsurance, OOP max, preventive logic
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │ FRAUD DETECT   │  Heuristic rules + Isolation Forest ML anomaly scoring
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │  ADJUDICATION  │  Approve / Deny / Pend decision, apply amounts, update accumulators
  └───────┬────────┘
          │
          ▼
  ┌────────────────┐
  │ EOB/835 GEN    │  Explanation of Benefits, remittance advice, member/provider notices
  └────────────────┘
```

---

## Component Architecture — Layered Architecture

```
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                    PRESENTATION LAYER (React 18 + Vite + Tailwind CSS v4)                     │
│  Dashboard │ Claims │ Members │ Providers │ Analytics │ Search │ Admin                        │
│  KPI Cards │ Recharts (Pie, Bar, Line, Dual-Axis) │ DataTables │ Status Badges               │
│  API Client (fetch + Vite proxy) ──→ FastAPI                                                  │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                              API LAYER (FastAPI REST)                                         │
│  /claims  /members  /plans  /providers  /eob  /analytics  /authorizations  /appeals  /admin  │
│  /search  /health                                                                             │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                           SERVICE LAYER (21 Services)                                         │
│  ClaimsProcessor  EligibilityService  RulesEngine  NCCIEditor  AuthorizationService         │
│  Pricer  BenefitCalculator  FraudDetector  ExplainableAdjudicator  EOBGenerator              │
│  QueueManager  AuditService  AnalyticsService  AppealService  SearchService                  │
│  ProviderProfiler  RiskStratifier  COBEngine  RemittanceGenerator  ClaimForecaster           │
│  KafkaProducer  KafkaConsumer                                                                │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                      DATA ACCESS LAYER (SQLAlchemy ORM)                                        │
│  Repository pattern, session management, transactional boundaries, query builders            │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
                                          │
                                          ▼
┌─────────────────────────────────────────────────────────────────────────────────────────────┐
│                        DATABASE LAYER (SQLite / PostgreSQL)                                   │
│  Relational schema, indexes, constraints, migrations                                          │
└─────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## Service Dependency Map

| Service | Depends On |
|---------|------------|
| **ClaimsProcessor** | EligibilityService, RulesEngine, NCCIEditor, AuthorizationService, Pricer, BenefitCalculator, FraudDetector, EOBGenerator, QueueManager, AuditService |
| **BenefitCalculator** | EligibilityService (for accumulators) |
| **FraudDetector** | Provider, Member, historical Claims |
| **ProviderProfiler** | Claims aggregation, KMeans clustering |
| **RiskStratifier** | HCC mapping, Claims history |
| **AnalyticsService** | All claim, member, provider data |
| **AppealService** | ClaimsProcessor (for re-adjudication) |
| **AuthorizationService** | Member, Provider, Plan, PlanBenefit |
| **EOBGenerator** | Claim, Member, Plan, Provider, RemittanceGenerator |
| **NCCIEditor** | Claim lines, CPT/ICD reference data |
| **Pricer** | Claim, Provider, Plan, RBRVS/DRG reference tables |
| **QueueManager** | WorkQueueItem, Claim |
| **AuditService** | AuditLog, ConfigChangeLog |
| **SearchService** | Claims, Members, Providers (full-text / fuzzy search) |
| **COBEngine** | Member, Claims (primary/secondary payer logic) |
| **KafkaProducer** | Settings (optional, no-op when disabled) |
| **KafkaConsumer** | ClaimsProcessor (feeds ingested claims into pipeline) |

---

## Data Model — 16 Database Tables

| Table | Key Relationships | Description |
|-------|-------------------|-------------|
| **Members** | → Plans, MemberAccumulators | Enrollee demographics, coverage, effective dates |
| **Plans** | → PlanBenefits, Members | Benefit design, deductibles, copays, OOP max |
| **PlanBenefits** | → Plans | Service category rules, prior auth, visit limits |
| **Providers** | → Claims | NPI, network status, specialty, contracted rates |
| **Claims** | → Members, Providers, ClaimLines, EOBs, Appeals | Header-level claim data, status, amounts |
| **ClaimLines** | → Claims | Line-level CPT, charges, allowed, paid amounts |
| **MemberAccumulators** | → Members, Plans | Deductible, OOP, visit counts by plan year |
| **EOBs** (ExplanationOfBenefits) | → Claims, Members | Generated EOB documents, line details |
| **PriorAuthorizations** | → Members, Providers | Auth requests, approved/denied, units/visits |
| **Referrals** | → Members, Providers | HMO referral tracking |
| **Appeals** | → Claims | Denial appeals, levels, resolutions |
| **Grievances** | → Members | Non-claim grievances |
| **AuditLogs** | — | PHI access, claim actions, immutable audit trail |
| **ConfigChangeLogs** | — | Rule, plan, config change history |
| **Users** | — | System users, roles |
| **WorkQueueItems** | → Claims | Pend queue, assignments, SLA tracking |

---

## Pricing Engine — 5 Pricing Methodologies

| Method | Description | When Used |
|--------|-------------|-----------|
| **RBRVS** | Resource-Based Relative Value Scale (Medicare Physician Fee Schedule). Uses RVUs (Work, Practice, Malpractice) × conversion factor × modifier. | Professional claims, default for physician services |
| **DRG** | MS-DRG (Diagnosis-Related Group) for inpatient hospital. Single payment per stay based on primary diagnosis, procedures, complications. | Inpatient institutional claims (place of service 21) |
| **Fee Schedule** | Contracted rates per CPT from provider agreement. `min(charged, fee_schedule) × rate_modifier`. | In-network contracted providers |
| **Percent of Medicare** | Allowed amount = Medicare rate × plan percentage (e.g., 150% for HDHP). | Reference-based plans, HDHP |
| **UCR** | Usual, Customary, Reasonable. Typically 80th percentile of market reference data. `min(charged, ucr_reference)`. | Out-of-network claims |

---

## Fraud Detection — Hybrid Approach

The fraud detection engine uses a **weighted blend of heuristic rules (60%) and ML anomaly detection (40%)**.

### Heuristic Rules

- **HIGH_COST** — Total charge exceeds configurable threshold
- **EXCESSIVE_LINE_CHARGE** — Line charge > 3× average for CPT
- **HIGH_FREQUENCY** — Member has >10 claims in 30 days
- **ELEVATED_FREQUENCY** — Member has 5–10 claims in 30 days
- **SAME_DAY_MULTIPLE** — 3+ claims same day for same member
- **HIGH_RISK_PROVIDER** — Provider has elevated fraud score
- **PROVIDER_CHARGE_OUTLIER** — Charge is 5× provider’s average
- **POTENTIAL_UPCODING** — High-level E&M code with simple diagnosis
- **UNBUNDLING** — Bundled procedures billed separately
- **AGE_MISMATCH** / **PHANTOM_BILLING** — Services unlikely for demographics

### ML Component — Isolation Forest

- Unsupervised anomaly detection via scikit-learn `IsolationForest`
- Features: total charge, line count, max/avg line charge, ER flag, member age, secondary diagnosis
- Trained on historical claims (≥10 samples)
- Decision function normalized to 0–1 (higher = more anomalous)
- Final score = `0.6 × heuristic + 0.4 × ml_score`

---

## Explainable AI Adjudication Engine

The `ExplainableAdjudicator` service provides full transparency into claim approval/denial decisions, combining ML prediction with rule-based evaluation.

### Architecture

```
┌────────────────────────────────────────────────────────────────────────────┐
│                    EXPLAINABLE ADJUDICATION                                  │
├────────────────────────────────────────────────────────────────────────────┤
│                                                                            │
│  ┌──────────────────┐    ┌──────────────────┐    ┌──────────────────┐     │
│  │  Feature Extract  │    │  Rule Evaluation  │    │  Similar Claims  │     │
│  │  10 input features│    │  11 weighted rules│    │  Historical match │     │
│  └────────┬─────────┘    └────────┬─────────┘    └────────┬─────────┘     │
│           │                       │                       │                │
│           ▼                       ▼                       ▼                │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │              COMPOSITE SCORING ENGINE                             │      │
│  │  overall_score = 0.6 × rule_score + 0.3 × ml_score − 0.1 × fraud │      │
│  └──────────────────────────────────────────────────────────────────┘      │
│           │                                                                │
│           ▼                                                                │
│  ┌──────────────────────────────────────────────────────────────────┐      │
│  │  RECOMMENDATION: APPROVE (≥70) │ REVIEW (40-70) │ DENY (<40)    │      │
│  └──────────────────────────────────────────────────────────────────┘      │
└────────────────────────────────────────────────────────────────────────────┘
```

### ML Model

| Parameter | Value |
|-----------|-------|
| **Algorithm** | GradientBoostingClassifier (scikit-learn) |
| **Training Data** | 4,000+ labeled claims (approved/denied) via batch SQL |
| **Features** | total_charge, line_count, avg_line_charge, fraud_score, member_age, in_network, deductible_utilization, filing_days, is_preventive, log_charge |
| **Metrics** | Accuracy, R² Score, Precision, Recall, F1 Score |
| **Output** | Approval/denial probabilities + confidence score |

### Rule Weights

| Rule | Weight | Category |
|------|--------|----------|
| Member Eligibility | 20% | eligibility |
| Fraud Risk | 12% | fraud |
| Provider Validity | 12% | eligibility |
| Service Coverage | 10% | clinical |
| Prior Authorization | 8% | clinical |
| Timely Filing | 8% | financial |
| Duplicate Check | 7% | financial |
| Code Validity | 7% | coding |
| Amount Reasonableness | 6% | financial |
| Network Status | 5% | eligibility |
| Clinical Appropriateness | 5% | clinical |

### Output

Each `GET /claims/{id}/reasoning` response includes:
- **Recommendation** with confidence and approval/denial probabilities
- **Model metrics** (R², accuracy, precision, recall, F1) for transparency
- **Feature explanations** with contribution scores and plain-English descriptions
- **Rule evaluations** with pass/fail, weight, and reasoning for each rule
- **Similar claims stats** with historical approval rates

---

## Technology Stack

| Component | Technology |
|-----------|------------|
| **Frontend** | React 18, Vite 7, Tailwind CSS v4, Recharts, Lucide React, React Router v6 |
| **Runtime** | Python 3.11+ |
| **Web Framework** | FastAPI |
| **ORM** | SQLAlchemy 2.0 |
| **Validation** | Pydantic v2 |
| **ML / Data** | scikit-learn, numpy, pandas |
| **Database** | SQLite (dev), PostgreSQL (prod) |
| **Async** | aiosqlite, uvicorn |
| **Streaming** | Apache Kafka (KRaft, optional), aiokafka |
| **Testing** | pytest, pytest-asyncio, pytest-cov |

### Frontend Architecture

The React frontend uses a single-page application (SPA) architecture:

| Component | Purpose |
|-----------|---------|
| **Layout.jsx** | Persistent sidebar navigation + content outlet |
| **api.js** | Centralized API client with 20+ endpoint methods |
| **KPICard.jsx** | Reusable metric card with icon, value, trend indicator |
| **DataTable.jsx** | Generic sortable table with custom cell renderers |
| **StatusBadge.jsx** | Color-coded status pills for 15+ status types |
| **PageHeader.jsx** | Consistent page title + action buttons |
| **ReasoningPanel.jsx** | Explainable AI reasoning: model metrics, feature bars, rule evaluations |

**Pages:**

| Page | API Endpoints Used | Key Visualizations |
|------|-------------------|-------------------|
| Dashboard | `/analytics/dashboard`, `/analytics/kpis`, `/analytics/financial`, `/analytics/utilization` | 8 KPI cards, donut chart, waterfall, dual-axis bar |
| Claims | `/claims/`, `POST /claims/`, `/claims/{id}/reasoning` | Claims table, submission form, AI reasoning panel |
| Members | `/members/`, `/members/{id}/eligibility` | Member table, eligibility check panel |
| Providers | `/providers/`, `/analytics/providers/leaderboard` | Provider table, payment leaderboard chart |
| Analytics | `/analytics/trends`, `/analytics/denials`, `/analytics/utilization`, `/analytics/plans/comparison` | Line chart, pie chart, horizontal bar, comparison table |
| Search | `/search/` | Result cards with entity-type icons |
| Admin | `/admin/users`, `/admin/queue/stats`, `/admin/queue/items`, `/admin/audit` | User/role table, queue KPIs, queue table, audit log |

---

## Kafka Event-Driven Architecture (Optional)

Adjudicare supports an **optional Apache Kafka backbone** for event-driven processing. When `CAE_KAFKA_ENABLED=true`, the platform publishes events to five Kafka topics and consumes inbound claims asynchronously.

### Event Flow

```
┌──────────────┐         ┌──────────────────────┐         ┌─────────────────────┐
│  REST API    │────────→│  10-Step Pipeline     │────────→│  Kafka Topics       │
│  (sync)      │         │  (ClaimsProcessor)    │         │                     │
├──────────────┤         └──────────────────────┘         │  claims.lifecycle   │
│  Kafka       │────────→│  submit_claim()       │         │  claims.fraud-alerts│
│  Consumer    │         │  process_claim()       │         │  claims.sla-breaches│
│  (async)     │         └───────────────────────┘         │  claims.audit       │
└──────────────┘                                           └─────────────────────┘
       ▲
       │
┌──────────────┐
│ claims.ingest│  ← External systems / batch jobs
└──────────────┘
```

### Topics

| Topic | Key | Producers | Consumers | Purpose |
|-------|-----|-----------|-----------|---------|
| `claims.ingest` | `member_id` | External systems, batch jobs | `ClaimConsumer` | Inbound claims for async processing |
| `claims.lifecycle` | `claim_id` | `ClaimsProcessor` | Analytics, dashboards | Every pipeline state transition |
| `claims.fraud-alerts` | `claim_id` | `FraudDetector` | SIU team, alerting | Fraud score above threshold |
| `claims.sla-breaches` | `claim_id` | `QueueManager` | Escalation, notifications | SLA approaching/exceeded |
| `claims.audit` | `actor_id` | `AuditService` | Compliance, SIEM | HIPAA audit trail events |

### Design Decisions

- **Optional dependency** — Kafka is off by default (`CAE_KAFKA_ENABLED=false`). Producer methods silently no-op when disabled. Zero regression for existing users.
- **KRaft mode** — No Zookeeper needed. Single `docker compose up kafka` for local dev.
- **aiokafka** — Async-native Python Kafka client that fits naturally with FastAPI's async lifespan.
- **JSON serialization** — All events are JSON-encoded with ISO 8601 timestamps for interoperability.
- **Graceful degradation** — Kafka publish failures are logged but never block claim processing.

---

## Scalability Considerations

| Component | Scaling Strategy |
|-----------|------------------|
| **API Layer** | Horizontal scaling behind load balancer; stateless FastAPI workers |
| **Database** | Read replicas for analytics; connection pooling; partitioning by claim date |
| **Pricing / Rules** | Cache fee schedules, RBRVS tables, plan configs in Redis |
| **Fraud ML** | Periodic model retraining; pre-compute provider/member features; async scoring |
| **Queue / Pend** | Separate worker pool; queue partitioning by type/priority |
| **EOB Generation** | Async background jobs; template caching; batch 835 generation |
| **Analytics** | CQRS: separate read model; pre-aggregated tables; OLAP |
| **Event Streaming** | Kafka partitioning by claim_id; consumer groups for parallel processing; multi-broker for HA |
| **Microservice Decomposition** | Eligibility, Pricing, Fraud, EOB can be split into separate services with Kafka event-driven coordination |

---

## Security

| Requirement | Implementation |
|-------------|----------------|
| **HIPAA Compliance** | PHI encryption at rest and in transit; access controls; audit logging |
| **Audit Logging** | Immutable audit trail for PHI access, claim actions, config changes |
| **PHI Masking** | SSN, DOB, address masked in UI unless explicit "View PHI" permission |
| **RBAC** | Role-based access: Admin, Supervisor, Adjuster, Analyst, Auditor |
| **Session Management** | Configurable timeouts, MFA for PHI access |
| **API Security** | API key management, rate limiting, input validation |
