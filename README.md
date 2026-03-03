# Adjudicare

Adjudicare is an enterprise-grade claims processing platform for US health insurance. Replaces legacy mainframe systems (Facets, QNXT, AMISYS) with a real-time, AI-native, cloud-first engine featuring a full React dashboard.

## Screenshots

| Dashboard | Claims (with ICD-10 codes) |
|:---------:|:--------------------------:|
| ![Dashboard](docs/screenshots/01_dashboard.png) | ![Claims](docs/screenshots/02_claims.png) |

| AI Reasoning Popup | Rules + Glossary |
|:------------------:|:----------------:|
| ![Reasoning](docs/screenshots/12_reasoning_header.png) | ![Rules](docs/screenshots/14_reasoning_rules.png) |

| Denial Analysis | Admin Users & Roles |
|:---------------:|:-------------------:|
| ![Denials](docs/screenshots/04_analytics_denials.png) | ![Admin](docs/screenshots/05_admin_users.png) |

| Glossary | AI/ML Terms |
|:--------:|:-----------:|
| ![Glossary](docs/screenshots/15_glossary.png) | ![AI/ML](docs/screenshots/16_glossary_aiml.png) |

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────────┐
│                  React Frontend (Vite + Tailwind + Recharts)                  │
│  Dashboard │ Claims │ Members │ Providers │ Analytics │ Search │ Admin       │
├──────────────────────────────────────────────────────────────────────────────┤
│                        FastAPI REST API Layer                                │
│  /claims  /members  /plans  /providers  /eob  /analytics  /appeals  /admin  │
│  /authorizations  /search                                                    │
├──────────────────────────────────────────────────────────────────────────────┤
│                     10-Step Claims Processing Pipeline                        │
│                                                                              │
│  ┌────────┐ ┌─────────┐ ┌──────┐ ┌──────┐ ┌──────┐ ┌────────┐ ┌────────┐  │
│  │Eligibil│→│  Rules  │→│ NCCI │→│Prior │→│Pricer│→│Benefit │→│ Fraud  │  │
│  │  ity   │ │ Engine  │ │Edits │ │ Auth │ │RBRVS │ │  Calc  │ │Detector│  │
│  └────────┘ └─────────┘ └──────┘ └──────┘ │ DRG  │ └────────┘ └────────┘  │
│                                             └──────┘                         │
│  ┌──────────────────────────────────────────────────────────────────────┐    │
│  │                    Adjudication Decision                              │    │
│  │          APPROVE  │  DENY  │  PEND FOR REVIEW                        │    │
│  └──────────────────────────────────────────────────────────────────────┘    │
│         │                                        │                           │
│         ▼                                        ▼                           │
│  ┌──────────────┐                    ┌────────────────────┐                  │
│  │EOB + 835 Gen │                    │ Queue Manager + SLA│                  │
│  └──────────────┘                    └────────────────────┘                  │
├──────────────────────────────────────────────────────────────────────────────┤
│                      Analytics & Intelligence Layer                          │
│  Provider Profiler │ Risk Stratifier │ Claim Forecaster │ Network Analyzer  │
├──────────────────────────────────────────────────────────────────────────────┤
│  COB Engine │ Appeal Service │ Authorization │ Audit │ Search │ Remittance  │
├──────────────────────────────────────────────────────────────────────────────┤
│                   Kafka Event Streaming (Optional)                           │
│  claims.ingest → Consumer │ claims.lifecycle │ claims.fraud-alerts          │
│  claims.sla-breaches │ claims.audit                                          │
├──────────────────────────────────────────────────────────────────────────────┤
│              SQLAlchemy ORM  │  16 Tables  │  SQLite / PostgreSQL            │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Core Features

### Claims Processing (10-step pipeline)
- **Eligibility Verification** — Real-time member coverage validation
- **Business Rules Engine** — 7 configurable rules: timely filing, duplicates, code validation, provider check, coverage, prior auth, amounts
- **NCCI Edit Engine** — CMS Procedure-to-Procedure (PTP) edits, Medically Unlikely Edits (MUE), modifier bypass logic
- **Prior Authorization** — Create, approve, deny, validate, consume auth units
- **Multi-Method Pricer** — RBRVS (physician), DRG (inpatient), Fee Schedule, % of Medicare, UCR (out-of-network)
- **Benefit Calculator** — Deductible, copay, coinsurance, OOP max with real-time accumulator tracking
- **Fraud Detection** — Hybrid ML (Isolation Forest) + 6 heuristic patterns: upcoding, unbundling, frequency, provider patterns, geographic/temporal impossibility

