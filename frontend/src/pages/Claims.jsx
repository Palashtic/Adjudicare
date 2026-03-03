import { useState, useEffect } from 'react';
import { FileText, Plus, X, Send, Brain } from 'lucide-react';
import { api } from '../services/api';
import PageHeader from '../components/PageHeader';
import DataTable from '../components/DataTable';
import StatusBadge from '../components/StatusBadge';
import ReasoningModal from '../components/ReasoningModal';

const fmtUSD = (n) => `$${(n || 0).toLocaleString('en-US', { minimumFractionDigits: 2 })}`;

export default function Claims() {
  const [claims, setClaims] = useState([]);
  const [loading, setLoading] = useState(true);
  const [showSubmit, setShowSubmit] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [result, setResult] = useState(null);

  const [modalClaimId, setModalClaimId] = useState(null);
  const [reasoning, setReasoning] = useState(null);
  const [reasoningLoading, setReasoningLoading] = useState(false);

  const [form, setForm] = useState({
    member_id: '', provider_npi: '', claim_type: 'professional',
    service_date: '2026-02-20', place_of_service: '11',
    primary_icd10: 'J06.9', secondary_icd10: '',
    cpt_code: '99214', charge_amount: '185.00', quantity: '1',
  });

  useEffect(() => {
    api.listClaims(100).then(setClaims).finally(() => setLoading(false));
  }, []);

  const submitClaim = async () => {
    setSubmitting(true);
    setResult(null);
    try {
      const data = {
        member_id: form.member_id,
        provider_npi: form.provider_npi,
        claim_type: form.claim_type,
        service_date: form.service_date,
        place_of_service: form.place_of_service,
        primary_icd10: form.primary_icd10,
        secondary_icd10: form.secondary_icd10 || undefined,
        lines: [{
          cpt_code: form.cpt_code,
          charge_amount: parseFloat(form.charge_amount),
          quantity: parseInt(form.quantity),
          icd10_pointer: '1',
        }],
      };
      const r = await api.submitClaim(data);
      setResult(r);
      api.listClaims(100).then(setClaims);
    } catch (err) {
      setResult({ error: err.message });
    } finally {
      setSubmitting(false);
    }
  };

  const openReasoning = async (claimId) => {
    setModalClaimId(claimId);
    setReasoningLoading(true);
    setReasoning(null);
    try {
      const r = await api.getClaimReasoning(claimId);
      setReasoning(r);
    } catch (err) {
      setReasoning({ error: err.message });
    } finally {
      setReasoningLoading(false);
    }
  };

  const closeReasoning = () => {
    setModalClaimId(null);
    setReasoning(null);
    setReasoningLoading(false);
  };

  const columns = [
    { key: 'id', label: 'Claim ID', render: (v) => (
      <span className="font-mono text-xs text-blue-600">{v}</span>
    )},
    { key: 'status', label: 'Status', render: (v) => <StatusBadge status={v} /> },
    { key: 'member_id', label: 'Member', render: (v) => (
      <span className="font-mono text-xs">{v}</span>
    )},
    { key: 'service_date', label: 'Service Date' },
    { key: 'primary_icd10', label: 'ICD-10', render: (v) => (
      v ? <span className="font-mono text-xs bg-slate-100 px-1.5 py-0.5 rounded">{v}</span>
        : <span className="text-xs text-slate-300">—</span>
    )},
    { key: 'total_charge_amount', label: 'Charged', align: 'right', render: (v) => (
      <span className="font-medium">{fmtUSD(v)}</span>
    )},
    { key: 'paid_amount', label: 'Paid', align: 'right', render: (v) => (
      <span className="text-emerald-600 font-medium">{fmtUSD(v)}</span>
    )},
    { key: 'fraud_score', label: 'Fraud', align: 'right', render: (v) => {
      const score = v || 0;
      const color = score > 0.5 ? 'text-red-600' : score > 0.3 ? 'text-amber-600' : 'text-slate-500';
      return <span className={`font-mono text-xs ${color}`}>{score.toFixed(3)}</span>;
    }},
    { key: 'actions', label: 'AI', align: 'center', render: (_, row) => (
      <button
        onClick={(e) => { e.stopPropagation(); openReasoning(row.id); }}
        className="p-1.5 rounded-lg text-indigo-500 hover:text-indigo-700 hover:bg-indigo-50 transition-all"
        title="View AI Reasoning"
      >
        <Brain className="w-4 h-4" />
      </button>
    )},
  ];

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Claims"
        subtitle={`${claims.length} claims loaded`}
        actions={
          <button
            onClick={() => { setShowSubmit(!showSubmit); setResult(null); }}
            className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            {showSubmit ? <X className="w-4 h-4" /> : <Plus className="w-4 h-4" />}
            {showSubmit ? 'Cancel' : 'Submit Claim'}
          </button>
        }
      />

      {/* Submit Claim Form */}
      {showSubmit && (
        <div className="bg-white rounded-xl border border-slate-200 p-6 mb-6">
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Submit New Claim</h3>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-4">
            {[
              { key: 'member_id', label: 'Member ID', placeholder: 'MEM-00000007' },
              { key: 'provider_npi', label: 'Provider NPI', placeholder: '3746317213' },
              { key: 'service_date', label: 'Service Date', type: 'date' },
              { key: 'primary_icd10', label: 'Primary ICD-10', placeholder: 'J06.9' },
              { key: 'cpt_code', label: 'CPT Code', placeholder: '99214' },
              { key: 'charge_amount', label: 'Charge ($)', placeholder: '185.00' },
              { key: 'quantity', label: 'Quantity', placeholder: '1' },
              { key: 'place_of_service', label: 'Place of Service', placeholder: '11' },
            ].map(({ key, label, placeholder, type }) => (
              <div key={key}>
                <label className="block text-xs font-medium text-slate-600 mb-1">{label}</label>
                <input
                  type={type || 'text'}
                  value={form[key]}
                  onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                  placeholder={placeholder}
                  className="w-full border border-slate-300 rounded-lg px-3 py-2 text-sm focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none"
                />
              </div>
            ))}
          </div>
          <button
            onClick={submitClaim}
            disabled={submitting || !form.member_id || !form.provider_npi}
            className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 disabled:bg-slate-300 text-white px-5 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            <Send className="w-4 h-4" />
            {submitting ? 'Processing...' : 'Submit & Adjudicate'}
          </button>

          {result && !result.error && (
            <div className="mt-4 bg-slate-50 rounded-lg p-4 border">
              <div className="flex items-center gap-3 mb-3">
                <StatusBadge status={result.status} />
                <span className="font-mono text-sm text-blue-600">{result.claim_id}</span>
              </div>
              <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-sm mb-3">
                <div><span className="text-slate-500">Charged:</span> <span className="font-medium">{fmtUSD(result.total_charges)}</span></div>
                <div><span className="text-slate-500">Allowed:</span> <span className="font-medium">{fmtUSD(result.allowed_amount)}</span></div>
                <div><span className="text-slate-500">Plan Paid:</span> <span className="font-medium text-emerald-600">{fmtUSD(result.plan_paid)}</span></div>
                <div><span className="text-slate-500">Member Owes:</span> <span className="font-medium text-amber-600">{fmtUSD(result.member_responsibility)}</span></div>
              </div>
              <div className="text-xs text-slate-500 space-y-0.5">
                {result.processing_notes?.map((n, i) => <div key={i}>{n}</div>)}
              </div>
            </div>
          )}
          {result?.error && (
            <div className="mt-4 bg-red-50 text-red-700 rounded-lg p-3 text-sm border border-red-200">
              {result.error}
            </div>
          )}
        </div>
      )}

      {/* Claims Table */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-slate-400 animate-pulse">Loading claims...</div>
        ) : (
          <DataTable columns={columns} data={claims} />
        )}
      </div>

      {/* AI Reasoning Modal Popup */}
      {modalClaimId && (
        <ReasoningModal
          reasoning={reasoning}
          loading={reasoningLoading}
          claimId={modalClaimId}
          onClose={closeReasoning}
        />
      )}
    </div>
  );
}
