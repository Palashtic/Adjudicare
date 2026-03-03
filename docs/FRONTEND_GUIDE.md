# Adjudicare — Frontend Guide

A modern React-based user interface for the Claims Adjudication Engine, providing real-time dashboards, explainable AI reasoning, claim management, analytics, and administration capabilities across 100K+ health insurance claims.

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Framework | React 18 |
| Build Tool | Vite 7 |
| Styling | Tailwind CSS v4 |
| Charts | Recharts |
| Icons | Lucide React |
| Routing | React Router v6 |
| ML Backend | GradientBoosting + Rule Engine |

## Quick Start

```bash
cd frontend
npm install
npm run dev
# Open http://localhost:3000
```

The frontend proxies all `/api/*` requests to the FastAPI backend at `http://localhost:8000`.

---

## Page-by-Page Walkthrough

### 1. Executive Dashboard (`/`)

![Dashboard](screenshots/01_dashboard.png)

The dashboard provides a comprehensive executive overview of the entire claims adjudication platform, designed for health plan executives, claims directors, and operations managers.

**KPI Cards (Top Row):**
- **Total Claims** — Total claims processed in the selected period, with approved count breakdown
- **Total Charged** — Aggregate billed charges with allowed amount comparison
- **Savings Rate** — Network discount percentage, plus overall plan savings rate
- **Avg Fraud Score** — Mean ML + heuristic fraud score across all claims

**KPI Cards (Second Row):**
- **First-Pass Rate** — Percentage of claims that auto-adjudicate without human intervention
- **Denial Rate** — Claims denied as percentage of total
- **Clean Claim Rate** — Claims submitted without data errors
- **Avg Turnaround** — Average time from submission to adjudication

**Charts:**

![Dashboard Bottom](screenshots/02_dashboard_bottom.png)

- **Claims by Status (Donut)** — Visual breakdown of approved vs. denied vs. pending claims
- **Financial Waterfall (Bar)** — Shows the financial flow: Charged → Discount → Allowed → Deductible → Copays → Coinsurance → Plan Paid
- **Utilization by Service Category (Dual-Axis Bar)** — Blue bars show claim line volume, green bars show dollar amounts

---

### 2. Claims Management (`/claims`)

![Claims List](screenshots/02_claims.png)

The claims page is the operational hub for claims adjusters and processors, providing a searchable claims listing, real-time adjudication, and **AI-powered explainable reasoning** for every claim.

**Claims Table:**
- **Claim ID** — Unique identifier (e.g., CLM-7325EA54FF17) in monospace blue font
- **Status** — Color-coded badge: green (approved), red (denied), amber (pending)
- **Member** — Member ID linked to the claim
- **Service Date** — Date of medical service
- **ICD-10** — Primary diagnosis code
- **Charged** — Billed amount from the provider
- **Paid** — Amount the plan paid (green text)
- **Fraud** — ML fraud score with color coding: green (<0.3), amber (0.3-0.5), red (>0.5)
- **AI Button** — Brain icon to trigger explainable AI reasoning for any claim

**Claim Submission Form:**
Clicking "Submit Claim" reveals an inline form where users can:
1. Enter member ID, provider NPI, service date, diagnosis codes
2. Specify CPT code, charge amount, quantity, and place of service
3. Click "Submit & Adjudicate" to run the full 10-step pipeline in real time

---

### 3. Explainable AI Reasoning (Modal Popup)

Clicking the **brain icon** on any claim row opens a **full-screen modal popup** with the Explainable AI Reasoning analysis. The modal overlays the page with a dark backdrop and provides complete transparency into WHY a claim should be approved or denied.

#### Header & Metrics

![AI Reasoning Modal](screenshots/12_reasoning_header.png)

**Popup Header:**
- **Blue gradient header** with "Explainable AI Reasoning" title and claim ID
- **Overall Score** (0-100) — Composite score combining rule evaluation (60%) and ML prediction (30%) minus fraud penalty (10%)
- **Risk Level Badge** — LOW (green), MODERATE (amber), HIGH (red), CRITICAL

