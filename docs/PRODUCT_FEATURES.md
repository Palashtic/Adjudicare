# Claims Adjudication Engine — Complete Product Feature Catalog

> **Goal:** Build the gold-standard, next-generation claims adjudication platform that replaces legacy mainframe systems (Facets, QNXT, AMISYS) with a real-time, AI-native, cloud-first engine.

---

## 1. DATA ENGINEERING (DE) — The Engine Room

### 1.1 Ingestion & Interoperability

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DE-001 | **EDI 837 Parser (Professional/Institutional/Dental)** | Parse ANSI X12 837P, 837I, 837D transaction sets into structured claim objects with segment-level validation | P0 |
| DE-002 | **FHIR R4 API Gateway** | RESTful FHIR endpoints for `Claim`, `ExplanationOfBenefit`, `Coverage`, `Patient`, `Practitioner` resources with SMART-on-FHIR auth | P0 |
| DE-003 | **HL7 v2 Message Listener** | ADT (A01-A08), DFT (P03), and BAR (P01/P02) message ingestion over MLLP/TCP | P1 |
| DE-004 | **NCPDP D.0 Pharmacy Claims** | Ingest pharmacy claims via NCPDP Telecommunication Standard for PBM integration | P1 |
| DE-005 | **OCR-as-a-Service** | Azure Document Intelligence / AWS Textract pipeline for scanned paper claims (CMS-1500, UB-04 forms) with confidence scoring | P2 |
| DE-006 | **Bulk File Drop (CSV/Excel/Flat)** | SFTP + S3 bucket monitors for batch file ingestion with schema autodetection | P1 |
| DE-007 | **Real-time Streaming Ingestion** | Kafka/Pulsar topic consumers for real-time claim event streams from clearinghouses | P1 |
| DE-008 | **Clearinghouse Integration** | Pre-built connectors for Change Healthcare, Availity, Trizetto, Waystar | P1 |
| DE-009 | **Attachment Handling** | Ingest claim attachments (X-rays, lab reports, clinical notes) via X12 275 or Direct Secure Messaging | P2 |
| DE-010 | **Duplicate Submission Detection at Ingestion** | Hash-based deduplication at the gateway before claims enter the pipeline | P0 |

### 1.2 Data Quality & Governance

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DE-011 | **Schema Registry** | Centralized schema definitions (Avro/Protobuf) for all claim message types with backward compatibility enforcement | P1 |
| DE-012 | **Data Quality Framework** | Great Expectations / Deequ-style validation rules: null checks, range checks, referential integrity, format validation | P0 |
| DE-013 | **Dead Letter Queue (DLQ)** | Unparseable or invalid claims routed to a DLQ with error classification, retry logic, and manual review UI | P0 |
| DE-014 | **Data Lineage Tracking** | End-to-end lineage from raw ingestion → transformation → adjudication → payment using OpenLineage/Apache Atlas | P1 |
| DE-015 | **Master Data Management (MDM)** | Canonical "golden record" for Members, Providers, Plans, Employers with merge/unmerge capabilities | P0 |
| DE-016 | **Entity Resolution Engine** | Probabilistic matching (Splink/Zingg) to resolve member/provider identity across typos, name changes, address variations, SSN mismatches | P0 |
| DE-017 | **Reference Data Service** | Centralized management of ICD-10-CM, CPT/HCPCS, NDC, Revenue Codes, Place of Service, Taxonomy codes with effective-date versioning | P0 |
| DE-018 | **Code Crosswalking** | ICD-9 → ICD-10 mapping, CPT → HCPCS bridging, NDC → GPI therapeutic classification | P1 |
| DE-019 | **Change Data Capture (CDC)** | Debezium-style CDC from source systems to keep eligibility, provider, and plan data in sync in real-time | P1 |
| DE-020 | **Idempotency Framework** | Every pipeline step tagged with idempotency keys; re-processing the same claim produces identical results | P0 |

### 1.3 Infrastructure & Reliability

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DE-021 | **Event Sourcing** | Full event log of every state transition for every claim (immutable append-only) | P0 |
| DE-022 | **CQRS (Command Query Responsibility Segregation)** | Separate write (processing) and read (reporting/UI) models for performance isolation | P1 |
| DE-023 | **Circuit Breakers** | Hystrix/Resilience4j-style circuit breakers on all external service calls (eligibility lookups, pricer, pharmacy) | P0 |
| DE-024 | **Rate Limiting & Throttling** | Per-client, per-endpoint rate limiting to prevent API abuse and protect downstream services | P0 |
| DE-025 | **Distributed Caching** | Redis/Memcached layer for hot data: member eligibility, plan configurations, fee schedules, provider network status | P1 |
| DE-026 | **Saga Orchestrator** | Long-running transaction management with compensation (rollback) for multi-step adjudication failures | P1 |
| DE-027 | **Job Scheduler** | Airflow/Dagster scheduler for batch processing: nightly eligibility refresh, accumulator reconciliation, payment runs | P1 |
| DE-028 | **Observability Stack** | OpenTelemetry traces + Prometheus metrics + structured JSON logging (ELK/Loki) with claim-level correlation IDs | P0 |
| DE-029 | **Feature Flags** | LaunchDarkly/Unleash-style feature flags for gradual rollout of new rules, models, and UI features | P1 |
| DE-030 | **Multi-Region Failover** | Active-passive or active-active database replication across regions with <15min RTO | P1 |