### Explainable AI Adjudication
- **GradientBoosting Model** — Trained on historical claims data with 10 input features
- **Feature Importance** — Ranked features with directional contribution scores and plain-English explanations
- **R² Score & Model Metrics** — Accuracy, precision, recall, F1 score displayed for transparency
- **Rule-by-Rule Evaluation** — 11 weighted rules with pass/fail status and category tags
- **Similar Claims Analysis** — Historical approval rates for claims with same diagnosis/charge range
- **Confidence Scoring** — Approval/denial probability with overall composite score (0-100)

### Frontend Dashboard (React)
- **Executive Dashboard** — 8 KPI cards, claims status donut chart, financial waterfall, utilization by category
- **Claims Management** — Searchable list, inline submission form with real-time 10-step adjudication
- **AI Reasoning Panel** — Click any claim's brain icon to see full explainable AI analysis
- **Members** — Member roster with click-to-check eligibility verification
- **Providers** — Provider directory with payment leaderboard and fraud score analysis
- **Analytics Suite** — 4-tab view: claims trends, denial analysis (9 categorized reasons), utilization, plan comparison
- **Global Search** — Search claims, members, providers by any field with result cards
- **Admin Console** — User/role management (6 roles with authority limits), work queue, HIPAA audit trail
- **Glossary** — 27 searchable healthcare & ML terms with category filters and detailed explanations

### Data Science & Analytics
- **Provider Profiling** — KMeans clustering, tiering (gold/silver/bronze/watch), peer comparison
- **Risk Stratification** — HCC risk scoring, 20 ICD-10→HCC mappings, care gap identification
- **Claim Forecasting** — Volume and cost prediction with seasonal decomposition
- **IBNR Estimation** — Chain ladder method for incurred-but-not-reported claims

### Operations & Compliance
- **Appeals Workflow** — File, review, resolve (upheld/overturned), escalate, with SLA tracking
- **Work Queue Management** — Skill-based routing, SLA countdowns, auto-assignment, rebalancing
- **HIPAA Audit Logging** — PHI access tracking, config change history, break-the-glass support
- **COB Engine** — Birthday rule, gender rule, active/inactive, Medicare secondary payer
- **835 Remittance Generation** — X12 835 ERA with claim-level and line-level detail
- **EDI 837 Parser** — Parse ANSI X12 837P professional claims
- **Synthetic Data Generator** — Generate millions of realistic claims at scale
- **Kafka Event Streaming** — Optional event-driven architecture: lifecycle events, fraud alerts, SLA breaches, audit trail (5 topics, KRaft mode, zero regression when disabled)

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite, Tailwind CSS v4, Recharts, Lucide React |
| API | FastAPI, Pydantic v2 |
| ORM | SQLAlchemy 2.0 (Mapped) |
| Database | SQLite (dev) / PostgreSQL (prod) |
| ML | scikit-learn (GradientBoosting, Isolation Forest, KMeans, LinearRegression) |
| Numerical | NumPy, Pandas |
| Testing | pytest (54+ tests) |
| Streaming | Apache Kafka (KRaft mode, optional), aiokafka |
| Pricing | RBRVS/RVU, MS-DRG, NCCI edits |

## Quick Start

```bash
# Backend
pip install -r requirements.txt
python -m src.services.data_generator --members 10000 --providers 500 --claims 100000
uvicorn src.main:app --reload
# API docs: http://localhost:8000/docs

# Frontend
cd frontend
npm install
npm run dev
# Dashboard: http://localhost:3000

# Kafka (optional — requires Docker)
docker compose up -d kafka kafka-ui
# Set CAE_KAFKA_ENABLED=true in .env, restart backend
# Kafka UI: http://localhost:8080
```

## API Endpoints (35+)

| Section | Endpoints | Description |
|---------|:---------:|-------------|
| Claims | 7 | Submit, adjudicate, list, stats, AI reasoning |
| Members | 4 | CRUD, eligibility check, accumulators |
| Plans | 4 | CRUD, benefit rules |
| Providers | 3 | CRUD, network lookup |
| EOB | 2 | View, member history |
| Analytics | 8 | Dashboard, KPIs, trends, denials, utilization |
| Authorization | 6 | Create, approve, deny, validate |
| Appeals | 6 | File, resolve, escalate, stats |
| Admin | 9 | Users/roles, queue mgmt, audit logs, PHI access |
| Search | 4 | Global + entity-specific search |

## Project Structure

