import { useState } from 'react';
import { Search, FileText, Users, Building2 } from 'lucide-react';
import { api } from '../services/api';
import PageHeader from '../components/PageHeader';

const entityIcons = {
  claim: FileText,
  member: Users,
  provider: Building2,
};

const entityColors = {
  claim: 'bg-blue-50 text-blue-600',
  member: 'bg-emerald-50 text-emerald-600',
  provider: 'bg-purple-50 text-purple-600',
};

export default function SearchPage() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setLoading(true);
    try {
      const data = await api.search(query.trim(), null, 30);
      setResults(data);
    } catch (err) {
      setResults({ total_results: 0, results: [], error: err.message });
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="p-6 lg:p-8 max-w-[1200px] mx-auto">
      <PageHeader
        title="Search"
        subtitle="Search across claims, members, and providers"
      />

      {/* Search Form */}
      <form onSubmit={handleSearch} className="mb-8">
        <div className="relative">
          <Search className="absolute left-4 top-1/2 transform -translate-y-1/2 w-5 h-5 text-slate-400" />
          <input
            type="text"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search by name, ID, NPI, ICD-10, CPT code..."
            className="w-full pl-12 pr-4 py-4 bg-white border border-slate-300 rounded-xl text-base focus:ring-2 focus:ring-blue-500 focus:border-blue-500 outline-none shadow-sm"
          />
          <button
            type="submit"
            disabled={loading}
            className="absolute right-2 top-1/2 transform -translate-y-1/2 bg-blue-600 hover:bg-blue-700 text-white px-5 py-2 rounded-lg text-sm font-medium transition-colors"
          >
            {loading ? 'Searching...' : 'Search'}
          </button>
        </div>
      </form>

      {/* Results */}
      {results && (
        <div>
          <p className="text-sm text-slate-500 mb-4">
            {results.total_results} result{results.total_results !== 1 ? 's' : ''} for "{query}"
          </p>

          {results.error && (
            <div className="bg-red-50 text-red-700 rounded-lg p-3 text-sm mb-4">{results.error}</div>
          )}

          <div className="space-y-3">
            {results.results?.map((hit, i) => {
              const Icon = entityIcons[hit.entity_type] || FileText;
              const colorCls = entityColors[hit.entity_type] || 'bg-slate-100 text-slate-600';

              return (
                <div key={i} className="bg-white rounded-xl border border-slate-200 p-4 hover:shadow-md transition-shadow">
                  <div className="flex items-start gap-4">
                    <div className={`p-2 rounded-lg ${colorCls}`}>
                      <Icon className="w-5 h-5" />
                    </div>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-3 mb-1">
                        <span className="text-xs uppercase font-semibold text-slate-400">
                          {hit.entity_type}
                        </span>
                        <span className="font-mono text-xs text-blue-600">{hit.entity_id}</span>
                      </div>
                      <h4 className="text-sm font-semibold text-slate-800">{hit.display_name}</h4>
                      <p className="text-xs text-slate-500 mt-0.5">
                        Matched on: <span className="font-medium">{hit.match_field}</span>
                      </p>
                      {hit.preview && (
                        <div className="flex flex-wrap gap-3 mt-2">
                          {Object.entries(hit.preview).map(([k, v]) => (
                            <span key={k} className="text-xs text-slate-500">
                              <span className="text-slate-400">{k}:</span> {String(v)}
                            </span>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              );
            })}
          </div>

          {results.total_results === 0 && !results.error && (
            <div className="text-center py-12 text-slate-400">
              <Search className="w-12 h-12 mx-auto mb-3 opacity-30" />
              <p>No results found for "{query}"</p>
            </div>
          )}
        </div>
      )}

      {!results && (
        <div className="text-center py-16 text-slate-400">
          <Search className="w-16 h-16 mx-auto mb-4 opacity-20" />
          <p className="text-lg">Search across the entire platform</p>
          <p className="text-sm mt-1">Try: "Smith", "99214", "J06.9", a claim ID, or NPI</p>
        </div>
      )}
    </div>
  );
}
