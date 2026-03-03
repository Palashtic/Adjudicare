# Adjudicare — Claims Adjudication Engine Glossary

A comprehensive glossary of terms used in the Adjudicare enterprise health insurance claims adjudication engine.

---

## Coding & Classification

**ICD-10** — *International Classification of Diseases, 10th Revision* — A standardized system maintained by the World Health Organization (WHO) containing over 70,000 diagnosis and procedure codes used to classify diseases, symptoms, abnormal findings, and external causes of injury. ICD-10 codes are alphanumeric (e.g., E11.9 for Type 2 diabetes mellitus without complications) and are required on all professional and institutional health insurance claims to justify medical necessity. The U.S. clinical modification (ICD-10-CM) and procedure coding system (ICD-10-PCS) are used for reporting in American healthcare. Adjudicare uses ICD-10 codes to validate diagnosis-procedure consistency and support prior authorization and claims adjudication logic.

**CPT** — *Current Procedural Terminology* — A standardized set of 5-digit numeric codes maintained by the American Medical Association (AMA) that describes medical, surgical, and diagnostic services performed by healthcare providers. CPT codes form the basis for physician billing in the United States (e.g., 99213 for a Level 3 office visit, 29881 for arthroscopy with meniscectomy). Updated annually, CPT codes enable consistent communication between providers and payers regarding services rendered. Adjudicare uses CPT codes to apply fee schedules, trigger medical necessity edits, and determine reimbursement amounts for professional claims.

**HCPCS** — *Healthcare Common Procedure Coding System* — A two-level coding system used for reporting healthcare services and supplies. Level I consists of CPT codes. Level II codes are alphanumeric identifiers (e.g., J codes for drugs, A codes for supplies and durable medical equipment) used for items not covered by CPT, including ambulance services, prosthetics, orthotics, and certain drugs administered in office. Level II codes are maintained by CMS (Centers for Medicare & Medicaid Services). Adjudicare references HCPCS codes when adjudicating professional claims involving supplies, injectables, or equipment not represented in CPT.

**Place of Service codes** — A standardized set of two-digit codes published by CMS that identify the physical setting where a healthcare service was delivered. Common examples include 11 (Office), 21 (Inpatient Hospital), 22 (Outpatient Hospital), 23 (Emergency Room—Hospital), 24 (Ambulatory Surgical Center), and 31 (Skilled Nursing Facility). Place of Service affects pricing (e.g., facility vs. non-facility rates), medical necessity rules, and network determination. Adjudicare validates that Place of Service is consistent with the procedure and provider type before adjudication.

**Revenue codes** — Three- or four-digit codes used on institutional (UB-04) claims to classify the type of facility or ancillary service provided. Examples include 011X (Operating Room), 025X (Pharmacy), 045X (Emergency Room), 017X (Recovery Room), and 0270–0279 (Central Supply). Revenue codes drive fee schedule lookups and bundling logic for hospital and facility claims. They complement HCPCS/CPT line items by describing the department or cost center where the service occurred. Adjudicare uses revenue codes to route institutional claims correctly and apply appropriate pricing.

---

## Provider & Network

**NPI** — *National Provider Identifier* — A unique 10-digit identifier assigned by CMS to healthcare providers, organizations, and suppliers for use in HIPAA-standard transactions. NPIs replace legacy identifiers (e.g., UPIN, OSCAR) and appear on all electronic claims. Type 1 NPIs identify individuals (physicians, nurses); Type 2 NPIs identify organizations (hospitals, group practices). Adjudicare uses NPI to validate provider identity, determine network status, and retrieve fee schedules and contract terms.

**Network Status** — A classification indicating whether a provider participates in the payer's network and at what tier. *In-network* providers have contracted rates and typically lower member cost-sharing. *Out-of-network* providers have no contract and may result in higher charges and cost-sharing. *Tier 2* (or secondary tier) refers to providers with less favorable contract terms than Tier 1. Adjudicare uses network status to apply different fee schedules, cost-sharing rules, and member responsibility calculations.

**Credentialing** — The process of verifying a provider's education, training, licensure, certifications, malpractice history, and professional references before granting participation in a health plan network. Credentialing ensures that only qualified providers can render covered services and receive payment. Recredentialing occurs periodically (often every 2–3 years). Adjudicare may reference credentialing status to deny claims from non-credentialed or suspended providers.

