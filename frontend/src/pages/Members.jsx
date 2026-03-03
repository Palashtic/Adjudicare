import { useState, useEffect } from 'react';
import { Users, CheckCircle, XCircle } from 'lucide-react';
import { api } from '../services/api';
import PageHeader from '../components/PageHeader';
import DataTable from '../components/DataTable';
import StatusBadge from '../components/StatusBadge';

export default function Members() {
  const [members, setMembers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState(null);
  const [eligibility, setEligibility] = useState(null);

  useEffect(() => {
    api.listMembers(100).then(setMembers).finally(() => setLoading(false));
  }, []);

  const checkEligibility = async (member) => {
    setSelected(member);
    try {
      const result = await api.checkEligibility(member.id, '2026-02-20');
      setEligibility(result);
    } catch (err) {
      setEligibility({ error: err.message });
    }
  };

  const columns = [
    { key: 'id', label: 'Member ID', render: (v) => (
      <span className="font-mono text-xs text-blue-600">{v}</span>
    )},
    { key: 'first_name', label: 'Name', render: (_, row) => (
      <span className="font-medium">{row.first_name} {row.last_name}</span>
    )},
    { key: 'date_of_birth', label: 'DOB' },
    { key: 'gender', label: 'Gender' },
    { key: 'plan_id', label: 'Plan', render: (v) => (
      <span className="text-xs bg-blue-50 text-blue-700 px-2 py-0.5 rounded-md font-medium">{v}</span>
    )},
    { key: 'effective_date', label: 'Effective' },
    { key: 'city', label: 'City', render: (v, row) => `${v || ''}, ${row.state || ''}` },
    { key: 'is_active', label: 'Status', render: (v) => (
      <StatusBadge status={v ? 'active' : 'terminated'} />
    )},
  ];

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Members"
        subtitle={`${members.length} members loaded`}
      />

      {/* Eligibility Check */}
      {selected && (
        <div className="bg-white rounded-xl border border-slate-200 p-5 mb-6">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-semibold text-slate-700">
              Eligibility Check: {selected.first_name} {selected.last_name}
            </h3>
            <button onClick={() => { setSelected(null); setEligibility(null); }}
              className="text-xs text-slate-400 hover:text-slate-600">Close</button>
          </div>
          {eligibility && !eligibility.error ? (
            <div className="flex items-center gap-6">
              <div className="flex items-center gap-2">
                {eligibility.is_eligible ? (
                  <CheckCircle className="w-5 h-5 text-emerald-500" />
                ) : (
                  <XCircle className="w-5 h-5 text-red-500" />
                )}
                <span className={`font-semibold ${eligibility.is_eligible ? 'text-emerald-700' : 'text-red-700'}`}>
                  {eligibility.is_eligible ? 'Eligible' : 'Not Eligible'}
                </span>
              </div>
              <div className="text-sm text-slate-600">
                Plan: <span className="font-medium">{eligibility.plan_name}</span>
              </div>
              <div className="text-sm text-slate-600">
                Effective: <span className="font-medium">{eligibility.effective_date}</span>
              </div>
              {eligibility.reason && (
                <div className="text-sm text-red-600">{eligibility.reason}</div>
              )}
            </div>
          ) : eligibility?.error ? (
            <div className="text-sm text-red-600">{eligibility.error}</div>
          ) : (
            <div className="text-sm text-slate-400 animate-pulse">Checking...</div>
          )}
        </div>
      )}

      {/* Members Table */}
      <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
        {loading ? (
          <div className="p-12 text-center text-slate-400 animate-pulse">Loading members...</div>
        ) : (
          <DataTable columns={columns} data={members} onRowClick={checkEligibility} />
        )}
      </div>
    </div>
  );
}
