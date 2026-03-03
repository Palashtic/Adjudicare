import { useState, useEffect } from 'react';
import {
  BarChart, Bar, PieChart, Pie, Cell, ResponsiveContainer,
  XAxis, YAxis, Tooltip, CartesianGrid, Legend
} from 'recharts';
import {
  FileText, DollarSign, ShieldCheck, AlertTriangle,
  TrendingUp, Percent, Users, Activity
} from 'lucide-react';
import { api } from '../services/api';
import KPICard from '../components/KPICard';
import PageHeader from '../components/PageHeader';

const fmt = (n) => n?.toLocaleString('en-US') ?? '0';
const fmtUSD = (n) => `$${(n || 0).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
const fmtPct = (n) => `${((n || 0) * 100).toFixed(1)}%`;

const PIE_COLORS = ['#10b981', '#ef4444', '#f59e0b', '#6366f1', '#06b6d4'];
const BAR_COLORS = ['#2563eb', '#7c3aed', '#06b6d4', '#10b981', '#f59e0b', '#ef4444', '#ec4899', '#64748b'];

export default function Dashboard() {
  const [dash, setDash] = useState(null);
  const [kpis, setKpis] = useState(null);
  const [financial, setFinancial] = useState(null);
  const [utilization, setUtilization] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.getDashboard(),
      api.getKPIs(),
      api.getFinancial(),
      api.getUtilization(),
    ])
      .then(([d, k, f, u]) => {
        setDash(d);
        setKpis(k);
        setFinancial(f);
        setUtilization(u);
      })
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center h-full">
        <div className="animate-pulse text-slate-400">Loading dashboard...</div>
      </div>
    );
  }

  const statusPie = dash ? [
    { name: 'Approved', value: dash.approved, color: '#10b981' },
    { name: 'Denied', value: dash.denied, color: '#ef4444' },
    { name: 'Pending', value: dash.pending, color: '#f59e0b' },
  ].filter(s => s.value > 0) : [];

  const waterfall = financial ? [
    { name: 'Charged', amount: financial.total_charged },
    { name: 'Discount', amount: -financial.network_discount },
    { name: 'Allowed', amount: financial.total_allowed },
    { name: 'Deductible', amount: -financial.member_deductibles },
    { name: 'Copays', amount: -financial.member_copays },
    { name: 'Coinsurance', amount: -financial.member_coinsurance },
    { name: 'Plan Paid', amount: financial.total_paid },
  ] : [];

  const utilData = Array.isArray(utilization) ? utilization : utilization?.data || [];

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Executive Dashboard"
        subtitle="Real-time claims adjudication metrics across 100K+ claims"
      />

      {/* KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <KPICard
          title="Total Claims"
          value={fmt(dash?.total_claims)}
          subtitle={`${fmt(dash?.approved)} approved`}
          icon={FileText}
          color="blue"
        />
        <KPICard
          title="Total Charged"
          value={fmtUSD(dash?.total_charged)}
          subtitle={`Allowed: ${fmtUSD(dash?.total_allowed)}`}
          icon={DollarSign}
          color="green"
        />
        <KPICard
          title="Savings Rate"
          value={fmtPct(dash?.savings_rate)}
          subtitle={`Plan savings: ${fmtPct(financial?.plan_savings_pct)}`}
          icon={TrendingUp}
          color="purple"
          trend="up"
        />
        <KPICard
          title="Avg Fraud Score"
          value={(dash?.avg_fraud_score || 0).toFixed(4)}
          subtitle="ML + Heuristic"
          icon={ShieldCheck}
          color="cyan"
        />
      </div>

      {/* Second KPI Row */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        <KPICard
          title="First-Pass Rate"
          value={fmtPct(kpis?.first_pass_rate)}
          icon={Activity}
          color="green"
        />
        <KPICard
          title="Denial Rate"
          value={fmtPct(kpis?.denial_rate)}
          icon={AlertTriangle}
          color="red"
        />
        <KPICard
          title="Clean Claim Rate"
          value={fmtPct(kpis?.clean_claim_rate)}
          icon={Percent}
          color="blue"
        />
        <KPICard
          title="Avg Turnaround"
          value={`${(kpis?.avg_turnaround_hours || 0).toFixed(1)}h`}
          icon={Users}
          color="amber"
        />
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
        {/* Claims Status Pie */}
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Claims by Status</h3>
          <ResponsiveContainer width="100%" height={220}>
            <PieChart>
              <Pie
                data={statusPie}
                cx="50%"
                cy="50%"
                innerRadius={55}
                outerRadius={85}
                paddingAngle={3}
                dataKey="value"
              >
                {statusPie.map((entry, i) => (
                  <Cell key={i} fill={entry.color} />
                ))}
              </Pie>
              <Tooltip formatter={(v) => fmt(v)} />
              <Legend />
            </PieChart>
          </ResponsiveContainer>
        </div>

        {/* Financial Waterfall */}
        <div className="bg-white rounded-xl border border-slate-200 p-5 lg:col-span-2">
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Financial Waterfall</h3>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={waterfall} margin={{ top: 5, right: 20, bottom: 5, left: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1e6).toFixed(0)}M`} />
              <Tooltip formatter={(v) => fmtUSD(Math.abs(v))} />
              <Bar dataKey="amount" radius={[4, 4, 0, 0]}>
                {waterfall.map((entry, i) => (
                  <Cell key={i} fill={entry.amount >= 0 ? '#2563eb' : '#ef4444'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Utilization */}
      <div className="bg-white rounded-xl border border-slate-200 p-5">
        <h3 className="text-sm font-semibold text-slate-700 mb-4">Utilization by Service Category</h3>
        <ResponsiveContainer width="100%" height={280}>
          <BarChart data={utilData} margin={{ top: 5, right: 20, bottom: 5, left: 20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
            <XAxis dataKey="category" tick={{ fontSize: 11 }} />
            <YAxis yAxisId="left" tick={{ fontSize: 11 }} />
            <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1e6).toFixed(0)}M`} />
            <Tooltip formatter={(v, name) => name === 'total_paid' ? fmtUSD(v) : fmt(v)} />
            <Legend />
            <Bar yAxisId="left" dataKey="line_count" name="Claim Lines" fill="#2563eb" radius={[3, 3, 0, 0]} />
            <Bar yAxisId="right" dataKey="total_paid" name="Total Paid" fill="#10b981" radius={[3, 3, 0, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
