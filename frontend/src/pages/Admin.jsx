import { useState, useEffect } from 'react';
import { Shield, Clock, AlertCircle, CheckCircle2, BarChart3, Users, UserCheck, Activity } from 'lucide-react';
import { api } from '../services/api';
import PageHeader from '../components/PageHeader';
import KPICard from '../components/KPICard';
import DataTable from '../components/DataTable';
import StatusBadge from '../components/StatusBadge';

const roleBadgeColors = {
  admin: 'bg-red-100 text-red-700',
  supervisor: 'bg-purple-100 text-purple-700',
  adjuster: 'bg-blue-100 text-blue-700',
  analyst: 'bg-emerald-100 text-emerald-700',
  auditor: 'bg-amber-100 text-amber-700',
  member_services: 'bg-cyan-100 text-cyan-700',
};

export default function Admin() {
  const [queueStats, setQueueStats] = useState(null);
  const [queueItems, setQueueItems] = useState([]);
  const [auditLogs, setAuditLogs] = useState([]);
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [tab, setTab] = useState('users');

  useEffect(() => {
    Promise.all([
      api.getQueueStats().catch(() => null),
      api.getQueueItems().catch(() => []),
      api.getAuditLogs().catch(() => []),
      api.getUsers ? api.getUsers().catch(() => []) : Promise.resolve([]),
    ])
      .then(([qs, qi, al, us]) => {
        setQueueStats(qs);
        const items = Array.isArray(qi) ? qi : qi?.data || qi?.items || [];
        setQueueItems(items);
        const logs = Array.isArray(al) ? al : al?.data || al?.logs || [];
        setAuditLogs(logs);
        const userList = Array.isArray(us) ? us : us?.data || us?.users || [];
        setUsers(userList);
      })
      .finally(() => setLoading(false));
  }, []);

  const userColumns = [
    { key: 'username', label: 'Username', render: (v) => (
      <span className="font-medium text-slate-800">{v}</span>
    )},
    { key: 'full_name', label: 'Full Name', render: (v) => (
      <span className="text-sm">{v}</span>
    )},
    { key: 'role', label: 'Role', render: (v) => (
      <span className={`text-xs px-2 py-0.5 rounded-full font-semibold ${roleBadgeColors[v] || 'bg-slate-100 text-slate-600'}`}>
        {(v || '').replace(/_/g, ' ')}
      </span>
    )},
    { key: 'department', label: 'Department', render: (v) => (
      <span className="text-xs">{v}</span>
    )},
    { key: 'claim_authority_limit', label: 'Authority Limit', align: 'right', render: (v) => (
      <span className="text-sm font-mono font-medium text-emerald-600">${(v || 0).toLocaleString()}</span>
    )},
    { key: 'accuracy_rate', label: 'Accuracy', align: 'right', render: (v) => {
      const rate = v || 0;
      const color = rate >= 0.95 ? 'text-emerald-600' : rate >= 0.90 ? 'text-amber-600' : 'text-red-600';
      return <span className={`text-sm font-bold ${color}`}>{(rate * 100).toFixed(1)}%</span>;
    }},
    { key: 'total_claims_processed', label: 'Claims Done', align: 'right', render: (v) => (
      <span className="text-sm font-medium">{(v || 0).toLocaleString()}</span>
    )},
    { key: 'is_online', label: 'Status', render: (v) => (
      <span className={`flex items-center gap-1 text-xs ${v ? 'text-emerald-600' : 'text-slate-400'}`}>
        <span className={`w-2 h-2 rounded-full ${v ? 'bg-emerald-500' : 'bg-slate-300'}`} />
        {v ? 'Online' : 'Offline'}
      </span>
    )},
  ];

  const queueColumns = [
    { key: 'id', label: 'ID', render: (v) => <span className="font-mono text-xs">#{v}</span> },
    { key: 'claim_id', label: 'Claim', render: (v) => (
      <span className="font-mono text-xs text-blue-600">{(v || '').substring(0, 12)}...</span>
    )},
    { key: 'queue_type', label: 'Type', render: (v) => {
      const colors = {
        fraud_review: 'bg-red-100 text-red-700',
        pend_review: 'bg-amber-100 text-amber-700',
        appeal: 'bg-blue-100 text-blue-700',
        qa_sample: 'bg-emerald-100 text-emerald-700',
      };
      return (
        <span className={`text-xs px-2 py-0.5 rounded-full font-medium ${colors[v] || 'bg-slate-100 text-slate-600'}`}>
          {v?.replace(/_/g, ' ')}
        </span>
      );
    }},
    { key: 'pend_reason', label: 'Reason', render: (v) => (
      <span className="text-xs truncate max-w-[200px] block">{v}</span>
    )},
    { key: 'priority', label: 'Priority', render: (v) => {
      const color = v <= 2 ? 'bg-red-100 text-red-700' : v <= 5 ? 'bg-amber-100 text-amber-700' : 'bg-slate-100 text-slate-600';
      return <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${color}`}>P{v}</span>;
    }},
    { key: 'status', label: 'Status', render: (v) => <StatusBadge status={v} /> },
    { key: 'assigned_to', label: 'Assigned', render: (v) => (
      <span className="text-xs font-medium">{v || <span className="text-slate-300">Unassigned</span>}</span>
    )},
  ];

  const auditColumns = [
    { key: 'id', label: 'ID', render: (v) => <span className="font-mono text-xs">#{v}</span> },
    { key: 'timestamp', label: 'Time', render: (v) => (
      <span className="text-xs">{v ? new Date(v).toLocaleString() : ''}</span>
    )},
    { key: 'event_type', label: 'Event', render: (v) => {
      const colors = {
        claim_action: 'bg-blue-50 text-blue-700',
        phi_access: 'bg-red-50 text-red-700',
        login: 'bg-emerald-50 text-emerald-700',
        logout: 'bg-slate-50 text-slate-700',
        config_change: 'bg-amber-50 text-amber-700',
      };
      return (
        <span className={`text-xs px-2 py-0.5 rounded ${colors[v] || 'bg-slate-50 text-slate-600'}`}>{v}</span>
      );
    }},
    { key: 'actor_id', label: 'Actor', render: (v) => (
      <span className="text-xs font-medium">{v}</span>
    )},
    { key: 'action', label: 'Action', render: (v) => (
      <span className="text-xs">{v}</span>
    )},
    { key: 'resource_type', label: 'Resource', render: (v) => (
      <span className="text-xs bg-slate-100 px-2 py-0.5 rounded">{v}</span>
    )},
    { key: 'resource_id', label: 'Resource ID', render: (v) => (
      <span className="font-mono text-xs text-blue-600">{(v || '').substring(0, 12)}</span>
    )},
    { key: 'description', label: 'Description', render: (v) => (
      <span className="text-xs truncate max-w-[300px] block">{v}</span>
    )},
  ];

  const onlineUsers = users.filter(u => u.is_online).length;
  const totalAuthority = users.reduce((s, u) => s + (u.claim_authority_limit || 0), 0);
  const avgAccuracy = users.length > 0 ? users.reduce((s, u) => s + (u.accuracy_rate || 0), 0) / users.length : 0;

  return (
    <div className="p-6 lg:p-8 max-w-[1600px] mx-auto">
      <PageHeader
        title="Administration"
        subtitle="User management, work queues, roles, and HIPAA audit trail"
      />

      {/* KPI Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <KPICard
          title="Total Users"
          value={users.length}
          icon={Users}
          color="blue"
          subtitle={`${onlineUsers} online now`}
        />
        <KPICard
          title="Queue Items"
          value={queueStats?.total_items?.toLocaleString() || queueItems.length}
          icon={BarChart3}
          color="amber"
          subtitle={`${queueStats?.in_progress || queueItems.filter(q => q.status === 'in_progress').length} in progress`}
        />
        <KPICard
          title="Avg Accuracy"
          value={`${(avgAccuracy * 100).toFixed(1)}%`}
          icon={UserCheck}
          color="green"
        />
        <KPICard
          title="Audit Events"
          value={auditLogs.length}
          icon={Shield}
          color="red"
          subtitle="Last 7 days"
        />
      </div>

      {/* Tabs */}
      <div className="flex gap-1 mb-6 bg-slate-100 rounded-lg p-1 w-fit">
        {[
          { key: 'users', label: 'Users & Roles' },
          { key: 'queue', label: 'Work Queue' },
          { key: 'audit', label: 'Audit Log' },
        ].map((t) => (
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

      {loading ? (
        <div className="p-12 text-center text-slate-400 animate-pulse">Loading...</div>
      ) : (
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          {tab === 'users' ? (
            <DataTable
              columns={userColumns}
              data={users}
              emptyMessage="No users configured"
            />
          ) : tab === 'queue' ? (
            <DataTable
              columns={queueColumns}
              data={queueItems}
              emptyMessage="Work queue is empty — all claims auto-adjudicated"
            />
          ) : (
            <DataTable
              columns={auditColumns}
              data={auditLogs}
              emptyMessage="No audit events recorded yet"
            />
          )}
        </div>
      )}
    </div>
  );
}