**Taxonomy codes** — Hierarchical codes in the Healthcare Provider Taxonomy Code Set (maintained by the National Uniform Claim Committee) that describe a provider's specialty or practice type. Examples include 207R00000X (Internal Medicine), 261QP2300X (Ambulatory Family Planning), and 367A00000X (Advanced Practice Midwife). Taxonomy codes help route claims to appropriate reviewers, validate that the provider type matches the service, and support network and referral logic. Adjudicare may use taxonomy for specialty-specific rules and reporting.

---

## Pricing & Reimbursement

**RBRVS** — *Resource-Based Relative Value Scale* — A methodology developed by CMS and maintained with AMA input that assigns relative values to physician services based on physician work, practice expense (PE), and malpractice (MP) costs. Each component has an RVU (Relative Value Unit). Total RVU × geographic adjustment × Conversion Factor = payment. Work RVU reflects physician effort; PE RVU covers overhead; Malpractice RVU reflects liability. The Conversion Factor is a dollar multiplier set annually. Adjudicare uses RBRVS when applying Medicare-based or similar fee schedules for professional services.

**DRG** — *Diagnosis-Related Group* — A classification system that groups inpatient hospital stays into categories based on principal diagnosis, procedures, age, and comorbidities. Medicare uses MS-DRG (Medicare Severity DRG) with weights reflecting relative resource use. Payment = Base Rate × DRG Weight. Higher weights indicate more complex or costly stays. Adjudicare uses DRG logic for institutional inpatient pricing, outlier payments, and transfer rules.

**Fee Schedule** — A predetermined list of reimbursement amounts for specific procedures, services, or DRGs. Fee schedules may be based on Medicare RBRVS, custom negotiated rates, or percent-of-Medicare. Adjudicare looks up allowed amounts from fee schedules based on CPT/HCPCS, place of service, and provider contract, replacing manual pricing for most professional claims.

**UCR** — *Usual, Customary, and Reasonable* — A historical method of determining reimbursement by comparing the provider's charged amount to what is "usual" (frequency of charge), "customary" (prevailing rate in the area), and "reasonable" (justified by circumstance). UCR is often used for out-of-network claims when no contracted rate exists. Adjudicare may invoke UCR logic when pricing out-of-network services.

**Percent of Medicare** — A pricing methodology where the allowed amount equals a specified percentage of the Medicare fee schedule amount (e.g., 120% of Medicare). Commonly used in provider contracts and for out-of-network pricing. Adjudicare applies percent-of-Medicare when contract or policy terms specify this approach.

**Allowed Amount** — The maximum amount the payer will reimburse for a covered service. It is the lesser of the charged amount, the contracted/fee schedule amount, or other applicable limits. The allowed amount is the basis for calculating member cost-sharing (deductible, copay, coinsurance) and provider reimbursement. Also called "eligible charge" or "payable amount." Adjudicare computes the allowed amount during pricing and uses it in all downstream calculations.

**Charged Amount** — The amount the provider bills for a service (also called "billed amount" or "submitted charge"). It is the fee the provider requests before any contractual or policy adjustments. The charged amount is compared to the allowed amount; the payer pays up to the allowed amount, and the member's responsibility is based on the allowed amount, not the charged amount. Adjudicare receives the charged amount on the claim and uses it for comparison and reporting.

---

## Benefits & Cost-Sharing

**Deductible** — The amount a member must pay out of pocket for covered services before the plan begins to pay. Can be structured as *individual* (per person) or *family* (aggregate for the family, often 2× the individual). Deductibles typically reset annually. Some services (e.g., preventive care) may be exempt. Adjudicare tracks deductible accumulation and applies the remaining deductible to each claim until the deductible is satisfied.

**Copay / Copayment** — A fixed dollar amount the member pays at the point of service for a covered visit or prescription (e.g., $25 for a specialist visit, $10 for generic drugs). Copays may vary by service type, place of service, or provider tier. Often applied after the deductible is met, though some plans have copays that apply regardless of deductible. Adjudicare applies copay amounts based on benefit design and service type.