---

## 2. BACKEND (BE) — Core Adjudication Engine

### 2.1 Claims Processing Pipeline

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-001 | **Multi-Step Processing Pipeline** | Orchestrated pipeline: Intake → Validation → Eligibility → Pricing → Benefit Calculation → Fraud Check → Adjudication → Payment → EOB | P0 |
| BE-002 | **Real-Time Adjudication** | Sub-second adjudication for clean claims (target: <500ms p95 for auto-adjudicable claims) | P0 |
| BE-003 | **Batch Adjudication** | Process 100K+ claims/hour in batch mode for nightly processing runs | P1 |
| BE-004 | **Claim Status Machine** | Formal state machine with defined transitions: Submitted → Accepted → Pended → Adjudicated → Approved/Denied → Paid/Appealed | P0 |
| BE-005 | **Re-Adjudication Engine** | Ability to re-process claims when rules change, retroactive eligibility updates, or contract amendments occur | P0 |
| BE-006 | **Void & Replace** | Full void/replace workflow: void original payment, re-adjudicate, issue corrected payment or recovery | P0 |
| BE-007 | **Adjustment Processing** | Handle claim adjustments (frequency codes 7/8) with automatic reversal of original and re-processing | P0 |

### 2.2 Eligibility & Coverage

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-008 | **Real-Time Eligibility (270/271)** | X12 270 inquiry → 271 response for instant member eligibility verification | P0 |
| BE-009 | **Retroactive Eligibility Changes** | Handle backdated enrollment, termination, and plan changes; trigger re-adjudication of affected claims | P0 |
| BE-010 | **COBRA Management** | Track COBRA continuation coverage with premium payment verification | P1 |
| BE-011 | **Dependent Aging-Out** | Auto-terminate dependents at age 26 (ACA) with configurable state-specific extensions | P1 |
| BE-012 | **Coordination of Benefits (COB)** | Primary/secondary/tertiary payer determination using birthday rule, gender rule, active/inactive rule, dependent child order | P0 |
| BE-013 | **Subrogation Detection** | Identify claims potentially caused by third parties (auto accidents, workers' comp, liability) and flag for recovery | P1 |
| BE-014 | **Workers' Comp Screening** | ICD-10 + Place of Service heuristics to detect potential workers' comp claims for COB routing | P1 |
| BE-015 | **Medicare Secondary Payer (MSP)** | Determine if Medicare is primary or secondary based on employer size, disability status, ESRD | P1 |
| BE-016 | **Waiting Period Management** | Enforce plan-specific waiting periods for new enrollees (30/60/90 days) with service-category granularity | P1 |
| BE-017 | **Pre-Existing Condition Logic** | Historical lookback for pre-existing condition exclusions (grandfathered plans) | P2 |

### 2.3 Pricing & Payment

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-018 | **Fee Schedule Management** | CRUD for provider-contracted fee schedules with effective date ranges and modifier-level pricing | P0 |
| BE-019 | **NCCI Edit Engine** | National Correct Coding Initiative edits: Column 1/Column 2 code pair validation, Medically Unlikely Edits (MUEs), PTP edits | P0 |
| BE-020 | **DRG Pricer** | MS-DRG and APR-DRG grouper for inpatient institutional claims using CMS weights and hospital-specific rates | P1 |
| BE-021 | **APC/OPPS Pricer** | Ambulatory Payment Classification for outpatient hospital claims | P1 |
| BE-022 | **ASC Fee Schedule** | Ambulatory Surgical Center payment rates per CMS ASC payment system | P1 |
| BE-023 | **RBRVS/MPFS Calculator** | Resource-Based Relative Value Scale using Medicare Physician Fee Schedule with geographic locality adjustments | P0 |
| BE-024 | **Reference-Based Pricing** | Price claims at % of Medicare rates (e.g., 150% of Medicare) for self-funded employer plans | P1 |
| BE-025 | **UCR (Usual, Customary, Reasonable)** | Fair Health / PHCS-based percentile pricing for out-of-network claims | P1 |
| BE-026 | **Pharmacy Pricing (AWP/WAC/MAC)** | Average Wholesale Price, Wholesale Acquisition Cost, Maximum Allowable Cost pricing with dispensing fee | P1 |
| BE-027 | **Capitation Management** | Per-member-per-month (PMPM) capitation tracking, claim encounter processing under cap, and cap vs. FFS reconciliation | P2 |
| BE-028 | **Bundled Payment Logic** | Episode-based bundled payments (CJR, BPCI) with gainsharing/risk-sharing calculations | P2 |
| BE-029 | **Value-Based Contract Engine** | Quality-adjusted payments, shared savings/risk corridors, P4P bonus calculations | P2 |
| BE-030 | **Stop-Loss / Reinsurance** | Track individual and aggregate stop-loss thresholds for self-funded plans; auto-generate reinsurance claims | P1 |
| BE-031 | **Check/EFT Generation** | Generate provider payment files: 835 ERA, EFT via ACH, check print files with remittance detail | P0 |
| BE-032 | **Payment Aggregation** | Combine multiple claim payments to the same provider into a single check/EFT with itemized remittance | P0 |
| BE-033 | **Withhold & Incentive Management** | Track contractual withholds (e.g., 10% quality withhold) and release based on performance metrics | P2 |

### 2.4 Business Rules Engine

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-034 | **Temporal/Versioned Rule Engine** | Run claims against rules active on the date-of-service, not today; full rule version history | P0 |
| BE-035 | **Hot-Swappable Rules** | Deploy rule changes without application restart; takes effect on next claim processed | P0 |
| BE-036 | **Rule Priority & Conflict Resolution** | Weighted rule ordering; when rules conflict, highest-priority wins with explanation | P0 |
| BE-037 | **Age/Gender Edits** | Procedure-appropriate-for-age/gender validation (e.g., prostate exam denied for female member) | P0 |
| BE-038 | **Frequency Limitations** | Service frequency limits: per-day, per-week, per-month, per-year, per-lifetime (e.g., 1 colonoscopy per 10 years) | P0 |
| BE-039 | **Modifier Logic** | Full modifier processing: -25 (separate E&M), -59 (distinct procedure), -76 (repeat), -TC (technical component), -26 (professional) | P0 |
| BE-040 | **Place of Service Validation** | Procedure must be valid for the billed place of service | P0 |
| BE-041 | **Authorization Management** | Prior auth request → review → approve/deny → attach to claim; expiration tracking | P0 |
| BE-042 | **Referral Tracking** | Referral creation, usage tracking, and enforcement for HMO plans | P1 |
| BE-043 | **Medical Policy Engine** | LCD (Local Coverage Determination) and NCD (National Coverage Determination) enforcement with ICD-10 crosswalks | P1 |
| BE-044 | **Clinical Editing** | Procedure-to-diagnosis validation: is this CPT code clinically appropriate for this ICD-10? | P1 |
| BE-045 | **Global Period Management** | Track surgical global periods (0/10/90-day); deny E&M during global period unless modifier -24/-25 | P1 |

### 2.5 Accumulator & Benefit Administration

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-046 | **Individual & Family Accumulators** | Track deductible, OOP max, copay, coinsurance at individual and family levels simultaneously | P0 |
| BE-047 | **Embedded Deductible Logic** | When individual deductible is met within a family plan, that individual no longer contributes to family deductible | P0 |
| BE-048 | **Multi-Tier Accumulators** | Separate accumulators for in-network, out-of-network, Tier 1, Tier 2, Tier 3 | P0 |
| BE-049 | **Cross-Accumulation** | OON spend counting toward combined OOP max per ACA requirements | P0 |
| BE-050 | **Annual Accumulator Reset** | Automatic reset at plan-year boundary with configurable rollover rules | P0 |
| BE-051 | **Mid-Year Plan Change** | Carry over or prorate accumulators when member switches plans mid-year | P1 |
| BE-052 | **Lifetime Maximum Tracking** | Track lifetime spend against plan lifetime limits (grandfathered plans / specific benefit categories) | P1 |
| BE-053 | **Visit/Service Count Accumulators** | Track counts: 20 PT visits/year, 30 mental health sessions, 2 hearing aids per 3 years | P0 |
| BE-054 | **Real-Time Accumulator Query** | API endpoint returning current YTD accumulator state for any member in <100ms | P0 |

### 2.6 Outbound Transactions & Notifications

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-055 | **835 Remittance Advice Generation** | Generate X12 835 Electronic Remittance Advice with claim-level and line-level detail | P0 |
| BE-056 | **277 Claim Status Response** | Generate X12 277 responses (acknowledgments and status updates) | P0 |
| BE-057 | **EOB Generation (PDF/HTML/FHIR)** | Explanation of Benefits in multiple formats: printable PDF, responsive HTML, FHIR ExplanationOfBenefit resource | P0 |
| BE-058 | **Member Notifications** | Push/email/SMS notifications for: claim received, claim processed, payment issued, denial with appeal rights | P1 |
| BE-059 | **Provider Notifications** | Automated notifications for: payment posted, denial with reason, request for additional info | P1 |
| BE-060 | **Webhook Event System** | Publish claim lifecycle events to registered webhook endpoints for external system integration | P1 |
| BE-061 | **CMS/State Regulatory Reporting** | Automated report generation: MLR filing, URRT, risk corridor, risk adjustment, Essential Health Benefits | P1 |

### 2.7 Appeals & Grievances

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| BE-062 | **First-Level Appeal Workflow** | Member/provider can appeal a denial; routed to different adjuster than original; SLA tracking | P0 |
| BE-063 | **Second-Level / External Review** | Escalation to IRO (Independent Review Organization) with document packaging | P1 |
| BE-064 | **Appeal Overturn Processing** | When appeal is upheld, auto-reverse denial, re-adjudicate, and issue payment | P0 |
| BE-065 | **Grievance Management** | Track non-claim grievances (service quality, access) with categorization and resolution tracking | P1 |
| BE-066 | **Appeal Analytics** | Track overturn rates by denial reason, provider, adjuster, plan — feed back into rule tuning | P1 |

---

## 3. DATA SCIENCE (DS) & ANALYTICS — From Rules to Intelligence

### 3.1 Fraud, Waste & Abuse (FWA)

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DS-001 | **Pre-Payment Fraud Scoring** | Real-time fraud score (0–1.0) computed before payment; high-risk claims auto-pended | P0 |
| DS-002 | **Isolation Forest Anomaly Detection** | Unsupervised anomaly detection on claim features: charge amount, frequency, provider patterns | P0 |
| DS-003 | **Upcoding / DRG Creep Detection** | Compare submitted E&M level / DRG against diagnosis complexity; flag systematic upcoding by provider | P0 |
| DS-004 | **Unbundling Detection** | Identify claims where bundled procedures are billed separately to inflate reimbursement | P0 |
| DS-005 | **Phantom Billing Detection** | Flag services billed for deceased members, impossible service dates, or services the provider isn't credentialed to perform | P0 |
| DS-006 | **Provider Collusion Network** | Graph neural network analysis on referral patterns to detect kickback rings and referral loops | P1 |
| DS-007 | **Knowledge Graph (Neo4j/Neptune)** | Map Provider → Group Practice → Referring Physician → Facility relationships; identify suspicious clusters | P1 |
| DS-008 | **Prescription Fraud (Doctor Shopping)** | Cross-reference opioid/controlled substance Rx across providers for the same member | P1 |
| DS-009 | **Synthetic Identity Detection** | ML model to detect fake member identities using enrollment pattern analysis | P2 |
| DS-010 | **SIU Case Management** | Special Investigations Unit workflow: flag → investigate → refer → recover; with evidence packaging | P1 |
| DS-011 | **Post-Payment Recovery Scoring** | Prioritize overpayment recovery by likelihood of success and amount | P2 |
| DS-012 | **Geographic Impossibility** | Flag claims where member location and provider location are >X miles apart on the same service date | P1 |
| DS-013 | **Temporal Impossibility** | Flag multiple claims for the same member at different locations within impossible time windows | P1 |

### 3.2 Predictive & Prescriptive Models

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DS-014 | **Auto-Adjudication Confidence Scorer** | ML model: 0–100 confidence. >95 = auto-pay, <20 = auto-deny, middle = pend for human review | P0 |
| DS-015 | **Denial Prediction** | Predict likelihood of denial at submission to give providers/members early warning | P1 |
| DS-016 | **Appeal Success Prediction** | Predict probability that an appeal will be overturned; prioritize adjuster review accordingly | P1 |
| DS-017 | **Claim Cost Prediction** | Predict total allowed amount before pricing; flag claims with expected cost >2σ from prediction | P1 |
| DS-018 | **Member Churn Predictor** | Identify members likely to disenroll based on claim experience (high denials, slow payments, high OOP) | P1 |
| DS-019 | **Readmission Prediction** | Flag recently discharged members at high risk of 30-day readmission for care management outreach | P2 |
| DS-020 | **IBNR (Incurred But Not Reported) Estimation** | Actuarial model estimating outstanding claim liability from services rendered but not yet submitted | P1 |
| DS-021 | **Reserve Estimation** | Predict final payout for pended/in-process claims for financial reserving | P1 |
| DS-022 | **Trend Analysis & Forecasting** | Time-series forecasting of claim volume, cost per claim, utilization rates with seasonal decomposition | P1 |

### 3.3 Provider Intelligence

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DS-023 | **Provider Profiling & Tiering** | Cluster providers by clean claim rate, cost efficiency, quality scores; assign tiers for differential reimbursement | P0 |
| DS-024 | **Provider Scorecards** | Per-provider analytics: avg charge, avg allowed, denial rate, fraud score, utilization patterns, quality metrics | P0 |
| DS-025 | **Network Leakage Detection** | Identify members consistently using out-of-network providers; recommend network alternatives | P1 |
| DS-026 | **Provider Network Optimization** | Geospatial + utilization analysis to identify network adequacy gaps and optimal provider recruitment targets | P2 |
| DS-027 | **Outlier Provider Detection** | Statistical outlier analysis: providers billing significantly above peers for same specialty/geography | P1 |
| DS-028 | **Peer Comparison Engine** | Compare any provider's patterns against specialty/geography cohort with percentile rankings | P1 |

### 3.4 Clinical Intelligence

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DS-029 | **NLP for Clinical Notes** | Clinical-BERT / Med-PaLM extraction of medical necessity evidence from unstructured documents | P1 |
| DS-030 | **Care Gap Identification** | Identify members missing recommended preventive services (HEDIS measures) based on claims history | P1 |
| DS-031 | **Risk Stratification (HCC)** | CMS-HCC risk adjustment coding: identify suspected conditions, calculate RAF scores, flag documentation gaps | P0 |
| DS-032 | **Comorbidity Index** | Calculate Charlson/Elixhauser comorbidity scores from claims data for population health segmentation | P1 |
| DS-033 | **Episode Grouper** | Group related claims into clinical episodes (e.g., all claims related to a knee replacement from referral → rehab) | P1 |
| DS-034 | **SDOH Integration** | Overlay Social Determinants of Health data (census, ADI) onto member records for risk adjustment | P2 |
| DS-035 | **Generic Substitution Recommendations** | Flag brand-name pharmacy claims where therapeutically equivalent generics exist; calculate savings | P1 |
| DS-036 | **Step Therapy Compliance** | Verify member has tried lower-cost therapies before approving expensive biologics/specialty drugs | P1 |

### 3.5 ML Infrastructure

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| DS-037 | **Model Registry** | MLflow/Weights&Biases registry for versioned model artifacts, hyperparameters, and performance metrics | P1 |
| DS-038 | **Feature Store** | Centralized feature engineering: member-level, provider-level, and claim-level features reusable across models | P1 |
| DS-039 | **Model Monitoring & Drift Detection** | Track prediction accuracy over time; alert when input distribution shifts or model performance degrades | P1 |
| DS-040 | **A/B Testing for Models** | Shadow mode deployment: run new model alongside production, compare results before promoting | P1 |
| DS-041 | **Explainability (SHAP/LIME)** | Every fraud score and auto-adjudication decision accompanied by feature-importance explanations | P0 |

---

## 4. FRONTEND (FE) & UI/UX — Information Density Without Overwhelm

### 4.1 Claims Workbench

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| FE-001 | **Claim Timeline View** | Vertical visual track: Ingested → Validated → Priced → Adjudicated → Paid/Denied with timestamps and actors | P0 |
| FE-002 | **Side-by-Side Comparison** | "Submitted" vs "Adjudicated" diff view: charged vs allowed amounts, original codes vs edited codes | P0 |
| FE-003 | **Claim Detail Deep Dive** | Single-page view: header, lines, diagnosis codes, rendering/billing provider, attachments, audit trail, fraud indicators, EOB | P0 |
| FE-004 | **Inline Attachment Viewer** | View PDFs, X-rays, clinical notes inline without downloading; annotation tools for reviewers | P1 |
| FE-005 | **Claim Notes & Comments** | Threaded comments on claims; tag other users; timestamp and author tracking | P0 |
| FE-006 | **Bulk Actions** | Select multiple claims → bulk approve, bulk deny with reason, bulk reassign, bulk export | P0 |
| FE-007 | **Split-Screen Adjudication** | View claim details on left, member/provider/plan info on right; adjustable panels | P1 |
| FE-008 | **Code Lookup Tooltips** | Hover over any ICD-10, CPT, Revenue, or Modifier code to see description, avg cost, common pairings | P0 |
| FE-009 | **Copy-Claim for Correction** | One-click copy a denied claim to create a corrected resubmission with pre-filled data | P1 |

### 4.2 Search & Navigation

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| FE-010 | **Global Omnisearch** | Elasticsearch-powered search: type a Member Name, NPI, Claim ID, SSN last-4, Group #, and get instant results across all entities | P0 |
| FE-011 | **Advanced Filter Builder** | Build complex queries visually: "Claims WHERE status=denied AND amount>$5000 AND provider_specialty=cardiology AND date BETWEEN..." | P0 |
| FE-012 | **Saved Searches & Views** | Save filter combinations as named views; share with team | P1 |
| FE-013 | **Recent Items & Favorites** | Quick access to recently viewed claims, pinned members, bookmarked providers | P1 |
| FE-014 | **Keyboard Navigation** | Vim-style shortcuts: `j/k` to navigate claims list, `Enter` to open, `d` to deny, `a` to approve, `n` for notes | P2 |
| FE-015 | **Breadcrumb Trail** | Clear breadcrumbs: Home → Claims → CLM-12345 → Line 3 → Appeal | P0 |

### 4.3 Member & Provider Views

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| FE-016 | **Member 360 Profile** | Single view: demographics, coverage history, accumulators (with progress bars), claim history, authorizations, care gaps, risk score | P0 |
| FE-017 | **Family View** | View all family members on the same plan with combined family accumulators | P1 |
| FE-018 | **Provider 360 Profile** | Single view: demographics, specialties, network status, contracts, claim volume, clean claim rate, fraud score, peer ranking | P0 |
| FE-019 | **Provider Network Map** | Interactive geographic map showing provider locations, network status, drive-time radius for network adequacy | P1 |
| FE-020 | **Accumulator Dashboard** | Real-time progress bars for deductible, OOP max (individual + family, in-network + OON) with claim-level drill-down | P0 |
| FE-021 | **Coverage Timeline** | Visual timeline of member's coverage: enrollment, plan changes, COBRA, termination, reinstatement | P1 |

### 4.4 Portals

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| FE-022 | **Member Self-Service Portal** | Members can: view claims, check EOBs, see accumulators, submit appeals, find in-network providers, estimate costs | P1 |
| FE-023 | **Provider Portal** | Providers can: submit claims, check claim status, view remittances, submit prior auths, update demographics | P1 |
| FE-024 | **Employer/Group Portal** | Employer HR can: manage enrollment, view group-level reports, download invoices, run utilization reports | P2 |
| FE-025 | **Broker Portal** | Brokers can: view client portfolio, compare plan performance, access commission reports | P2 |

### 4.5 Configuration & Admin UI

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| FE-026 | **Visual Rule Builder** | Drag-and-drop rule creation: IF [condition] AND [condition] THEN [action] with live preview | P0 |
| FE-027 | **Plan Builder Wizard** | Step-by-step plan configuration: deductibles → copays → coinsurance → OOP max → covered services → exclusions | P1 |
| FE-028 | **Fee Schedule Editor** | Spreadsheet-like UI for editing fee schedules with bulk import/export, effective dates, and modifier-level overrides | P1 |
| FE-029 | **"What-If" Simulator** | Sandbox for testing rule/plan changes: "What happens if we increase the deductible by $100?" → run against historical claims → show financial impact | P1 |
| FE-030 | **Workflow Designer** | Visual workflow editor: define claim routing rules, escalation paths, auto-assignment logic | P2 |
| FE-031 | **Notification Template Editor** | WYSIWYG editor for EOB templates, email templates, letter templates with merge fields | P2 |

### 4.6 UX Polish

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| FE-032 | **Dark Mode** | Full dark theme with automatic system preference detection | P2 |
| FE-033 | **Responsive Design** | Fully usable on tablet for field adjusters and mobile for quick lookups | P1 |
| FE-034 | **Accessibility (WCAG 2.1 AA)** | Screen reader support, keyboard-only navigation, color contrast compliance, focus indicators | P0 |
| FE-035 | **Multi-Language (i18n)** | English, Spanish, Chinese, Vietnamese, Korean (top non-English languages for US health insurance) | P2 |
| FE-036 | **Contextual Help** | `?` icon tooltips on every field explaining what it means in plain English | P1 |
| FE-037 | **Guided Onboarding** | Interactive product tour for new adjusters with practice claims | P2 |
| FE-038 | **Real-Time Updates (WebSocket)** | Live updates when claim status changes, new assignments arrive, or SLAs approach deadline | P1 |
| FE-039 | **Undo/Redo** | Undo last action with Ctrl+Z (e.g., accidental denial can be undone within 30 seconds) | P2 |
| FE-040 | **Command Palette** | Ctrl+K to open a command palette (like VS Code): navigate anywhere, run any action | P2 |

---

## 5. GRAPHS, CHARTS, TABLES & STATS — The Command Center

### 5.1 Executive Dashboard

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| ST-001 | **MLR (Medical Loss Ratio) Tracker** | Real-time MLR calculation: claims paid / premiums earned; trend line with 80% ACA threshold indicator | P0 |
| ST-002 | **Total Charged vs Allowed vs Paid** | Three-line trend chart showing the "spread" — the gap between provider charges, negotiated allowed amounts, and actual plan payments | P0 |
| ST-003 | **PMPM (Per Member Per Month) Trend** | Track cost PMPM over time by plan, by group, by service category | P0 |
| ST-004 | **Claim Volume Sparklines** | Mini trend charts on every dashboard card: claims/day, claims/week, by type | P0 |
| ST-005 | **Financial Waterfall Chart** | Stacked waterfall: Total Charges → Network Discount → Deductible → Copay → Coinsurance → Plan Paid | P1 |
| ST-006 | **YoY/MoM Comparison** | Toggle any metric to see year-over-year or month-over-month delta with % change | P0 |

### 5.2 Operational KPIs

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| ST-007 | **First-Pass Rate (FPR)** | % of claims auto-adjudicated without human touch; trend over time; breakdown by claim type | P0 |
| ST-008 | **Turnaround Time (TAT)** | Average/median/p95 time from submission to payment; by claim type, by payer, by adjuster | P0 |
| ST-009 | **Pend Rate** | % of claims requiring human review; breakdown by pend reason | P0 |
| ST-010 | **Denial Rate** | % of claims denied; trend over time; by denial reason, by plan, by provider | P0 |
| ST-011 | **Appeal Rate & Overturn Rate** | % of denials appealed; % of appeals overturned; which denial reasons have highest overturn rates | P0 |
| ST-012 | **Clean Claim Rate** | % of claims that pass all edits on first submission; by provider, by clearinghouse | P1 |
| ST-013 | **Adjuster Productivity** | Claims processed per adjuster per day; average handle time; accuracy rate (re-adjudication rate) | P1 |

### 5.3 Visualizations

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| ST-014 | **Denial Reasons Treemap** | Hierarchical treemap: top-level categories (Eligibility, Clinical, Administrative) → specific reasons → drill into claims | P0 |
| ST-015 | **Sankey Diagram (Money Flow)** | Premiums → Claims → Plan Paid / Member Responsibility / Provider Write-Off / Fraud Recovery | P1 |
| ST-016 | **Geographic Heatmap** | Map of claim volume/cost by ZIP code, county, state; overlay with provider density | P1 |
| ST-017 | **Provider Scatter Plot** | X: claim volume, Y: avg cost per claim, color: fraud score, size: denial rate — identify outlier providers instantly | P0 |
| ST-018 | **Claim Distribution Histogram** | Distribution of claim amounts with percentile markers (25th, 50th, 75th, 95th, 99th) | P1 |
| ST-019 | **Utilization Rate by Service Category** | Bar chart: E&M, Lab, Radiology, Surgery, ER, Rx — actual vs expected utilization | P1 |
| ST-020 | **Time-of-Day / Day-of-Week Patterns** | When are claims submitted? When are they processed? Identify bottlenecks | P2 |
| ST-021 | **Cohort Analysis Matrix** | Retention/cost matrix: X-axis = enrollment month, Y-axis = months since enrollment, color = avg PMPM | P2 |
| ST-022 | **Real-Time Processing Monitor** | Live stream showing claims being processed in real-time (like a flight tracker): claim ID, status, elapsed time | P2 |
| ST-023 | **Funnel Chart (Claims Pipeline)** | Submitted (1000) → Validated (980) → Eligible (950) → Priced (940) → Approved (870) → Paid (860) → show drop-off at each stage | P0 |

### 5.4 Reports & Exports

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| ST-024 | **Custom Report Builder** | Drag-and-drop report designer: select dimensions, measures, filters, chart type | P1 |
| ST-025 | **Scheduled Report Delivery** | Schedule reports to run daily/weekly/monthly and deliver via email/SFTP as PDF/Excel/CSV | P1 |
| ST-026 | **Ad-Hoc SQL Query Runner** | SQL console (read-only against reporting replica) for power users with saved queries library | P2 |
| ST-027 | **Data Export API** | Bulk export endpoints with pagination, filtering, and format options (JSON, CSV, Parquet) | P1 |
| ST-028 | **Regulatory Report Templates** | Pre-built templates: CMS EDGE Server, MLR Annual Filing, Risk Adjustment, State DOI reports | P1 |

---

## 6. ADMIN & OPERATIONS — Running the Machine

### 6.1 User & Access Management

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| AD-001 | **RBAC (Role-Based Access Control)** | Roles: Admin, Supervisor, Adjuster, Analyst, Auditor, Member Services, Provider Relations, Read-Only | P0 |
| AD-002 | **Granular Permissions** | Permission matrix: per-entity (claims/members/providers) × per-action (view/edit/approve/delete) × per-data-scope (own team/all) | P0 |
| AD-003 | **SSO / SAML / OAuth 2.0** | Enterprise SSO integration: Okta, Azure AD, Ping Identity | P0 |
| AD-004 | **MFA Enforcement** | Mandatory multi-factor authentication for all PHI access | P0 |
| AD-005 | **Session Management** | Configurable session timeouts, concurrent session limits, forced logout capability | P0 |
| AD-006 | **IP Whitelisting** | Restrict access to approved IP ranges / VPN | P1 |
| AD-007 | **API Key Management** | Issue, rotate, and revoke API keys per integration partner with usage tracking | P1 |
| AD-008 | **Delegation** | Supervisors can temporarily delegate their approval authority during PTO | P2 |

### 6.2 Workflow & Queue Management

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| AD-009 | **Pend Queue Management** | Sortable/filterable queue of pended claims; adjusters pull from queue; no cherry-picking high-value claims | P0 |
| AD-010 | **SLA Countdown Timers** | Visual countdown on every pended claim: "Resolve in 3h 42m to avoid penalty" with color-coded urgency (green/yellow/red) | P0 |
| AD-011 | **Skill-Based Routing** | Route complex claims (e.g., DRG, mental health, transplant) to adjusters with matching specialty certifications | P1 |
| AD-012 | **Workload Balancing** | Auto-distribute claims evenly across online adjusters; factor in complexity score | P1 |
| AD-013 | **Escalation Rules** | Auto-escalate to supervisor if: SLA approaching, claim amount >$X, member is VIP, fraud score >threshold | P0 |
| AD-014 | **Round-Robin Assignment** | Fair distribution of new claims across team members with configurable weights | P1 |
| AD-015 | **Reassignment** | Supervisors can reassign claims between adjusters with reason tracking | P0 |
| AD-016 | **Out-of-Office Handling** | Auto-redistribute queued claims when adjuster marks OOO | P2 |

### 6.3 Quality Assurance

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| AD-017 | **QA Sampling** | Auto-select random % of adjudicated claims for supervisor review; configurable by adjuster tenure | P0 |
| AD-018 | **Peer Review** | High-value claims (>$X) require second adjuster sign-off before payment release | P0 |
| AD-019 | **Adjuster Accuracy Tracking** | Track each adjuster's accuracy rate: % of their decisions changed on QA review or appeal | P1 |
| AD-020 | **Training Mode / Sandbox** | New adjusters process real claims in shadow mode; their decisions don't affect payment but are scored against production results | P1 |
| AD-021 | **Calibration Sessions** | Present the same claim to multiple adjusters; highlight decision variance; drive consistency | P2 |

### 6.4 System Configuration

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| AD-022 | **Multi-Tenancy** | Support multiple payer clients on a single platform with complete data isolation | P1 |
| AD-023 | **Environment Management** | Dev → Staging → Production promotion with config diff visualization | P1 |
| AD-024 | **Configuration Audit Trail** | Every config change (rule, plan, fee schedule) logged: who, when, what, why | P0 |
| AD-025 | **Data Retention Policies** | Configurable per-entity retention: claims (7 years), audit logs (10 years), temp files (30 days) | P1 |
| AD-026 | **Archival Management** | Move old claims to cold storage (S3 Glacier) with on-demand retrieval capability | P2 |
| AD-027 | **System Health Dashboard** | Real-time monitoring: API latency, queue depth, error rates, DB connections, disk/memory usage | P0 |
| AD-028 | **Capacity Planning** | Forecast when current infrastructure will be insufficient based on growth trends | P2 |

---

## 7. SECURITY & COMPLIANCE — Non-Negotiables

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| SC-001 | **PHI Masking** | Auto-blur SSN, DOB, address in UI unless user has explicit "View PHI" permission; reveal requires audit log entry | P0 |
| SC-002 | **Encryption at Rest** | AES-256 encryption for all databases, file storage, and backups | P0 |
| SC-003 | **Encryption in Transit** | TLS 1.3 for all API communication; mutual TLS for service-to-service calls | P0 |
| SC-004 | **Tokenization** | Replace sensitive data (SSN, bank accounts) with reversible tokens; detokenize only at point-of-use | P1 |
| SC-005 | **HIPAA Access Audit Log** | Immutable log of every PHI access: who, what, when, from where, why — queryable dashboard | P0 |
| SC-006 | **Break-the-Glass** | Emergency access to restricted records with mandatory justification, automatic supervisor notification, and enhanced audit trail | P1 |
| SC-007 | **Minimum Necessary Enforcement** | Users only see the minimum data required for their role; claim adjusters can't see unrelated members | P0 |
| SC-008 | **WORM Audit Storage** | Write-Once Read-Many storage for compliance records (S3 Object Lock / Azure Immutable Blob) | P0 |
| SC-009 | **SOC 2 Type II Controls** | Automated evidence collection for SOC 2 audit: access reviews, change management, incident response | P1 |
| SC-010 | **HITRUST CSF Readiness** | Control mapping to HITRUST Common Security Framework for health-specific certification | P1 |
| SC-011 | **DLP (Data Loss Prevention)** | Block export of PHI to unapproved destinations; detect PHI in emails/chat | P1 |
| SC-012 | **Vulnerability Scanning** | Automated SAST/DAST scanning in CI/CD pipeline; dependency vulnerability monitoring (Snyk/Dependabot) | P0 |
| SC-013 | **Penetration Test Readiness** | Hardened API surface, rate limiting, input validation, SQL injection prevention, XSS protection | P0 |
| SC-014 | **Consent Management** | Track member consent for data sharing, marketing, research; honor opt-out requests | P2 |
| SC-015 | **Data Subject Access Requests** | Fulfill "right to access" requests: export all data held for a given member in machine-readable format | P2 |
| SC-016 | **Incident Response Playbook** | Automated breach detection, notification workflows (72-hour HHS notification requirement), containment procedures | P1 |
| SC-017 | **BDR (Backup & Disaster Recovery)** | RPO <1 hour, RTO <4 hours; automated failover testing quarterly | P0 |

---

## 8. INTEGRATIONS — Connecting the Ecosystem

| # | Feature | Description | Priority |
|---|---------|-------------|----------|
| IN-001 | **Clearinghouse Connectors** | Change Healthcare, Availity, Trizetto Gateway, Waystar — bidirectional claim/remittance flow | P0 |
| IN-002 | **EHR Integration** | Epic, Cerner, Allscripts, athenahealth — pull clinical data, push EOBs | P1 |
| IN-003 | **PBM Integration** | Express Scripts, CVS Caremark, OptumRx — pharmacy claim coordination, formulary sync | P1 |
| IN-004 | **Banking/Payment** | ACH integration for EFT payments; check-print vendor API; virtual card payment networks | P0 |
| IN-005 | **CMS EDGE Server** | Automated submission of risk adjustment, reinsurance, and risk corridor data | P1 |
| IN-006 | **State Medicaid Systems (MMIS)** | State-specific Medicaid Management Information System connectors for dual-eligible members | P2 |
| IN-007 | **Credit/Collections** | Integration with member billing and collections vendors for outstanding balances | P2 |
| IN-008 | **USPS Address Validation** | Real-time address standardization and verification for member/provider records | P1 |
| IN-009 | **NPI Registry (NPPES)** | Auto-validate and enrich provider data from CMS NPPES database | P0 |
| IN-010 | **ICD/CPT Code Updates** | Automated quarterly code set updates from AMA (CPT) and CMS (ICD-10) with impact analysis | P0 |

---

## SUMMARY — Feature Count by Domain

| Domain | Feature Count | P0 | P1 | P2 |
|--------|:---:|:---:|:---:|:---:|
| Data Engineering | 30 | 12 | 15 | 3 |
| Backend - Core Engine | 66 | 35 | 23 | 8 |
| Data Science & Analytics | 41 | 8 | 24 | 9 |
| Frontend & UI/UX | 40 | 14 | 16 | 10 |
| Stats, Charts & Reports | 28 | 10 | 13 | 5 |
| Admin & Operations | 28 | 9 | 12 | 7 |
| Security & Compliance | 17 | 8 | 6 | 3 |
| Integrations | 10 | 4 | 4 | 2 |
| **TOTAL** | **260** | **100** | **113** | **47** |

---

## COMPARISON: Legacy vs Next-Gen

| Dimension | Legacy (Facets/QNXT/AMISYS) | This Platform |
|-----------|------------------------------|---------------|
| Processing | Batch overnight | Real-time streaming (<500ms) |
| Rule Changes | Hard-coded, requires deploy cycle | Hot-swappable, version-controlled |
| Fraud Detection | Post-payment (Pay & Chase) | Pre-payment (Preventative) |
| UI | Green screens / mainframe terminals | Modern React + Tailwind dashboard |
| Search | COBOL record lookup | Elasticsearch omnisearch |
| Analytics | Monthly PDF reports | Real-time interactive dashboards |
| Interoperability | Proprietary EDI only | EDI + FHIR + HL7 + REST |
| Pricing | Hard-coded fee schedules | Modular pricer (RBRVS, DRG, APC, RBP) |
| COB | Manual determination | Automated rules-based COB engine |
| Appeals | Paper-based tracking | Digital workflow with auto-overturn |
| Audit | Periodic manual audits | Continuous automated compliance |
| Scalability | Vertical (bigger mainframe) | Horizontal (auto-scaling K8s) |
| Cost to Change | $2M+ per rule change | Self-service rule builder |
| Time to Market | 6-12 months | Days to weeks |
