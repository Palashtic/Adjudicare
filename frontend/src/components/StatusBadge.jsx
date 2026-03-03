const statusColors = {
  approved: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  denied: 'bg-red-50 text-red-700 ring-red-600/20',
  pending: 'bg-amber-50 text-amber-700 ring-amber-600/20',
  pending_review: 'bg-amber-50 text-amber-700 ring-amber-600/20',
  submitted: 'bg-blue-50 text-blue-700 ring-blue-600/20',
  flagged_fraud: 'bg-red-50 text-red-700 ring-red-600/20',
  eligible: 'bg-cyan-50 text-cyan-700 ring-cyan-600/20',
  validated: 'bg-indigo-50 text-indigo-700 ring-indigo-600/20',
  active: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  terminated: 'bg-slate-100 text-slate-600 ring-slate-500/20',
  in_network: 'bg-emerald-50 text-emerald-700 ring-emerald-600/20',
  out_of_network: 'bg-red-50 text-red-700 ring-red-600/20',
  gold: 'bg-amber-50 text-amber-700 ring-amber-500/30',
  silver: 'bg-slate-100 text-slate-600 ring-slate-400/30',
  bronze: 'bg-orange-50 text-orange-700 ring-orange-500/30',
};

export default function StatusBadge({ status }) {
  const s = (status || '').toLowerCase().replace(/ /g, '_');
  const cls = statusColors[s] || 'bg-slate-100 text-slate-600 ring-slate-500/20';
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-md text-xs font-semibold ring-1 ring-inset ${cls}`}>
      {(status || '').replace(/_/g, ' ')}
    </span>
  );
}
