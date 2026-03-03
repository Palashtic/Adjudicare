import { useState } from 'react';
import { BookOpen, Search } from 'lucide-react';
import PageHeader from '../components/PageHeader';

const GLOSSARY = [
  { term: 'ICD-10', category: 'Coding', full: 'International Classification of Diseases, 10th Revision', desc: 'A standardized medical coding system maintained by the World Health Organization (WHO). Every medical diagnosis is assigned a unique alphanumeric code. For example, J06.9 = "Acute Upper Respiratory Infection, unspecified". There are over 70,000 ICD-10-CM codes. Required on all health insurance claims to identify the medical reason for the treatment. The code directly affects claim processing — certain diagnoses require prior authorization, trigger medical necessity reviews, or determine which services are covered under a plan.' },
  { term: 'CPT', category: 'Coding', full: 'Current Procedural Terminology', desc: 'A 5-digit standardized code system maintained by the American Medical Association (AMA) that describes every medical, surgical, and diagnostic service. Examples: 99214 = "Office Visit, Level 4 (25 min)", 27447 = "Total Knee Replacement". CPT codes determine how much a provider gets paid — each code maps to an RBRVS value and a fee schedule price. The adjudication engine uses CPT codes for pricing, NCCI edit checks, and utilization analysis.' },
  { term: 'NPI', category: 'Provider', full: 'National Provider Identifier', desc: 'A unique 10-digit identification number assigned to every healthcare provider in the United States by the Centers for Medicare & Medicaid Services (CMS). All individual physicians, hospitals, labs, and pharmacies must have an NPI. It is used on every insurance claim to identify who provided the service. The engine validates NPI numbers against the provider directory, checks network status (in-network vs out-of-network), and uses the NPI to look up contracted rates for pricing.' },
  { term: 'RBRVS', category: 'Pricing', full: 'Resource-Based Relative Value Scale', desc: 'The Medicare Physician Fee Schedule methodology. Every CPT code is assigned three components of Relative Value Units (RVUs): Work RVU (physician time, skill, effort), Practice Expense RVU (staff, equipment, supplies), and Malpractice RVU. These are multiplied by a Geographic Practice Cost Index (GPCI) and a national Conversion Factor (~$33/RVU) to calculate the allowed amount. Example: CPT 99214 has Work RVU=1.92, PE RVU=1.56, Mal RVU=0.09, Total=3.57 → $117.81 allowed.' },
  { term: 'DRG', category: 'Pricing', full: 'Diagnosis-Related Group', desc: 'A patient classification system for inpatient hospital stays. When a patient is admitted to a hospital, the diagnosis (ICD-10), procedures performed, complications, comorbidities, and patient age are used to assign one of ~750 MS-DRG categories. Each DRG has a relative weight (e.g., DRG 470 "Major Joint Replacement" = weight 1.9, DRG 871 "Septicemia" = weight 1.86). The payment is calculated as: DRG Weight × Base Rate (typically ~$6,000). This creates a single lump-sum payment for the entire hospital stay regardless of length.' },
  { term: 'EOB', category: 'Documents', full: 'Explanation of Benefits', desc: 'A statement sent by the insurance company to the patient after a claim is processed. It is NOT a bill — it explains what happened to the claim. It shows: (1) What the provider charged, (2) The network discount/allowed amount, (3) What the plan paid, (4) What the patient owes broken down by deductible, copay, and coinsurance. EOBs include CARC (Claim Adjustment Reason Codes) and RARC (Remittance Advice Remark Codes) explaining any adjustments.' },
  { term: 'NCCI', category: 'Compliance', full: 'National Correct Coding Initiative', desc: 'A set of coding rules created by CMS to prevent improper billing. Has two main components: (1) Procedure-to-Procedure (PTP) Edits — pairs of CPT codes that should NOT be billed together on the same claim (e.g., a "comprehensive" code that already includes a "component" code). (2) Medically Unlikely Edits (MUE) — maximum number of units per CPT code per day (e.g., you can only bill 1 unit of a total knee replacement per day). Modifier overrides (like modifier 59) can bypass some PTP edits when procedures are truly distinct.' },
  { term: 'COB', category: 'Operations', full: 'Coordination of Benefits', desc: 'Rules for determining which insurance plan pays first when a patient has coverage from multiple insurance plans. Common rules: (1) Birthday Rule — for dependent children, the parent whose birthday falls earlier in the calendar year has the primary plan. (2) Active vs. COBRA — active employment coverage is primary over COBRA continuation. (3) Medicare Secondary Payer (MSP) — for patients with both Medicare and employer coverage, employer coverage is usually primary if the employer has 20+ employees. The primary plan pays first, then the secondary plan covers remaining eligible amounts.' },
  { term: 'Prior Authorization', category: 'Clinical', full: 'Prior Authorization / Pre-certification', desc: 'A requirement from the insurance plan that certain medical services must be approved BEFORE they are performed. The provider submits a request with clinical documentation (diagnosis, medical records, treatment plan). The plan\'s medical director reviews it for medical necessity. Common services requiring prior auth: surgeries, MRI/CT scans, specialty drugs, inpatient admissions, out-of-network referrals. If a service is performed without required prior auth, the claim is typically denied. Auth includes approved units/visits and an expiration date.' },
  { term: 'UCR', category: 'Pricing', full: 'Usual, Customary, and Reasonable', desc: 'A pricing methodology used primarily for out-of-network claims. Instead of a contracted rate (which doesn\'t exist for OON providers), the plan uses a reference database showing the 80th percentile of charges for the same service in the same geographic area. The allowed amount = min(provider charge, UCR reference). The member is typically responsible for the difference between the provider\'s charge and the UCR amount (balance billing), plus their normal cost-sharing (deductible, coinsurance).' },
  { term: 'Fraud Score', category: 'AI/ML', full: 'ML Anomaly Detection Score', desc: 'A composite score from 0.0 (completely normal) to 1.0 (highly suspicious) generated by the engine\'s fraud detection system. Combines: (1) Heuristic Rules (60% weight) — checks for known fraud patterns like upcoding (billing a higher-level code than justified), unbundling (billing separately for services that should be bundled), impossible billing (geographic impossibility, services unlikely for patient demographics), and frequency outliers. (2) Isolation Forest ML (40% weight) — an unsupervised machine learning algorithm that detects anomalous claims by isolating data points that don\'t fit normal patterns. Claims scoring above 0.5 are flagged for human review.' },
  { term: 'R² Score', category: 'AI/ML', full: 'R-Squared / Coefficient of Determination', desc: 'A statistical measure that indicates how well a machine learning model\'s predictions match actual outcomes. Ranges from 0 to 1 (can be negative for very poor models). R²=1.0 means the model perfectly predicts all outcomes. R²=0.8 means the model explains 80% of the variance in the data. R²<0 means the model performs worse than simply predicting the average for every case. In the context of claims adjudication, R² shows how well the GradientBoosting model can predict whether a claim will be approved or denied based on the 10 input features.' },
  { term: 'GradientBoosting', category: 'AI/ML', full: 'Gradient Boosting Classifier', desc: 'An ensemble machine learning algorithm that builds many small decision trees (typically 100) sequentially. Each tree learns from the errors of all previous trees — it focuses on the claims that were hardest to classify correctly. The final prediction is the weighted sum of all trees. Used in this engine to predict claim approval/denial probability based on 10 features: total charge, line count, average line charge, fraud score, member age, network status, deductible utilization, filing days, preventive flag, and log-scaled charge. Provides both a probability score and feature importance rankings.' },
  { term: 'Accuracy', category: 'AI/ML', full: 'Classification Accuracy', desc: 'The percentage of total predictions that the ML model got correct. Formula: (True Positives + True Negatives) / Total Predictions. If the model correctly classified 814 out of 1,000 claims, accuracy = 81.4%. Important caveat: accuracy can be misleading with imbalanced data — if 85% of claims are approved, a model that always predicts "approved" would have 85% accuracy but be useless for detecting denials. That\'s why we also report precision, recall, and F1.' },
  { term: 'Precision', category: 'AI/ML', full: 'Positive Predictive Value', desc: 'Of all claims the model predicted as "approved," what percentage were actually approved. Formula: True Positives / (True Positives + False Positives). High precision (e.g., 95%) means when the model says "approve," it\'s almost always right. Low precision means the model approves too many claims that should have been denied. Important for controlling overpayments.' },
  { term: 'Recall', category: 'AI/ML', full: 'Sensitivity / True Positive Rate', desc: 'Of all claims that were actually approved (ground truth), what percentage did the model correctly identify. Formula: True Positives / (True Positives + False Negatives). High recall (e.g., 98.7%) means the model catches almost every legitimate claim. Low recall means the model denies too many valid claims, creating member dissatisfaction and appeals.' },
  { term: 'F1 Score', category: 'AI/ML', full: 'F1 Measure / Harmonic Mean', desc: 'The harmonic mean of Precision and Recall: F1 = 2 × (Precision × Recall) / (Precision + Recall). Provides a single balanced metric that accounts for both false positives (incorrectly approving) and false negatives (incorrectly denying). Range: 0 (worst) to 1 (best). An F1 of 0.90 indicates strong performance balancing both types of errors. Preferred over accuracy when class distributions are imbalanced.' },
  { term: 'Deductible', category: 'Benefits', full: 'Annual Deductible', desc: 'The amount a member must pay out-of-pocket each plan year before the insurance plan starts paying for covered services. Example: with a $1,500 individual deductible, the member pays 100% of the first $1,500 of eligible medical expenses. After that, cost-sharing (copays/coinsurance) kicks in. Preventive care is typically exempt from the deductible under ACA rules. The engine tracks deductible accumulation in real-time — each claim checks and updates the member\'s deductible accumulator. Family plans have both individual and family deductibles.' },
  { term: 'Copay', category: 'Benefits', full: 'Copayment', desc: 'A fixed dollar amount the member pays per medical encounter, regardless of the total cost. Common copays: $30 for primary care office visit, $50 for specialist visit, $250 for emergency room, $15 for generic prescription. Copays are applied at the time of service and are separate from the deductible in most plan designs. In the adjudication engine, the copay amount is determined by the plan benefits configuration based on the service category and place of service.' },
  { term: 'Coinsurance', category: 'Benefits', full: 'Coinsurance Percentage', desc: 'The percentage of the allowed amount that the member pays after meeting the deductible. Common coinsurance: 20% (member) / 80% (plan) for in-network, 40% / 60% for out-of-network. Example: $1,000 allowed amount with 20% coinsurance = member pays $200, plan pays $800. Coinsurance applies until the member reaches their out-of-pocket maximum. The engine calculates coinsurance based on the plan\'s benefit rules, network status, and service category.' },
  { term: 'OOP Max', category: 'Benefits', full: 'Out-of-Pocket Maximum', desc: 'The maximum amount a member can pay in a plan year for covered services, including deductible, copays, and coinsurance. Once reached, the plan pays 100% of covered services for the rest of the year. ACA sets annual limits: $9,450 individual / $18,900 family for 2026. The engine tracks OOP accumulation in real-time and automatically adjusts cost-sharing to $0 once the maximum is met.' },
  { term: 'HIPAA', category: 'Compliance', full: 'Health Insurance Portability and Accountability Act', desc: 'A 1996 federal law with two main focuses: (1) Privacy Rule — requires covered entities (health plans, providers, clearinghouses) to protect patient health information (PHI) with administrative, physical, and technical safeguards. (2) Security Rule — mandates specific protections for electronic PHI (ePHI) including encryption, access controls, audit trails, and breach notification. The engine implements HIPAA compliance through comprehensive audit logging of all PHI access, role-based access controls, and encrypted data storage.' },
  { term: 'PHI', category: 'Compliance', full: 'Protected Health Information', desc: 'Any individually identifiable health information including: name, date of birth, Social Security Number, address, phone number, email, medical record numbers, health plan beneficiary numbers, diagnosis codes, treatment records, prescription history, lab results, and any other information that could identify a patient. Under HIPAA, all access to PHI must be logged, access must follow the "minimum necessary" standard, and breaches must be reported within 60 days.' },
  { term: 'MLR', category: 'Financial', full: 'Medical Loss Ratio', desc: 'The percentage of premium revenue that an insurance plan spends on medical claims and quality improvement, as opposed to administrative costs and profit. ACA requires MLR of at least 80% for individual/small group plans and 85% for large group plans. Formula: (Claims Paid + Quality Improvement) / Premium Revenue. If a plan\'s MLR falls below the threshold, they must issue rebates to members. The engine dashboard reports MLR as a key financial metric.' },
  { term: 'PMPM', category: 'Financial', full: 'Per Member Per Month', desc: 'A standard healthcare actuarial metric. Total cost divided by (number of members × number of months). Example: $12M in claims / (10,000 members × 12 months) = $100 PMPM. Used to normalize costs across different population sizes and time periods. The engine calculates PMPM on the executive dashboard to track cost trends independent of membership growth.' },
  { term: 'EDI 837', category: 'Standards', full: 'Electronic Data Interchange - Health Care Claim', desc: 'The ANSI X12 837 transaction standard for submitting health insurance claims electronically. 837P = Professional claims (physician/outpatient), 837I = Institutional claims (hospital/facility), 837D = Dental claims. Contains all claim data in a structured segment-based format with loops for providers (2000A), subscribers (2000B), claims (2300), and service lines (2400). The engine includes an EDI 837P parser that converts these transactions into claim records.' },
  { term: 'ERA/835', category: 'Standards', full: 'Electronic Remittance Advice', desc: 'The ANSI X12 835 transaction standard for communicating claim payment/denial information electronically from payer to provider. Contains claim-level and line-level payment details, adjustment reason codes (CARCs), remark codes (RARCs), and provider-level summary totals. The engine generates 835 ERA documents as part of the remittance process after claims are adjudicated.' },
];

