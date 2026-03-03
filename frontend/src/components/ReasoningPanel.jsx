import { Brain, CheckCircle, XCircle, AlertTriangle, BarChart3, Target } from 'lucide-react';

const riskColors = {
  low: 'text-emerald-600 bg-emerald-50',
  moderate: 'text-amber-600 bg-amber-50',
  high: 'text-red-600 bg-red-50',
  critical: 'text-red-800 bg-red-100',
};

export default function ReasoningPanel({ reasoning, loading }) {
  if (loading) {
    return (
      <div className="bg-white rounded-xl border border-slate-200 p-6 animate-pulse">
        <div className="flex items-center gap-2 text-slate-400">
          <Brain className="w-5 h-5" />
          <span>Analyzing claim with ML model...</span>
        </div>
      </div>
    );
  }

  if (!reasoning) return null;

  const r = reasoning;
  const scoreColor = r.overall_score >= 70 ? 'text-emerald-600' : r.overall_score >= 40 ? 'text-amber-600' : 'text-red-600';
  const scoreBg = r.overall_score >= 70 ? 'bg-emerald-500' : r.overall_score >= 40 ? 'bg-amber-500' : 'bg-red-500';

  return (
    <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
      {/* Header */}
      <div className="bg-gradient-to-r from-indigo-600 to-blue-600 px-6 py-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <Brain className="w-6 h-6 text-white" />
            <div>
              <h3 className="text-white font-bold text-sm">Explainable AI Reasoning</h3>
              <p className="text-blue-100 text-xs">GradientBoosting + Rule Engine Analysis</p>
            </div>
          </div>
          <div className="text-right">
            <div className={`text-2xl font-bold text-white`}>{r.overall_score}/100</div>
            <span className={`text-xs px-2 py-0.5 rounded-full ${riskColors[r.risk_level] || 'bg-slate-100'}`}>
              {r.risk_level} risk
            </span>
          </div>
        </div>
      </div>

      <div className="p-6 space-y-6">
        {/* Recommendation + Probabilities */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="text-center p-3 rounded-lg bg-slate-50">
            <div className="text-xs text-slate-500 uppercase font-semibold">Recommendation</div>
            <div className={`text-lg font-bold mt-1 ${r.recommendation === 'approve' ? 'text-emerald-600' : r.recommendation === 'deny' ? 'text-red-600' : 'text-amber-600'}`}>
              {r.recommendation.toUpperCase()}
            </div>
          </div>
          <div className="text-center p-3 rounded-lg bg-slate-50">
            <div className="text-xs text-slate-500 uppercase font-semibold">Confidence</div>
            <div className="text-lg font-bold mt-1">{(r.confidence * 100).toFixed(1)}%</div>
          </div>
          <div className="text-center p-3 rounded-lg bg-emerald-50">
            <div className="text-xs text-emerald-600 uppercase font-semibold">Approval Prob</div>
            <div className="text-lg font-bold mt-1 text-emerald-700">{(r.approval_probability * 100).toFixed(1)}%</div>
          </div>
          <div className="text-center p-3 rounded-lg bg-red-50">
            <div className="text-xs text-red-600 uppercase font-semibold">Denial Prob</div>
            <div className="text-lg font-bold mt-1 text-red-700">{(r.denial_probability * 100).toFixed(1)}%</div>
          </div>
        </div>

        {/* Model Metrics */}
        {r.model_metrics && (
          <div>
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2 flex items-center gap-1.5">
              <BarChart3 className="w-3.5 h-3.5" /> Model Performance
            </h4>
            <div className="grid grid-cols-3 lg:grid-cols-6 gap-2">
              {[
                { label: 'Model', value: r.model_metrics.model_name.replace('Classifier', '') },
                { label: 'R\u00b2 Score', value: r.model_metrics.r2_score.toFixed(4) },
                { label: 'Accuracy', value: (r.model_metrics.accuracy * 100).toFixed(1) + '%' },
                { label: 'Precision', value: (r.model_metrics.precision * 100).toFixed(1) + '%' },
                { label: 'Recall', value: (r.model_metrics.recall * 100).toFixed(1) + '%' },
                { label: 'F1 Score', value: (r.model_metrics.f1_score * 100).toFixed(1) + '%' },
              ].map(({ label, value }) => (
                <div key={label} className="bg-slate-50 rounded-lg px-3 py-2 text-center">
                  <div className="text-[10px] text-slate-400 uppercase">{label}</div>
                  <div className="text-sm font-bold text-slate-800 mt-0.5">{value}</div>
                </div>
              ))}
            </div>
            <div className="text-[10px] text-slate-400 mt-1">
              Trained on {r.model_metrics.training_samples?.toLocaleString()} samples, {r.model_metrics.feature_count} features
            </div>
          </div>
        )}

        {/* Feature Explanations */}
        <div>
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2 flex items-center gap-1.5">
            <Target className="w-3.5 h-3.5" /> Feature Importance & Explanations
          </h4>
          <div className="space-y-1.5">
            {r.feature_explanations?.map((f, i) => (
              <div key={i} className="flex items-center gap-3 py-1.5 px-3 rounded-lg hover:bg-slate-50">
                <div className={`w-1.5 h-8 rounded-full ${f.direction === 'approve' ? 'bg-emerald-400' : 'bg-red-400'}`} />
                <div className="w-24 text-xs font-mono text-slate-500">{f.feature}</div>
                <div className="flex-1">
                  <div className="flex items-center gap-2">
                    <div className="w-32 bg-slate-100 rounded-full h-2 overflow-hidden">
                      <div
                        className={`h-full rounded-full ${f.direction === 'approve' ? 'bg-emerald-400' : 'bg-red-400'}`}
                        style={{ width: `${Math.min(100, Math.abs(f.weight) * 500)}%` }}
                      />
                    </div>
                    <span className="text-xs text-slate-500 w-12 text-right">{(f.weight * 100).toFixed(0)}%</span>
                  </div>
                  <p className="text-xs text-slate-600 mt-0.5">{f.description}</p>
                </div>
                <div className={`text-xs font-mono ${f.contribution > 0 ? 'text-emerald-600' : 'text-red-600'}`}>
                  {f.contribution > 0 ? '+' : ''}{f.contribution.toFixed(3)}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Rule Evaluations */}
        <div>
          <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
            Rule-by-Rule Evaluation ({r.rule_evaluations?.filter(r => r.passed).length}/{r.rule_evaluations?.length} passed)
          </h4>
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-2">
            {r.rule_evaluations?.map((rule, i) => (
              <div key={i} className={`flex items-start gap-2 p-2.5 rounded-lg border ${rule.passed ? 'border-emerald-100 bg-emerald-50/50' : 'border-red-100 bg-red-50/50'}`}>
                {rule.passed ? (
                  <CheckCircle className="w-4 h-4 text-emerald-500 mt-0.5 flex-shrink-0" />
                ) : (
                  <XCircle className="w-4 h-4 text-red-500 mt-0.5 flex-shrink-0" />
                )}
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-semibold text-slate-700">{rule.rule.replace(/_/g, ' ')}</span>
                    <span className="text-[10px] text-slate-400 bg-slate-100 px-1.5 py-0.5 rounded">{rule.category}</span>
                    <span className="text-[10px] text-slate-400 ml-auto">{(rule.weight * 100).toFixed(0)}% weight</span>
                  </div>
                  <p className="text-xs text-slate-500 mt-0.5">{rule.reason}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Similar Claims */}
        {r.similar_claims && r.similar_claims.total_similar > 0 && (
          <div className="bg-slate-50 rounded-lg p-4">
            <h4 className="text-xs font-semibold text-slate-500 uppercase tracking-wide mb-2">
              Similar Claims Analysis ({r.similar_claims.total_similar.toLocaleString()} found)
            </h4>
            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 text-sm">
              <div>
                <span className="text-slate-400 text-xs">Approval Rate</span>
                <div className="font-bold text-slate-800">{(r.similar_claims.approval_rate * 100).toFixed(1)}%</div>
              </div>
              <div>
                <span className="text-slate-400 text-xs">Avg Charged</span>
                <div className="font-bold text-slate-800">${r.similar_claims.avg_charged?.toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
              </div>
              <div>
                <span className="text-slate-400 text-xs">Avg Paid</span>
                <div className="font-bold text-emerald-600">${r.similar_claims.avg_paid?.toLocaleString(undefined, { maximumFractionDigits: 0 })}</div>
              </div>
              <div>
                <span className="text-slate-400 text-xs">Avg Fraud Score</span>
                <div className="font-bold text-slate-800">{r.similar_claims.avg_fraud_score?.toFixed(4)}</div>
              </div>
            </div>
          </div>
        )}

        {/* Summary */}
        <div className="text-xs text-slate-500 border-t border-slate-100 pt-3">
          {r.summary}
        </div>
      </div>
    </div>
  );
}
