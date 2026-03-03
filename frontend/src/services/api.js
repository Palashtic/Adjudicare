const BASE = '/api/v1';

async function request(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options.headers },
    ...options,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || JSON.stringify(err));
  }
  return res.json();
}

export const api = {
  // Dashboard & Analytics
  getDashboard: (from, to) => {
    const params = new URLSearchParams();
    if (from) params.set('date_from', from);
    if (to) params.set('date_to', to);
    return request(`/analytics/dashboard?${params}`);
  },
  getKPIs: () => request('/analytics/kpis'),
  getFinancial: () => request('/analytics/financial'),
  getTrends: (period = 'monthly', months = 12) =>
    request(`/analytics/trends?period=${period}&months_back=${months}`),
  getDenials: () => request('/analytics/denials'),
  getUtilization: () => request('/analytics/utilization'),
  getProviderLeaderboard: (limit = 20) =>
    request(`/analytics/providers/leaderboard?limit=${limit}`),
  getPlanComparison: () => request('/analytics/plans/comparison'),

  // Claims
  listClaims: (limit = 50) => request(`/claims/?limit=${limit}`),
  getClaim: (id) => request(`/claims/${id}`),
  getClaimReasoning: (id) => request(`/claims/${id}/reasoning`),
  submitClaim: (data) =>
    request('/claims/', { method: 'POST', body: JSON.stringify(data) }),
  getClaimsSummary: () => request('/claims/summary'),

  // Members
  listMembers: (limit = 50) => request(`/members/?limit=${limit}`),
  getMember: (id) => request(`/members/${id}`),
  checkEligibility: (id, date) =>
    request(`/members/${id}/eligibility?service_date=${date}`),

  // Providers
  listProviders: (limit = 50) => request(`/providers/?limit=${limit}`),
  getProvider: (npi) => request(`/providers/${npi}`),

  // EOB
  getEOB: (id) => request(`/eob/${id}`),
  getMemberEOBs: (memberId) => request(`/eob/member/${memberId}`),

  // Search
  search: (query, types, limit = 20) => {
    const params = new URLSearchParams({ query, limit });
    if (types) params.set('entity_types', types);
    return request(`/search/?${params}`);
  },

  // Admin
  getUsers: () => request('/admin/users'),
  getQueueStats: () => request('/admin/queue/stats'),
  getQueueItems: (status) => {
    const params = status ? `?status=${status}` : '';
    return request(`/admin/queue/items${params}`);
  },
  getAuditLogs: (params = {}) => {
    const qs = new URLSearchParams(params);
    return request(`/admin/audit?${qs}`);
  },
};
