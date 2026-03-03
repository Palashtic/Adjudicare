# Adjudicare — Technology Stack & Justification

This document explains every technology used in the Adjudicare claims adjudication engine and why each was chosen over alternatives.

---

## Backend

### Python 3.11+

- **Why:** Rich ML/data science ecosystem (scikit-learn, numpy, pandas), rapid development, strong typing with type hints
- **Alternatives considered:** Java (too verbose for rapid prototyping), Go (limited ML libraries), Node.js (weaker data science ecosystem)

### FastAPI

- **Why:** Async support, automatic OpenAPI/Swagger docs, Pydantic validation, high performance (Starlette/Uvicorn), type-safe
- **Alternatives:** Flask (no async, no auto-docs), Django (too heavy for API-only), Express.js (different ecosystem)

### SQLAlchemy 2.0 (ORM)

- **Why:** Mapped column syntax (type-safe), relationship management, database-agnostic (SQLite dev → PostgreSQL prod), migration support
- **Alternatives:** Django ORM (tied to Django), Tortoise ORM (less mature), raw SQL (no abstraction)

### Pydantic v2

- **Why:** Request/response validation, serialization, type coercion, 5–50x faster than v1, `model_config` with `from_attributes`
- **Alternatives:** Marshmallow (slower, more verbose), dataclasses (no validation)

### SQLite (Development) / PostgreSQL (Production)

- **Why SQLite for dev:** Zero setup, single file, suitable for prototyping with 100K+ records
- **Why PostgreSQL for prod:** ACID compliance, concurrent connections, JSON support, partitioning, enterprise standard

---

## Machine Learning

### scikit-learn

- **Why:** Widely used ML library with GradientBoosting, IsolationForest, KMeans, StandardScaler
- **Used for:** Fraud detection (IsolationForest), claim outcome prediction (GradientBoostingClassifier), provider profiling (KMeans)
- **Alternatives:** TensorFlow/PyTorch (overkill for tabular data), XGBoost (external dependency)

### NumPy & Pandas

- **Why:** Fast numerical computation and data manipulation for feature extraction
- **Used for:** Feature arrays, data preprocessing, statistical calculations

---

## Frontend

### React 18

- **Why:** Component-based architecture, virtual DOM performance, large ecosystem, hooks API
- **Alternatives:** Vue.js (smaller ecosystem), Angular (heavier), Svelte (lower enterprise adoption)

### Vite 7

- **Why:** Typically 10–100x faster than Webpack, native ES modules, HMR, built-in proxy
- **Alternatives:** Webpack (slower), Create React App (deprecated), Parcel (less configurable)

### Tailwind CSS v4

- **Why:** Utility-first CSS, no separate custom CSS files, consistent design system, small bundle with purging
- **Alternatives:** Bootstrap (opinionated components), Material UI (heavy), styled-components (runtime cost)

### Recharts

- **Why:** React-native charting, declarative API, responsive containers, many chart types (Line, Bar, Pie, dual-axis)
- **Alternatives:** Chart.js (imperative), D3.js (low-level), Nivo (less flexible)

### Lucide React

- **Why:** Modern icon set, tree-shakeable, consistent style, 1000+ icons, lightweight
- **Alternatives:** Font Awesome (heavier), Material Icons (Google-specific), Heroicons (limited set)

### React Router v6

- **Why:** Standard React routing, nested routes, data loading support, type-safe usage
- **Alternatives:** Reach Router (merged into React Router), Next.js router (requires Next.js)

---

## Healthcare Domain

### RBRVS/RVU Tables

- **Why:** Industry-standard physician payment methodology, used by Medicare and most commercial payers

### MS-DRG Weights

- **Why:** Standard inpatient hospital payment system, maintained by CMS

### NCCI Edit Tables

- **Why:** CMS-mandated coding compliance, prevents fraud and improper billing

### ICD-10-CM / CPT Code Sets

