import { useState, useEffect } from 'react';
import {
  BarChart, Bar, ResponsiveContainer, XAxis, YAxis, Tooltip, CartesianGrid
} from 'recharts';
import { Building2, Award, TrendingUp } from 'lucide-react';
import { api } from '../services/api';
import PageHeader from '../components/PageHeader';
import DataTable from '../components/DataTable';
import StatusBadge from '../components/StatusBadge';

const fmtUSD = (n) => `$${(n || 0).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;

export default function Providers() {
  const [providers, setProviders] = useState([]);
  const [leaderboard, setLeaderboard] = useState([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState('list');

  useEffect(() => {
    Promise.all([
      api.listProviders(100),
      api.getProviderLeaderboard(15),
    ])
      .then(([p, lb]) => {
        setProviders(p);
        const lbData = Array.isArray(lb) ? lb : lb?.data || [];
        setLeaderboard(lbData);
      })
      .finally(() => setLoading(false));
  }, []);

  const providerColumns = [
    { key: 'npi', label: 'NPI', render: (v) => (
      <span className="font-mono text-xs text-blue-600">{v}</span>
    )},
    { key: 'first_name', label: 'Name', render: (_, row) => (
      <span className="font-medium">
        {row.provider_type === 'facility'
          ? row.organization_name
          : `${row.first_name || ''} ${row.last_name || ''}`}
      </span>
    )},
    { key: 'specialty', label: 'Specialty', render: (v) => (
      <span className="text-xs">{v || 'N/A'}</span>
    )},
    { key: 'provider_type', label: 'Type', render: (v) => (
      <span className="text-xs bg-slate-100 px-2 py-0.5 rounded">{v}</span>
    )},
    { key: 'network_status', label: 'Network', render: (v) => <StatusBadge status={v} /> },
    { key: 'city', label: 'Location', render: (v, row) => `${v || ''}, ${row.state || ''}` },
  ];

  const leaderColumns = [
    { key: 'npi', label: '#', render: (_, row) => {
      const idx = leaderboard.findIndex(l => l.npi === row.npi);
      return <span className="text-xs font-bold text-slate-400">{idx + 1}</span>;
    }},
    { key: 'npi', label: 'NPI', render: (v) => (
      <span className="font-mono text-xs">{v}</span>
    )},
    { key: 'organization_name', label: 'Name', render: (v) => (
      <span className="font-medium text-sm">{v || 'Individual Provider'}</span>
    )},
    { key: 'claims_count', label: 'Claims', align: 'right', render: (v) => (
      <span className="font-medium">{v?.toLocaleString()}</span>
    )},
    { key: 'total_paid', label: 'Total Paid', align: 'right', render: (v) => (
      <span className="font-medium text-emerald-600">{fmtUSD(v)}</span>
    )},
    { key: 'avg_fraud_score', label: 'Avg Fraud', align: 'right', render: (v) => {
      const color = v > 0.3 ? 'text-red-600' : v > 0.2 ? 'text-amber-600' : 'text-slate-500';
      return <span className={`font-mono text-xs ${color}`}>{(v || 0).toFixed(4)}</span>;
    }},
  ];

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Providers"
        subtitle={`${providers.length} providers | ${leaderboard.length} on leaderboard`}
      />

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-slate-100 rounded-lg p-1 w-fit">
        {['list', 'leaderboard'].map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              tab === t ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-800'
            }`}
          >
            {t === 'list' ? 'All Providers' : 'Leaderboard'}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="p-12 text-center text-slate-400 animate-pulse">Loading...</div>
      ) : tab === 'list' ? (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <DataTable columns={providerColumns} data={providers} />
        </div>
      ) : (
        <div className="space-y-6">
          {/* Chart */}
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-700 mb-4">Top Providers by Payment Volume</h3>
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={leaderboard.slice(0, 10)} margin={{ top: 5, right: 20, bottom: 60, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis
                  dataKey="npi"
                  tick={{ fontSize: 10, angle: -35, textAnchor: 'end' }}
                  interval={0}
                  height={80}
                  tickFormatter={(v) => {
                    const p = leaderboard.find(l => l.npi === v);
                    return (p?.organization_name || `NPI ${v}`).substring(0, 20);
                  }}
                />
                <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1e6).toFixed(1)}M`} />
                <Tooltip formatter={(v) => fmtUSD(v)} />
                <Bar dataKey="total_paid" fill="#2563eb" radius={[4, 4, 0, 0]} name="Total Paid" />
              </BarChart>
            </ResponsiveContainer>
          </div>

          {/* Table */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <DataTable columns={leaderColumns} data={leaderboard} />
          </div>
        </div>
      )}
    </div>
  );
}