**Decision Cards:**
- **Recommendation** — APPROVE, DENY, or REVIEW in large bold text with color coding
- **Confidence** — ML model prediction confidence percentage
- **Approval Probability** — ML-computed likelihood the claim should be approved
- **Denial Probability** — ML-computed likelihood the claim should be denied

**Model Performance Metrics** (with hover tooltips explaining each metric):
- **Model** — GradientBoostingClassifier trained on 4,000+ historical claims
- **R² Score** — Goodness-of-fit; how well the model explains outcome variance
- **Accuracy** — Correct predictions / total predictions (81.4%)
- **Precision** — True approvals / predicted approvals (82.3%)
- **Recall** — Found approvals / actual approvals (98.7%)
- **F1 Score** — Harmonic mean of precision and recall (89.7%)

#### Feature Importance

![Feature Explanations](screenshots/13_reasoning_features.png)

Each of the 10 input features is displayed with:
- **Color-coded direction bar** — Green = pushes toward approval, Red = pushes toward denial
- **Feature name + weight** — The input variable and its relative importance (as %)
- **Contribution score** — Signed numeric impact (e.g., +0.200, -0.150)
- **Plain-English explanation** — Human-readable description of the feature's impact:
  - "ML fraud score 0.0402 indicates low risk" (+0.200)
  - "Total charge $84,650.25 is elevated and increases scrutiny" (-0.150)
  - "In-network provider: higher allowed amount, lower member cost" (+0.120)

#### Rules, Factors & In-Popup Glossary

![Rules and Glossary](screenshots/14_reasoning_rules.png)

**Top Approval Factors / Denial Risk Factors:**
Side-by-side panels showing the strongest reasons for and against approval, with checkmark and X icons.

**Rule-by-Rule Evaluation:**
Each of 11 weighted adjudication rules is evaluated with:
- Green checkmark (passed) or red X (failed)
- Rule name, category tag (eligibility, clinical, financial, coding, fraud), and weight percentage
- Plain-English reason explaining the result

**In-Popup Glossary of Terms:**
Built directly into the reasoning popup for instant reference. Defines key terms: ICD-10, CPT, NPI, R² Score, and more — so users never have to leave the popup to understand the analysis.

**Similar Claims Analysis:**
Shows historical data for claims with the same diagnosis and similar charge amounts:
- Approval rate, average charged, average paid, average fraud score

---

### 4. Members (`/members`)

![Members](screenshots/08_members.png)

The members page provides a complete member roster with real-time eligibility verification capabilities.

**Members Table:**
- **Member ID** — Unique ID (MEM-00000001)
- **Name** — First and last name
- **DOB** — Date of birth
- **Gender** — M/F
- **Plan** — Plan assignment in a blue badge (PPO-GOLD-2026, HMO-SILVER-2026, HDHP-BRONZE-2026)
- **Effective** — Coverage start date
- **City** — City and state
- **Status** — Active (green) or Terminated (gray)

**Eligibility Check:**
Clicking any member row triggers a real-time eligibility check for a service date. The result panel shows:
- Eligible (green check) or Not Eligible (red X)
- Plan name and effective date
- Denial reason if not eligible

---

### 5. Providers (`/providers`)

![Providers List](screenshots/09_providers.png)

The providers page supports provider relations management and performance analysis.

**All Providers Tab:**
- **NPI** — 10-digit National Provider Identifier
- **Name** — Individual name or organization name
- **Specialty** — Medical specialty (Cardiology, Psychiatry, Family Medicine, etc.)
- **Type** — Provider type badge: physician, facility, lab
- **Network** — Network status: in_network (green), tier2, out_of_network (red)
- **Location** — City and state

**Leaderboard Tab:**
The leaderboard ranks providers by total payment volume, enabling identification of high-cost providers and potential fraud patterns with bar charts and ranked tables.

---

### 6. Analytics (`/analytics`)

![Claims Trends](screenshots/03_analytics_trends.png)

The analytics page provides deep insights across four analysis dimensions, accessible via tabbed navigation.

**Claims Trends Tab:**
- **Dual-line chart** with monthly data
- **Blue line** (left axis) — Claim volume per month
- **Green line** (right axis) — Claim cost per month
- Shows growth trends with seasonal patterns