const CATEGORIES = [...new Set(GLOSSARY.map(g => g.category))].sort();

export default function Glossary() {
  const [search, setSearch] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');

  const filtered = GLOSSARY.filter(g => {
    const matchesSearch = !search ||
      g.term.toLowerCase().includes(search.toLowerCase()) ||
      g.full.toLowerCase().includes(search.toLowerCase()) ||
      g.desc.toLowerCase().includes(search.toLowerCase());
    const matchesCategory = selectedCategory === 'All' || g.category === selectedCategory;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Glossary"
        subtitle={`${GLOSSARY.length} healthcare & ML terms explained — hover any term in the app for quick definitions`}
      />

      {/* Search + Filter */}
      <div className="flex flex-col sm:flex-row gap-3 mb-6">
        <div className="relative flex-1">
          <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search terms... (e.g., ICD-10, deductible, R² score)"
            className="w-full pl-10 pr-4 py-2.5 border border-slate-300 rounded-xl text-sm focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 outline-none"
          />
        </div>
        <div className="flex gap-1 bg-slate-100 rounded-xl p-1 overflow-x-auto">
          {['All', ...CATEGORIES].map((cat) => (
            <button
              key={cat}
              onClick={() => setSelectedCategory(cat)}
              className={`px-3 py-1.5 rounded-lg text-xs font-medium whitespace-nowrap transition-colors ${
                selectedCategory === cat ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-800'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Results count */}
      <p className="text-xs text-slate-400 mb-4">{filtered.length} term{filtered.length !== 1 ? 's' : ''} shown</p>

      {/* Glossary Cards */}
      <div className="space-y-4">
        {filtered.map(({ term, category, full, desc }) => (
          <div key={term} className="bg-white rounded-xl border border-slate-200 p-5 hover:shadow-md transition-shadow">
            <div className="flex items-start gap-4">
              <div className="bg-indigo-50 rounded-xl p-3 flex-shrink-0">
                <BookOpen className="w-5 h-5 text-indigo-500" />
              </div>
              <div className="flex-1 min-w-0">
                <div className="flex items-center gap-3 flex-wrap mb-1">
                  <h3 className="text-lg font-bold text-indigo-600">{term}</h3>
                  <span className="text-xs bg-slate-100 text-slate-500 px-2 py-0.5 rounded-full font-medium">{category}</span>
                </div>
                <p className="text-sm font-medium text-slate-500 mb-2 italic">{full}</p>
                <p className="text-sm text-slate-700 leading-relaxed">{desc}</p>
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