**Coinsurance** — A percentage of the allowed amount that the member pays after meeting the deductible (e.g., 20% coinsurance means the member pays 20% of the allowed amount, the plan pays 80%). Coinsurance typically applies to higher-cost services like hospital stays or surgery. Adjudicare calculates coinsurance as (Allowed Amount − Copay) × Coinsurance % and subtracts any deductible first.

**OOP Max** — *Out-of-Pocket Maximum* — The maximum amount a member pays for covered services in a plan year; beyond this, the plan pays 100%. Includes deductible, copays, and coinsurance but may exclude premiums, out-of-network services, or non-covered care. ACA-compliant plans have federally capped OOP maximums. Adjudicare tracks OOP accumulation and stops charging the member once the OOP max is reached.

**Accumulators** — Mechanisms that track member spending toward deductible, OOP max, and (for prescription plans) true out-of-pocket (TrOOP) costs. Accumulators maintain running totals and may distinguish between different accumulator types (e.g., medical vs. pharmacy). Some plans use "accumulator adjuster" programs that exclude manufacturer copay assistance from deductible/OOP. Adjudicare uses accumulators to apply cost-sharing rules correctly across multiple claims.

**Preventive care** — Services intended to prevent illness or detect it early, such as screenings, immunizations, and wellness visits. Under the ACA, non-grandfathered plans must cover recommended preventive services at $0 cost-sharing (no deductible, copay, or coinsurance) when delivered in-network. Adjudicare identifies preventive services via CPT/HCPCS and applies ACA mandate logic to waive cost-sharing when applicable.

---

## Compliance & Standards

**NCCI** — *National Correct Coding Initiative* — A set of edits maintained by CMS to promote correct coding and reduce improper payment. *Procedure-to-Procedure (PTP) edits* prevent inappropriate billing when one procedure is integral to another (e.g., bundling a simple procedure into a more complex one). *Medically Unlikely Edits (MUE)* cap the maximum number of units billable for a single service per patient per day. Adjudicare applies NCCI (or equivalent commercial) edits to deny or adjust claims that violate these rules.