**Denial Analysis Tab:**

![Denial Analysis](screenshots/04_analytics_denials.png)

The denial analysis provides a comprehensive breakdown of claim denial patterns with 9 categorized denial reasons:

- **Donut Chart** — Visual distribution of denial reasons with percentages
- **Horizontal Bar Chart** — Volume comparison across all denial categories
- **Detailed Table** showing for each denial reason:
  - **Count** — Number of denied claims
  - **% of Denials** — Percentage contribution
  - **Avg Amount** — Average charge amount for denied claims
  - **Distribution Bar** — Visual representation of relative volume

**Top Denial Reasons:**
1. Not medically necessary (24.7%)
2. Service not covered under plan (18.0%)
3. Prior authorization required but not obtained (15.0%)
4. Timely filing limit exceeded (12.1%)
5. Duplicate claim submission (9.9%)
6. Provider not in network (8.1%)
7. Invalid or missing diagnosis code (5.0%)
8. Exceeds benefit maximum (4.0%)
9. Coordination of benefits - other payer primary (3.3%)

**Additional Tabs:**
- **Utilization** — Horizontal bar chart showing total paid by service category
- **Plan Comparison** — Table comparing PPO Gold, HMO Silver, and HDHP Bronze plans

---

### 7. Search (`/search`)

![Search](screenshots/10_search.png)

A global search interface that queries across all entities in the platform simultaneously.

**Search Features:**
- **Full-width search bar** with placeholder text suggesting search types
- Search by: name, member ID, NPI, ICD-10 code, CPT code, claim ID
- Cross-entity results (members, claims, providers)

**Result Cards:**
Each result displays entity type, ID, display name, match field, and preview data.

---

### 8. Administration (`/admin`)

#### Users & Roles

![Admin Users](screenshots/05_admin_users.png)

The admin page provides comprehensive user management, work queue operations, and HIPAA-compliant audit logging.

**KPI Cards:**
- **Total Users** — Number of system users (8) with online count
- **Queue Items** — Total items in work queues (25) with in-progress count
- **Avg Accuracy** — Average adjuster accuracy rate (96.1%)
- **Audit Events** — Audit trail events in the last 7 days (54)

**Users & Roles Tab:**
Complete user management with role-based access control:
- **Username** — Login identifier
- **Full Name** — User's display name
- **Role** — Color-coded role badges:
  - **Admin** (red) — Full system access, $100K claim authority
  - **Supervisor** (purple) — Team oversight, $50K authority
  - **Adjuster** (blue) — Claims processing, $25K authority
  - **Analyst** (green) — Analytics and reporting
  - **Auditor** (amber) — Compliance and audit access
  - **Member Services** (cyan) — Member-facing operations
- **Department** — Organizational department (Operations, Claims, Analytics, Compliance)
- **Authority Limit** — Maximum claim dollar amount the user can approve
- **Accuracy** — Historical accuracy rate with color coding (green >95%, amber >90%, red <90%)
- **Claims Done** — Total claims processed by this user
- **Status** — Real-time online/offline indicator with green/gray dot

#### Work Queue

![Work Queue](screenshots/06_admin_queue.png)

**Work Queue Tab:**
Items requiring human review with priority-based routing:
- **Claim ID** — Linked claim identifier
- **Type** — Color-coded queue type badges:
  - **fraud_review** (red) — Flagged for fraud investigation
  - **pend_review** (amber) — Pending additional review
  - **appeal** (blue) — Member appeal filed
  - **qa_sample** (green) — Quality assurance sampling
- **Priority** — P1-P8 with color coding (red for P1-P2, amber for P3-P5, gray for P6+)
- **Status** — queued, assigned, in_progress, completed
- **Assigned** — User currently handling the item

#### Audit Log

![Audit Log](screenshots/07_admin_audit.png)

**Audit Log Tab:**
HIPAA-compliant audit trail with color-coded event types:
- **claim_action** (blue) — Claim view, approve, deny actions
- **phi_access** (red) — Protected Health Information access events
- **login/logout** (green/gray) — Authentication events
- **config_change** (amber) — System configuration modifications