```
claims-adjudication-engine/
├── config/settings.py
├── src/
│   ├── main.py                          # FastAPI app (35+ endpoints, CORS)
│   ├── api/routes/                      # 10 route modules
│   ├── models/                          # 9 model modules, 16 tables
│   ├── schemas/                         # Pydantic request/response schemas
│   ├── services/                        # 19 service modules
│   │   ├── claims_processor.py          # 10-step orchestrator
│   │   ├── eligibility_service.py       # Coverage verification
│   │   ├── rules_engine.py              # Business rules
│   │   ├── ncci_editor.py               # NCCI PTP + MUE edits
│   │   ├── pricer.py                    # RBRVS/DRG/UCR pricing
│   │   ├── authorization_service.py     # Prior auth workflow
│   │   ├── benefit_calculator.py        # Cost-sharing math
│   │   ├── fraud_detector.py            # ML + heuristic scoring
│   │   ├── explainable_adjudicator.py   # Explainable AI reasoning engine
│   │   ├── eob_generator.py             # EOB documents
│   │   ├── cob_engine.py                # Coordination of Benefits
│   │   ├── appeal_service.py            # Appeals workflow
│   │   ├── analytics_service.py         # KPIs + dashboards
│   │   ├── provider_profiler.py         # ML provider tiering
│   │   ├── risk_stratifier.py           # HCC risk scoring
│   │   ├── claim_forecaster.py          # Time series forecasting
│   │   ├── queue_manager.py             # Work queue + SLA
│   │   ├── audit_service.py             # HIPAA audit trail
│   │   ├── kafka_producer.py            # Kafka event publisher (optional)
│   │   ├── kafka_consumer.py            # Kafka claim ingestion consumer
│   │   ├── search_service.py            # Global search
│   │   ├── remittance_generator.py      # 835 ERA generation
│   │   └── data_generator.py            # Synthetic data at scale
│   ├── edi/
│   │   └── parser_837.py               # EDI 837P parser
│   └── utils/
│       ├── codes.py                     # ICD-10 + CPT reference
│       ├── constants.py                 # Enums + constants
│       ├── drg_weights.py               # MS-DRG table + grouper
│       ├── rbrvs_rvu.py                 # RBRVS RVU table + calculator
│       └── ncci_edits.py                # NCCI PTP pairs + MUE limits
├── frontend/
│   ├── src/
│   │   ├── pages/                       # 8 page components
│   │   ├── components/                  # 7 reusable components (+ ReasoningModal)
│   │   └── services/api.js             # API client (25+ endpoints)
│   ├── vite.config.js                   # Vite + Tailwind + proxy
│   └── package.json
├── tests/                               # 54+ tests
├── docker-compose.yml                   # Kafka (KRaft) + Kafka UI for local dev
├── data/sample_claims.json
└── docs/
    ├── PRODUCT_FEATURES.md              # 260-feature PRD
    ├── ARCHITECTURE.md                  # System architecture
    ├── API_REFERENCE.md                 # Full API reference
    ├── FRONTEND_GUIDE.md                # Frontend walkthrough + screenshots
    ├── GLOSSARY.md                      # 60+ healthcare & ML term definitions
    ├── DATABASE_SCHEMA.md               # 15 tables, 327 columns, ER diagram
    ├── TECH_STACK.md                    # Technology choices & justifications
    ├── GETTING_STARTED.md               # Installation & run guide
    ├── REQUIREMENTS_TRACEABILITY.md     # What was required vs what was built
    └── screenshots/                     # 16 UI screenshots
```

## Documentation

| Document | Description |
|----------|-------------|
| **[Getting Started](docs/GETTING_STARTED.md)** | Installation, setup, and running the app |
| **[Architecture](docs/ARCHITECTURE.md)** | System design, pipeline, data model, scalability |
| **[API Reference](docs/API_REFERENCE.md)** | All 35+ endpoints with examples |
| **[Frontend Guide](docs/FRONTEND_GUIDE.md)** | Page-by-page walkthrough with screenshots |
| **[Database Schema](docs/DATABASE_SCHEMA.md)** | 15 tables, 327 columns, ER diagram, relationships |
| **[Tech Stack](docs/TECH_STACK.md)** | Technology choices with alternatives & justifications |
| **[Glossary](docs/GLOSSARY.md)** | 60+ healthcare, coding, ML, and financial term definitions |
| **[Product Features](docs/PRODUCT_FEATURES.md)** | 260-feature PRD across all domains |
| **[Requirements Traceability](docs/REQUIREMENTS_TRACEABILITY.md)** | What was required vs what was built — feature-by-feature audit |

## Lines of Code

| Category | Files | Lines |
|----------|:-----:|------:|
| Backend Python | 82 | 13,247 |
| Frontend (React/JSX/CSS) | 19 | 2,242 |
| Documentation (Markdown) | 8 | 3,273 |
| **Total** | **109+** | **18,762+** |