- **Why:** Required by HIPAA for all health insurance transactions

---

## Testing

### pytest

- **Why:** Simple syntax, fixtures, parametrize, async support, large plugin ecosystem
- **Coverage:** 54+ tests for services, API endpoints, and integration
- **Alternatives:** unittest (verbose), nose2 (less maintained)

---

## Event Streaming

### Apache Kafka (KRaft mode)

- **Why:** Industry-standard distributed event streaming platform, decouples ingestion from processing, enables real-time analytics and audit streaming
- **Used for:** Claim lifecycle events, fraud alerts, SLA breach notifications, HIPAA audit trail, async claim ingestion
- **Alternatives:** RabbitMQ (less throughput for streaming), AWS SQS/SNS (cloud-locked), Redis Streams (less durable)
- **Note:** Optional dependency — the app runs perfectly without it. Enabled via `CAE_KAFKA_ENABLED=true`

### aiokafka

- **Why:** Async-native Python Kafka client — fits naturally with FastAPI's async lifespan and event loop
- **Alternatives:** confluent-kafka-python (C-based, sync-first), kafka-python (sync, less maintained)

### Docker Compose (Local Dev)

- **Why:** Single `docker compose up kafka` for a full KRaft-mode broker + Kafka UI. No Zookeeper required.
- **Image:** `confluentinc/cp-kafka:7.7.0` (Confluent Platform, KRaft mode)

---

## Infrastructure

### Uvicorn (ASGI Server)

- **Why:** High-performance async server, production-ready, hot reload for development

### Vite Dev Server with Proxy

- **Why:** Proxies `/api/*` to FastAPI backend, avoids CORS issues in development

---

## Summary Comparison Table

| Category     | Technology        | Primary Benefit                        | Key Alternative(s) Rejected |
|-------------|-------------------|----------------------------------------|-----------------------------|
| **Backend** | Python 3.11+      | ML ecosystem, type hints, rapid dev    | Java, Go, Node.js           |
| **API**     | FastAPI           | Async, OpenAPI, Pydantic, performance  | Flask, Django, Express.js   |
| **ORM**     | SQLAlchemy 2.0    | Type-safe, DB-agnostic, migrations     | Django ORM, Tortoise, raw SQL |
| **Validation** | Pydantic v2    | Fast validation, serialization, typing | Marshmallow, dataclasses   |
| **Database (Dev)** | SQLite       | Zero setup, single file                | In-memory, file storage     |
| **Database (Prod)** | PostgreSQL  | ACID, concurrency, JSON, partitioning  | MySQL, MongoDB             |
| **ML**      | scikit-learn      | Tabular data, fraud/outcome/clustering | TensorFlow, XGBoost        |
| **Numeric** | NumPy & Pandas    | Arrays, preprocessing, stats            | Polars, Vaex               |
| **Frontend**| React 18          | Components, ecosystem, hooks           | Vue, Angular, Svelte        |
| **Build**   | Vite 7            | Fast HMR, ES modules, proxy             | Webpack, CRA, Parcel       |
| **Styling** | Tailwind CSS v4   | Utility-first, purging, consistency    | Bootstrap, MUI, styled-components |
| **Charts**  | Recharts          | Declarative, React-native               | Chart.js, D3, Nivo         |
| **Icons**   | Lucide React      | Tree-shakeable, lightweight             | Font Awesome, Material Icons |
| **Routing** | React Router v6   | Nested routes, data loading             | Reach, Next.js router      |
| **Testing** | pytest            | Fixtures, parametrize, async            | unittest, nose2            |
| **ASGI**    | Uvicorn           | Async, production-ready, hot reload     | Hypercorn, Daphne          |
| **Streaming** | Apache Kafka (KRaft) | Event-driven, durable, high throughput | RabbitMQ, SQS, Redis Streams |
| **Kafka Client** | aiokafka     | Async-native, FastAPI-compatible        | confluent-kafka, kafka-python |