Each entry includes timestamp, actor, action, resource type/ID, and description.

---

### 9. Glossary (`/glossary`)

![Glossary](screenshots/15_glossary.png)

A comprehensive, searchable reference of 27 healthcare and ML terms used throughout the application.

**Features:**
- **Search bar** — Full-text search across term names, full names, and descriptions
- **Category filters** — Filter by: AI/ML, Benefits, Clinical, Coding, Compliance, Documents, Financial, Operations, Pricing, Provider, Standards
- **Detailed term cards** — Each card includes:
  - **Term** in bold indigo
  - **Category badge** — Color-coded pill
  - **Full name** in italics
  - **Extended description** — Multi-paragraph explanation with real-world examples

**AI/ML Terms Filter:**

![AI/ML Glossary](screenshots/16_glossary_aiml.png)

The AI/ML category includes detailed explanations of:
- **Fraud Score** — How the 0.0-1.0 anomaly score is computed (60% heuristic + 40% Isolation Forest)
- **R² Score** — What coefficient of determination means and how to interpret it
- **GradientBoosting** — How the ensemble ML algorithm works (sequential decision trees)
- **Accuracy, Precision, Recall, F1 Score** — What each metric means with formulas and examples

**Healthcare Terms Include:**
- **ICD-10** — 70,000+ diagnosis codes, how they affect claim processing
- **CPT** — Procedure codes, how they determine pricing
- **NPI** — 10-digit provider identifiers
- **RBRVS/DRG/UCR** — Three different pricing methodologies explained
- **Deductible, Copay, Coinsurance, OOP Max** — Member cost-sharing mechanics
- **NCCI, COB, Prior Auth** — Compliance and operational rules
- **HIPAA, PHI** — Privacy and security requirements
- **EDI 837, ERA/835** — Electronic transaction standards

---

## Architecture

```
frontend/
├── index.html              # Entry HTML with Inter font
├── vite.config.js           # Vite + Tailwind + API proxy
├── package.json
└── src/
    ├── main.jsx             # React entry point
    ├── App.jsx              # Router with 7 routes
    ├── index.css            # Tailwind + custom theme
    ├── services/
    │   └── api.js           # API client (25+ endpoints)
    ├── components/
    │   ├── Layout.jsx       # Sidebar + content layout
    │   ├── KPICard.jsx      # Metric card with icon + trend
    │   ├── StatusBadge.jsx  # Color-coded status pills
    │   ├── DataTable.jsx    # Reusable sortable table
    │   ├── PageHeader.jsx   # Page title + actions
    │   ├── ReasoningModal.jsx # AI reasoning modal popup with glossary
    │   └── ReasoningPanel.jsx # Legacy inline reasoning (deprecated)
    └── pages/
        ├── Dashboard.jsx    # Executive KPIs + 3 charts
        ├── Claims.jsx       # Claims list + submission + AI reasoning popup
        ├── Members.jsx      # Members + eligibility check
        ├── Providers.jsx    # Provider list + leaderboard
        ├── Analytics.jsx    # 4-tab analytics suite
        ├── SearchPage.jsx   # Global search
        ├── Admin.jsx        # Users/roles + queue + audit log
        └── Glossary.jsx     # 27-term searchable glossary
```

## Design System

- **Color palette**: Blue primary (#2563eb), Emerald success (#10b981), Red danger (#ef4444), Amber warning (#f59e0b), Indigo AI (#4f46e5)
- **Typography**: Inter font family, weight 400-800
- **Components**: White cards with subtle borders, rounded corners (xl), hover shadows
- **Status badges**: Ring-inset colored pills for all statuses (approved, denied, pending, active, etc.)
- **Role badges**: Color-coded per role (admin=red, supervisor=purple, adjuster=blue, analyst=green, auditor=amber, member_services=cyan)
- **Tables**: Striped hover rows, uppercase header labels, monospace for IDs/codes
- **Charts**: Recharts with consistent color palette, grid lines, tooltips, legends
- **Sidebar**: Dark navy (#0f172a) with blue active state, green system health indicator
- **AI Panel**: Gradient header (indigo-to-blue), feature importance bars, rule evaluation cards
