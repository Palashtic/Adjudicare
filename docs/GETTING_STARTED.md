# Adjudicare — Getting Started Guide

This guide will help you set up and run **Adjudicare**, an enterprise claims adjudication engine for US health insurance. It replaces legacy mainframe systems (Facets, QNXT, AMISYS) with a real-time, AI-native, cloud-first engine featuring a full React dashboard.

---

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation](#installation)
3. [Database Initialization](#database-initialization)
4. [Start Backend](#start-backend)
5. [Frontend Setup](#frontend-setup)
6. [Verifying the Installation](#verifying-the-installation)
7. [Running Tests](#running-tests)
8. [Project Structure](#project-structure)
9. [Configuration](#configuration)
10. [Kafka (Optional)](#kafka-optional)
11. [Common Issues & Troubleshooting](#common-issues--troubleshooting)
12. [What to Explore First](#what-to-explore-first)

---

## Prerequisites

Before you begin, ensure you have the following installed:

| Requirement | Version | Purpose |
|-------------|---------|---------|
| **Python** | 3.11+ | Backend API, ML services, data processing |
| **Node.js** | 18+ | Frontend React dashboard |
| **pip** | — | Python package management |
| **npm** | — | Node.js package management |

Verify your installations:

```bash
python --version   # Should be 3.11 or higher
node --version     # Should be 18 or higher
pip --version
npm --version
```

---

## Installation

### Backend Setup

1. Navigate to the claims adjudication engine directory:

   ```bash
   cd claims-adjudication-engine
   ```

2. Create and activate a Python virtual environment:

   ```bash
   python -m venv venv
   source venv/bin/activate   # macOS/Linux
   venv\Scripts\activate     # Windows
   ```

3. Install Python dependencies:

   ```bash
   pip install -r requirements.txt
   ```

---

## Database & Data Setup

The app uses SQLite (`claims_engine.db`) for storage. There are two ways to run it — with the included data file, or generating fresh data from scratch.

---

### Path 1: Run With the Included Database (Fastest)

The repo ships with a pre-populated `claims_engine.db` (~63MB) containing:

| Data | Count |
|------|------:|
| Members | 10,000 |
| Providers | 500 |
| Claims (fully adjudicated) | 100,000+ |
| Insurance Plans | 10 |
| Prior Authorizations | ~5,000 |
| Appeals | ~3,000 |
| EOBs | ~80,000 |
| Audit Log Entries | ~10,000 |
| Work Queue Items | ~2,000 |

**Steps:**

```bash
# 1. Verify the database exists
ls -lh claims_engine.db
# Should show ~63MB file

# 2. Start the backend
uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload

# 3. In a new terminal, start the frontend
cd frontend && npm install && npm run dev
```

That's it. Open http://localhost:3000 — the dashboard loads with all data ready.

---

### Path 2: Generate Fresh Data (If Database Is Missing or You Want Custom Data)

If `claims_engine.db` doesn't exist (e.g., you deleted it or cloned without LFS), you need to generate data before the app will show anything.

#### Step 1: Generate the full dataset

```bash
# Make sure you're in the project root with venv activated
cd claims-adjudication-engine
source venv/bin/activate

# Generate 10K members, 500 providers, 100K claims
python -m src.services.data_generator --members 10000 --providers 500 --claims 100000
```

This creates `claims_engine.db` from scratch. Takes **3-5 minutes** depending on your machine.

#### Step 2: Start the backend

```bash
uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload
```

#### Step 3: Start the frontend

```bash
# In a new terminal
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 — dashboard should now show all KPIs and charts.

---

### Data Generator — Full Reference

```bash
python -m src.services.data_generator [OPTIONS]
```

| Flag | Default | Description |
|------|---------|-------------|
| `--members N` | 10000 | Number of members (insured individuals) to generate |
| `--providers N` | 500 | Number of healthcare providers to generate |
| `--claims N` | 100000 | Number of claims to generate and adjudicate |
| `--seed N` | 42 | Random seed for reproducible data |
| `--claims-only` | — | Only generate claims (assumes members/providers already exist in DB) |
| `--accumulators-only` | — | Only regenerate member accumulators (deductible/OOP tracking) |

**Examples:**

```bash
# Small dataset for quick testing (~30 seconds)
python -m src.services.data_generator --members 100 --providers 20 --claims 1000

# Medium dataset for development (~1 minute)
python -m src.services.data_generator --members 1000 --providers 100 --claims 10000

# Large dataset for analytics/stress testing (~5 minutes)
python -m src.services.data_generator --members 10000 --providers 500 --claims 100000

# Add more claims to an existing database (keep existing members/providers)
python -m src.services.data_generator --claims-only --claims 50000

# Regenerate accumulators only
python -m src.services.data_generator --accumulators-only
```

#### Alternative: Seed Script (Minimal Data)

For the smallest possible dataset (a handful of plans, providers, members — no claims):

```bash
python -m src.db.seed
```

This creates reference data only. You'll need to submit claims manually through the UI or API.

---

### Resetting the Database

To start completely fresh:

```bash
# Delete the existing database
rm claims_engine.db

# Regenerate (pick your size)
python -m src.services.data_generator --members 10000 --providers 500 --claims 100000
```

The database is automatically created and all 15 tables are initialized when the generator runs.

---

## Start Backend

From the `claims-adjudication-engine` directory (with your venv activated):

```bash
uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload
```

- **API Docs (Swagger UI):** http://localhost:8000/docs  
- **ReDoc:** http://localhost:8000/redoc  
- **Health Check:** http://localhost:8000/health  

The `--reload` flag enables auto-restart on code changes during development.

---

## Frontend Setup

1. Open a **new terminal** (keep the backend running in the first one).

2. Navigate to the frontend directory:

   ```bash
   cd frontend
   ```

3. Install dependencies:

   ```bash
   npm install
   ```

4. Start the development server:

   ```bash
   npm run dev
   ```

- **Dashboard:** http://localhost:3000  

The frontend uses Vite and proxies `/api` and `/health` requests to the backend at `http://127.0.0.1:8000`.

---

## Verifying the Installation

1. **Backend health:** Visit http://localhost:8000/health — should return:
   ```json
   {"status": "healthy", "version": "1.0.0"}
   ```

2. **Frontend:** Visit http://localhost:3000 — the dashboard should load with KPI cards and charts.

3. **End-to-end:** Go to the **Claims** page, submit a test claim via the form, and verify the 10-step adjudication runs successfully.

---

## Running Tests

Run the full test suite from the `claims-adjudication-engine` root:

```bash
python -m pytest tests/ -v
```

Run specific test modules:

```bash
python -m pytest tests/test_claims_processor.py -v
python -m pytest tests/test_api/ -v
```

The project includes 54+ tests covering rules engine, NCCI edits, pricer, eligibility, benefit calculator, fraud detection, analytics, and API endpoints.

---

## Project Structure

```
claims-adjudication-engine/
├── config/
│   ├── __init__.py
│   └── settings.py              # App config, DB URL, thresholds
├── data/
│   └── sample_claims.json       # Sample claim payloads
├── docs/
│   ├── API_REFERENCE.md
│   ├── ARCHITECTURE.md
│   ├── FRONTEND_GUIDE.md
│   ├── GETTING_STARTED.md       # You are here
│   ├── PRODUCT_FEATURES.md
│   └── screenshots/
├── frontend/
│   ├── src/
│   │   ├── components/          # Layout, DataTable, ReasoningModal, etc.
│   │   ├── pages/               # Dashboard, Claims, Members, Providers, etc.
│   │   ├── services/
│   │   │   └── api.js           # API client
│   │   ├── App.jsx
│   │   └── main.jsx
│   ├── index.html
│   ├── package.json
│   └── vite.config.js           # Vite + proxy to backend
├── src/
│   ├── api/
│   │   ├── middleware/          # Error handling
│   │   └── routes/              # claims, members, plans, providers, etc.
│   ├── db/
│   │   ├── database.py          # SQLAlchemy engine, init
│   │   ├── seed.py              # Seed script
│   │   └── backfill.py          # User/audit backfill
│   ├── edi/
│   │   └── parser_837.py        # EDI 837P parser
│   ├── models/                  # SQLAlchemy models (claim, member, etc.)
│   ├── schemas/                 # Pydantic request/response schemas
│   ├── services/                # Business logic
│   │   ├── claims_processor.py   # 10-step adjudication pipeline
│   │   ├── rules_engine.py      # Business rules
│   │   ├── ncci_editor.py       # NCCI PTP + MUE
│   │   ├── pricer.py            # RBRVS/DRG/UCR pricing
│   │   ├── fraud_detector.py    # ML + heuristics
│   │   ├── explainable_adjudicator.py  # AI reasoning
│   │   ├── data_generator.py    # Synthetic data
│   │   └── ...                  # 19 service modules total
│   ├── utils/                   # Codes, constants, RBRVS, DRG weights
│   └── main.py                  # FastAPI app entry point
├── tests/                       # pytest suite
│   ├── test_api/                # API integration tests
│   ├── conftest.py              # Fixtures
│   └── test_*.py
├── README.md
├── requirements.txt
└── claims_engine.db             # SQLite DB (63MB, pre-populated with 100K+ claims)
```

---

## Configuration

| Setting | Default | Description |
|---------|---------|-------------|
| **Database** | SQLite (dev) | `sqlite:///./claims_engine.db` — Use PostgreSQL URL for production |
| **API Port** | 8000 | Configurable via uvicorn `--port` |
| **Frontend Port** | 3000 | Vite dev server (see `frontend/vite.config.js`) |
| **CORS** | localhost:3000 | Allowed origins for frontend (`main.py`) |

### Environment Variables

Prefix: `CAE_` (e.g., `CAE_DATABASE_URL`). Create a `.env` file in the project root:

```bash
CAE_DATABASE_URL=sqlite:///./claims_engine.db
CAE_DEBUG=false
CAE_FRAUD_SCORE_THRESHOLD=0.75
CAE_MAX_CLAIM_AMOUNT=1000000
```

For PostgreSQL in production:

```bash
CAE_DATABASE_URL=postgresql://user:pass@host:5432/adjudicare
```

### Kafka (Optional)

Kafka is **disabled by default** — the app runs perfectly without it. To enable event-driven streaming:

1. **Start Kafka locally** (requires Docker):

   ```bash
   docker compose up -d kafka kafka-ui
   ```

   This starts a single-broker Kafka cluster in **KRaft mode** (no Zookeeper) and a web-based Kafka UI at http://localhost:8080.

2. **Enable Kafka in the app** by adding to your `.env`:

   ```bash
   CAE_KAFKA_ENABLED=true
   CAE_KAFKA_BOOTSTRAP_SERVERS=localhost:9092
   CAE_KAFKA_GROUP_ID=adjudicare-claims
   CAE_KAFKA_AUTO_OFFSET_RESET=earliest
   ```

3. **Restart the backend**:

   ```bash
   uvicorn src.main:app --reload
   ```

   The app will now:
   - **Consume** inbound claims from the `claims.ingest` topic
   - **Publish** lifecycle events to `claims.lifecycle` on every pipeline step
   - **Publish** fraud alerts to `claims.fraud-alerts` when scores exceed threshold
   - **Publish** SLA breach warnings to `claims.sla-breaches`
   - **Publish** HIPAA audit events to `claims.audit`

4. **View events** in Kafka UI at http://localhost:8080

| Kafka Topic | Purpose |
|-------------|---------|
| `claims.ingest` | Inbound claims for async processing |
| `claims.lifecycle` | Every pipeline state transition |
| `claims.fraud-alerts` | Claims with fraud score above threshold |
| `claims.sla-breaches` | Work queue items approaching/exceeding SLA |
| `claims.audit` | HIPAA audit events (PHI access, config changes) |

**Without Docker:** Point `CAE_KAFKA_BOOTSTRAP_SERVERS` to any existing Kafka cluster. Topics are auto-created on first publish.

---

## Common Issues & Troubleshooting

### Port already in use

**Symptom:** `Address already in use` or `bind: address already in use`

**Backend (8000):**

```bash
lsof -ti:8000 | xargs kill -9
```

**Frontend (3000):**

```bash
lsof -ti:3000 | xargs kill -9
```

### Database locked

**Symptom:** `database is locked` or similar SQLite errors

- Stop all running backend instances (multiple uvicorn processes).
- Close any DB browsers or tools connected to `claims_engine.db`.
- Restart the backend.

### Frontend proxy errors

**Symptom:** 502 Bad Gateway, or API calls fail from the UI

- Ensure the backend is running on port 8000: `uvicorn src.main:app --host 127.0.0.1 --port 8000 --reload`
- Vite proxies `/api` and `/health` to `http://127.0.0.1:8000` — verify the backend responds at http://localhost:8000/health

### Missing dependencies

**Symptom:** `ModuleNotFoundError` or missing Python packages

```bash
pip install -r requirements.txt
```

**Symptom:** Frontend build or runtime errors

```bash
cd frontend && npm install
```

### Empty dashboard or "No data"

- The repo ships with a pre-populated `claims_engine.db` (63MB). If it's missing, regenerate it:
  ```bash
  python -m src.services.data_generator --members 10000 --providers 500 --claims 100000
  ```
- Or run the smaller seed: `python -m src.db.seed`
- Ensure `claims_engine.db` exists in the project root and contains data.

### Python 3.11+ required

**Symptom:** Syntax or compatibility errors with older Python

```bash
python --version   # Must be 3.11+
```

Use `pyenv`, `conda`, or your system's package manager to install Python 3.11+.

---

## What to Explore First

1. **Dashboard** — Executive KPIs, claims status donut, financial waterfall, utilization by category.  
   → http://localhost:3000

2. **Claims** — Submit a claim through the form and watch the 10-step adjudication pipeline in real time.  
   → Claims → Submit Claim

3. **AI Reasoning** — Click the brain icon on any claim to see explainable AI analysis: feature importance, rule-by-rule evaluation, similar claims, confidence score.  
   → Claims list → brain icon

4. **Analytics** — Denial analysis (9 categorized reasons), trends, utilization, plan comparison.  
   → Analytics

5. **Glossary** — 27 searchable healthcare and ML terms with category filters.  
   → Glossary

6. **Admin** — User roles (6 roles with authority limits), work queue, HIPAA audit log.  
   → Admin

---

## Next Steps

- **[Architecture](ARCHITECTURE.md)** — System design and 10-step pipeline
- **[API Reference](API_REFERENCE.md)** — All 35+ endpoints with examples
- **[Frontend Guide](FRONTEND_GUIDE.md)** — Page-by-page walkthrough with screenshots
- **[Database Schema](DATABASE_SCHEMA.md)** — 15 tables, 327 columns, ER diagram
- **[Tech Stack](TECH_STACK.md)** — Technology choices with justifications
- **[Glossary](GLOSSARY.md)** — 60+ healthcare, coding, ML, and financial terms
- **[Product Features](PRODUCT_FEATURES.md)** — 260-feature PRD
- **[Requirements Traceability](REQUIREMENTS_TRACEABILITY.md)** — What was required vs what was built
