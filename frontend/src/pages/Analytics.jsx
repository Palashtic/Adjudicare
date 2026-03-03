import { useState, useEffect } from 'react';
import {
  LineChart, Line, BarChart, Bar, PieChart, Pie, Cell,
  ResponsiveContainer, XAxis, YAxis, Tooltip, CartesianGrid, Legend
} from 'recharts';
import { BarChart3 } from 'lucide-react';
import { api } from '../services/api';
import PageHeader from '../components/PageHeader';

const fmtUSD = (n) => `$${(n || 0).toLocaleString('en-US', { minimumFractionDigits: 0, maximumFractionDigits: 0 })}`;
const COLORS = ['#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#06b6d4', '#ec4899', '#64748b'];

export default function Analytics() {
  const [trends, setTrends] = useState([]);
  const [denials, setDenials] = useState([]);
  const [utilization, setUtilization] = useState([]);
  const [plans, setPlans] = useState([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState('trends');

  useEffect(() => {
    Promise.all([
      api.getTrends('monthly', 12),
      api.getDenials(),
      api.getUtilization(),
      api.getPlanComparison(),
    ])
      .then(([t, d, u, p]) => {
        const tData = Array.isArray(t) ? t : t?.data || [];
        setTrends(tData);
        const dData = Array.isArray(d) ? d : d?.data || [];
        setDenials(dData);
        const uData = Array.isArray(u) ? u : u?.data || [];
        setUtilization(uData);
        const pData = Array.isArray(p) ? p : p?.data || [];
        setPlans(pData);
      })
      .finally(() => setLoading(false));
  }, []);

  const tabs = [
    { key: 'trends', label: 'Claims Trends' },
    { key: 'denials', label: 'Denial Analysis' },
    { key: 'utilization', label: 'Utilization' },
    { key: 'plans', label: 'Plan Comparison' },
  ];

  if (loading) {
    return (
      <div className="p-8 flex items-center justify-center h-full">
        <div className="animate-pulse text-slate-400">Loading analytics...</div>
      </div>
    );
  }

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Analytics"
        subtitle="Deep insights into claims, denials, utilization, and plan performance"
      />

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-slate-100 rounded-lg p-1 w-fit">
        {tabs.map((t) => (
          <button
            key={t.key}
            onClick={() => setTab(t.key)}
            className={`px-4 py-2 rounded-md text-sm font-medium transition-colors ${
              tab === t.key ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-800'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Trends Tab */}
      {tab === 'trends' && (
        <div className="space-y-6">
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-700 mb-4">Monthly Claims Volume & Cost</h3>
            <ResponsiveContainer width="100%" height={350}>
              <LineChart data={trends} margin={{ top: 5, right: 30, bottom: 5, left: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="left" tick={{ fontSize: 11 }} />
                <YAxis yAxisId="right" orientation="right" tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1e6).toFixed(1)}M`} />
                <Tooltip formatter={(v, name) => name === 'Amount' ? fmtUSD(v) : v?.toLocaleString()} />
                <Legend />
                <Line yAxisId="left" type="monotone" dataKey="count" name="Volume" stroke="#2563eb" strokeWidth={2} dot={{ r: 3 }} />
                <Line yAxisId="right" type="monotone" dataKey="amount" name="Amount" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      )}

      {/* Denials Tab */}
      {tab === 'denials' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h3 className="text-sm font-semibold text-slate-700 mb-4">Denial Reasons Distribution</h3>
              {denials.length > 0 ? (
                <ResponsiveContainer width="100%" height={320}>
                  <PieChart>
                    <Pie
                      data={denials.filter(d => d.reason && d.reason !== 'nan' && d.count > 0).slice(0, 9)}
                      cx="50%"
                      cy="50%"
                      outerRadius={110}
                      innerRadius={50}
                      dataKey="count"
                      nameKey="reason"
                      label={({ reason, percentage }) => {
                        const pct = typeof percentage === 'number' && !isNaN(percentage) ? percentage : 0;
                        const label = (reason || 'Unknown').length > 25 ? (reason || 'Unknown').substring(0, 22) + '...' : (reason || 'Unknown');
                        return `${label} (${(pct * 100).toFixed(1)}%)`;
                      }}
                      labelLine={{ stroke: '#94a3b8', strokeWidth: 1 }}
                    >
                      {denials.filter(d => d.reason && d.reason !== 'nan' && d.count > 0).slice(0, 9).map((_, i) => (
                        <Cell key={i} fill={COLORS[i % COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      formatter={(value, name) => [value?.toLocaleString() + ' claims', name]}
                      contentStyle={{ fontSize: 12 }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex items-center justify-center h-[320px] text-slate-400 text-sm">
                  No denial data available
                </div>
              )}
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h3 className="text-sm font-semibold text-slate-700 mb-4">Denial Volume by Reason</h3>
              {denials.length > 0 ? (
                <ResponsiveContainer width="100%" height={320}>
                  <BarChart
                    data={denials.filter(d => d.reason && d.reason !== 'nan' && d.count > 0).slice(0, 9).map(d => ({
                      ...d,
                      short_reason: (d.reason || 'Unknown').length > 20 ? (d.reason || 'Unknown').substring(0, 18) + '...' : (d.reason || 'Unknown'),
                    }))}
                    layout="vertical"
                    margin={{ top: 5, right: 30, bottom: 5, left: 140 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
                    <XAxis type="number" tick={{ fontSize: 11 }} />
                    <YAxis type="category" dataKey="short_reason" tick={{ fontSize: 10 }} width={130} />
                    <Tooltip
                      formatter={(value) => [value?.toLocaleString() + ' claims']}
                      labelFormatter={(label) => label}
                    />
                    <Bar dataKey="count" fill="#ef4444" radius={[0, 4, 4, 0]} name="Denials">
                      {denials.filter(d => d.reason && d.reason !== 'nan' && d.count > 0).slice(0, 9).map((_, i) => (
                        <Cell key={i} fill={COLORS[i % COLORS.length]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className="flex items-center justify-center h-[320px] text-slate-400 text-sm">
                  No denial data available
                </div>
              )}
            </div>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h3 className="text-sm font-semibold text-slate-700 mb-4">Denial Breakdown Detail</h3>
            {denials.length > 0 ? (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="border-b border-slate-200">
                      <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">Reason</th>
                      <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">Count</th>
                      <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">% of Denials</th>
                      <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">Avg Amount</th>
                      <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">Distribution</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {denials.filter(d => d.reason && d.reason !== 'nan').map((d, i) => {
                      const pct = typeof d.percentage === 'number' && !isNaN(d.percentage) ? d.percentage : 0;
                      return (
                        <tr key={i} className="hover:bg-slate-50">
                          <td className="px-4 py-3">
                            <div className="flex items-center gap-2">
                              <div className="w-3 h-3 rounded-full flex-shrink-0" style={{ backgroundColor: COLORS[i % COLORS.length] }} />
                              <span className="font-medium text-slate-800">{d.reason}</span>
                            </div>
                          </td>
                          <td className="px-4 py-3 text-right font-bold">{d.count?.toLocaleString()}</td>
                          <td className="px-4 py-3 text-right font-medium text-blue-600">{(pct * 100).toFixed(1)}%</td>
                          <td className="px-4 py-3 text-right">{fmtUSD(d.avg_amount)}</td>
                          <td className="px-4 py-3 w-40">
                            <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                              <div className="h-full rounded-full" style={{ width: `${Math.max(2, pct * 100)}%`, backgroundColor: COLORS[i % COLORS.length] }} />
                            </div>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="flex items-center justify-center h-48 text-slate-400 text-sm">
                No denial data available
              </div>
            )}
          </div>
        </div>
      )}

      {/* Utilization Tab */}
      {tab === 'utilization' && (
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Service Category Utilization</h3>
          <ResponsiveContainer width="100%" height={400}>
            <BarChart data={utilization} layout="vertical" margin={{ top: 5, right: 30, bottom: 5, left: 100 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis type="number" tick={{ fontSize: 11 }} tickFormatter={(v) => `$${(v / 1e6).toFixed(0)}M`} />
              <YAxis type="category" dataKey="category" tick={{ fontSize: 12 }} width={90} />
              <Tooltip formatter={(v) => fmtUSD(v)} />
              <Bar dataKey="total_paid" fill="#2563eb" radius={[0, 4, 4, 0]} name="Total Paid">
                {utilization.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Plans Tab */}
      {tab === 'plans' && (
        <div className="bg-white rounded-xl border border-slate-200 p-5">
          <h3 className="text-sm font-semibold text-slate-700 mb-4">Plan Performance Comparison</h3>
          {plans.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-slate-200">
                    <th className="px-4 py-3 text-left text-xs font-semibold text-slate-500 uppercase">Plan</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">Claims</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">Total Paid</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">Avg Paid</th>
                    <th className="px-4 py-3 text-right text-xs font-semibold text-slate-500 uppercase">Denial Rate</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {plans.map((p, i) => (
                    <tr key={i} className="hover:bg-slate-50">
                      <td className="px-4 py-3 font-medium">{p.plan_id || p.plan_name}</td>
                      <td className="px-4 py-3 text-right">{p.claims_count?.toLocaleString()}</td>
                      <td className="px-4 py-3 text-right text-emerald-600 font-medium">{fmtUSD(p.total_paid)}</td>
                      <td className="px-4 py-3 text-right">{fmtUSD(p.avg_paid)}</td>
                      <td className="px-4 py-3 text-right">{((p.denial_rate || 0) * 100).toFixed(1)}%</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-slate-400 text-sm">
              No plan comparison data available
            </div>
          )}
        </div>
      )}
    </div>
  );
}