**COB** — *Coordination of Benefits* — Rules that determine which plan pays first when a member has coverage under more than one plan (e.g., employer plan + spouse's plan). The *Birthday Rule* (used for dependent children) states the plan of the parent whose birthday falls earlier in the year is primary. The *Gender Rule* (historical, less common now) used gender to determine primacy. COB ensures no duplicate payment and proper allocation of liability. Adjudicare uses COB logic when a claim indicates other coverage to calculate primary vs. secondary payment.

**HIPAA** — *Health Insurance Portability and Accountability Act* — Federal law that establishes standards for protecting patient health information and electronic healthcare transactions. The *Privacy Rule* governs uses and disclosures of PHI. The *Security Rule* mandates safeguards for electronic PHI (ePHI). HIPAA also defines transaction standards (e.g., 837, 835) and code sets. Adjudicare must comply with HIPAA in handling, storing, and transmitting claim and member data.

**PHI** — *Protected Health Information* — Individually identifiable health information held or transmitted by a covered entity or business associate. Includes names, dates, geographic data, identifiers, and any information that could identify a person in relation to health status or payment. PHI is protected under HIPAA; unauthorized use or disclosure can result in penalties. Adjudicare processes PHI on every claim and must enforce access controls, encryption, and audit logging.

**Prior Authorization** — A requirement that the member or provider obtain approval from the payer before receiving certain services (e.g., elective surgery, expensive imaging, specialty drugs). Also called pre-certification or pre-authorization. Failure to obtain prior auth may result in denial or reduced payment. Adjudicare checks for a valid prior authorization number or approval status before approving claims for services that require it.

**Timely Filing** — The deadline by which a claim must be submitted to the payer. Typically 90–365 days from the date of service, varying by contract and state. Claims submitted after the deadline may be denied. Adjudicare validates the date of service and submission date against the plan's timely filing rules and rejects late claims with appropriate reason codes.

---

## Documents & Transactions

**EOB** — *Explanation of Benefits* — A document sent to the member after a claim is processed, summarizing what was billed, what the plan paid, and what the member owes. The EOB is not a bill but helps the member understand their responsibility and reconcile with provider statements. Adjudicare generates EOB data as part of claim adjudication output.

**ERA / 835** — *Electronic Remittance Advice* — The HIPAA-standard electronic format (X12 835) that payers use to send payment and remittance information to providers. ERA replaces paper EOBs and explains payment amounts, adjustments, and reason codes. Adjudicare can produce 835-compliant output for integration with provider billing systems.

**EDI 837** — *Electronic Data Interchange claim format* — HIPAA-standard transaction sets for electronic healthcare claims: 837-P (Professional), 837-I (Institutional), and 837-D (Dental). These formats define the structure and data elements for submitting claims electronically. Adjudicare receives and processes 837 claim data to perform adjudication.

**CARC / RARC** — *Claim Adjustment Reason Code* — Standard codes used on remittance advice to explain why a claim or line item was adjusted or denied. *CARC* (Claim Adjustment Reason Code) identifies the reason (e.g., deductible not met, prior authorization required). *RARC* (Remittance Advice Remark Code) provides additional detail or instructions. Adjudicare assigns CARC/RARC codes when producing ERA/835 and EOB output to explain payment determinations.

---

## AI/ML Terms

**GradientBoosting Classifier** — An ensemble machine learning algorithm that builds a prediction model by combining multiple weak learners (typically decision trees) in a sequential, additive manner. Each new model corrects errors of the previous ones using gradient descent. Widely used for classification tasks such as fraud detection, prior authorization prediction, or claim approval/denial. Adjudicare may use GradientBoosting for risk scoring and anomaly detection.

**Isolation Forest** — An unsupervised anomaly detection algorithm that isolates observations by randomly selecting features and split values. Anomalies require fewer splits to isolate and thus have shorter path lengths in the resulting trees. Useful for detecting outlier claims, unusual provider billing patterns, or suspicious claim characteristics without labeled fraud data. Adjudicare may use Isolation Forest for unsupervised fraud screening.

**R² Score** — *Coefficient of Determination* — A statistical measure (ranging from 0 to 1) that indicates the proportion of variance in the dependent variable explained by the model. R² = 1 means perfect fit; R² = 0 means the model explains no variance. Used primarily for regression models (e.g., predicting allowed amounts, utilization). Adjudicare may report R² when evaluating pricing or utilization prediction models.

**Accuracy** — The proportion of correct predictions (true positives + true negatives) out of all predictions. Useful when classes are balanced. Formula: (TP + TN) / (TP + TN + FP + FN). Can be misleading when classes are imbalanced (e.g., rare fraud). Adjudicare monitors accuracy alongside precision, recall, and F1 for classification models.

**Precision** — The proportion of predicted positives that are actually positive. Formula: TP / (TP + FP). High precision means fewer false alarms. Important when false positives are costly (e.g., wrongly flagging legitimate claims as fraud). Adjudicare uses precision to tune fraud detection thresholds.

**Recall** — The proportion of actual positives that were correctly predicted. Formula: TP / (TP + FN). High recall means fewer missed cases. Important when missing a positive is costly (e.g., failing to detect fraud). Adjudicare balances recall with precision based on operational priorities.

**F1 Score** — The harmonic mean of precision and recall: 2 × (Precision × Recall) / (Precision + Recall). Provides a single metric balancing precision and recall, useful when classes are imbalanced. Adjudicare may use F1 to select or tune classification models.

**Feature Importance** — A measure of how much each input variable contributes to a model's predictions. In tree-based models (e.g., Random Forest, XGBoost), importance can be derived from split frequency or impurity reduction. Adjudicare uses feature importance to identify which claim attributes (procedure, provider, diagnosis, etc.) drive fraud scores or risk stratification.

**Fraud Score** — A composite metric (often 0–100) that combines heuristic rules and machine learning outputs to estimate the likelihood that a claim or provider is fraudulent or abusive. May blend rule-based flags (e.g., duplicate billing, impossible days) with ML model scores. Adjudicare uses fraud scores to prioritize claims for manual review and to support automated referrals.

**KMeans Clustering** — An unsupervised algorithm that partitions data into K clusters by minimizing within-cluster variance. Each observation is assigned to the cluster with the nearest centroid. Used for provider profiling (e.g., grouping providers by billing patterns, utilization, or specialty mix) and segmenting members or claims. Adjudicare may use KMeans for provider network analysis and anomaly detection.

**Risk Stratification** — The process of categorizing individuals or populations by predicted healthcare risk or cost. Often based on *HCC* (Hierarchical Condition Categories), which maps diagnoses to risk scores used in Medicare Advantage and other risk-adjusted payment models. Higher risk scores indicate greater expected utilization and cost. Adjudicare may use risk stratification for care management targeting and actuarial analysis.

**HCC** — *Hierarchical Condition Categories* — A risk-adjustment model that assigns demographic and diagnosis-based risk scores to individuals. Diagnoses are mapped to condition categories; hierarchies prevent double-counting (e.g., diabetes with complication supersedes uncomplicated diabetes). HCC scores drive Medicare Advantage reimbursement and capitation rates. Adjudicare may reference HCC for risk adjustment reporting and predictive analytics.

---

## Financial Metrics

**MLR** — *Medical Loss Ratio* — The ratio of medical claims and quality-improvement expenses to premium revenue. ACA mandates minimum MLRs: 80% for individual/small group, 85% for large group. Insurers below the threshold must rebate the difference. Adjudicare data feeds into MLR calculations by providing accurate paid claim amounts.

**PMPM** — *Per Member Per Month* — A normalized cost metric representing total cost divided by member-months. Enables comparison across plans of different sizes and time periods. Example: $250 PMPM means $250 in cost per member per month. Adjudicare supports PMPM reporting by aggregating paid claims and member months.

**IBNR** — *Incurred But Not Reported* — An actuarial estimate of claims for services already rendered that have not yet been submitted or reported. IBNR is a liability on the insurer's balance sheet. Estimated using lag studies and development factors. Adjudicare data (submission and payment lags) supports IBNR estimation models.

**Savings Rate** — The percentage reduction in costs achieved through interventions such as prior authorization, utilization management, network steering, or fraud prevention. Formula: (Baseline Cost − Actual Cost) / Baseline Cost × 100. Adjudicare may calculate savings from denied or adjusted claims and from cost-avoidance initiatives.

**First-Pass Rate** — The percentage of claims that are adjudicated and paid (or denied) on the first submission without manual intervention, pends, or requests for additional information. High first-pass rates indicate efficient adjudication and clean submissions. Adjudicare tracks first-pass rate as a key operational metric.

**Clean Claim Rate** — The percentage of submitted claims that contain no errors, missing data, or compliance issues and can be auto-adjudicated without correction. Clean claims reduce rework, speed payment, and lower administrative cost. Adjudicare measures clean claim rate to monitor submission quality and edit effectiveness.

---

## Operations

**Adjudication** — The claim decision process by which a payer evaluates a submitted claim against benefits, eligibility, medical necessity, pricing, and policy rules to determine whether to pay, deny, or pend the claim, and for what amount. Automated adjudication applies rules and logic without human review; manual adjudication involves analyst intervention. Adjudicare is the engine that performs this process.

**Pend / Pending Review** — A claim status indicating that adjudication could not be completed automatically and the claim has been placed in a work queue for manual or specialized review. Common pend reasons include missing prior authorization, unclear diagnosis, pricing exceptions, or suspected fraud. Adjudicare pend logic routes claims to appropriate queues based on failure conditions.

**Work Queue** — A list of claims (or other work items) that require manual processing, investigation, or decision-making. Work queues may be organized by issue type, age, dollar amount, or complexity. Adjudicare populates work queues when claims pend and supports assignment and prioritization for claims analysts.

**SLA** — *Service Level Agreement* — A commitment defining the expected level of service, often expressed as targets for turnaround time (e.g., 95% of clean claims paid within 15 days), accuracy, or availability. SLAs may be internal (operations) or external (provider contracts). Adjudicare performance metrics support SLA monitoring and reporting.

**Appeals** — The process by which providers or members challenge a claim denial or adverse benefit determination. *Level 1* (internal appeal): the plan reconsiders the decision. *Level 2* (internal appeal): a second internal review, often by different staff. *External Review*: an independent third party (IRO) reviews the case, typically required by ACA for certain denials. Adjudicare may support appeal workflows by retaining claim data, rationale, and documentation for reconsideration.
