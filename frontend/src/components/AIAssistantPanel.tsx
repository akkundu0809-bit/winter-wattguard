import React, { useEffect, useState } from 'react';
import { Cloud, ShieldAlert, Sparkles } from 'lucide-react';
import { fetchAIExplanation, fetchReportsHistory } from '../services/api';

interface Props {
  buildingId: string;
  circuitId: string;
}

export const AIAssistantPanel: React.FC<Props> = ({ buildingId, circuitId }) => {
  const [loading, setLoading] = useState(false);
  const [aiData, setAiData] = useState<any>(null);
  const [reportsData, setReportsData] = useState<any>(null);

  const loadReports = () => fetchReportsHistory().then(setReportsData).catch(() => {});

  useEffect(() => {
    loadReports();
  }, [circuitId]);

  const handleExplain = async () => {
    setLoading(true);
    try {
      const res = await fetchAIExplanation(buildingId, circuitId);
      setAiData(res);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h3 className="text-base font-semibold text-sky-400 flex items-center gap-2">
              <Sparkles className="w-4 h-4" /> AI Electrical Safety Agent
            </h3>
            <p className="text-xs text-slate-400">Evidence-grounded explanation for {circuitId}</p>
          </div>
          <button
            onClick={handleExplain}
            disabled={loading}
            className="text-xs px-3 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-semibold disabled:opacity-50"
          >
            {loading ? 'Analyzing...' : 'Explain Current Circuit'}
          </button>
        </div>

        {aiData && (
          <div className="space-y-3 text-xs">
            <div className="flex items-center justify-between text-[11px] font-mono text-slate-400">
              <span>Engine: {aiData.engine}</span>
              <span className="px-2 py-0.5 rounded bg-red-500/20 text-red-300 border border-red-500/40">
                {aiData.explanation.risk_level}
              </span>
            </div>

            <div className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-slate-200 leading-relaxed">
              {aiData.explanation.summary}
            </div>

            <div>
              <div className="font-semibold text-slate-300 mb-1">Supporting Evidence</div>
              <ul className="list-disc pl-4 space-y-1 text-slate-400">
                {aiData.explanation.evidence.map((e: string, i: number) => <li key={i}>{e}</li>)}
              </ul>
            </div>

            <div>
              <div className="font-semibold text-slate-300 mb-1">Recommended Actions</div>
              <ul className="list-disc pl-4 space-y-1 text-emerald-300/90">
                {aiData.explanation.recommended_actions.map((a: string, i: number) => <li key={i}>{a}</li>)}
              </ul>
            </div>

            <div className="flex items-start gap-2 p-3 rounded-lg bg-amber-500/10 border border-amber-500/30 text-amber-300">
              <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
              <span>
                <strong>Human Inspection Required:</strong> Simulated estimate only. Do not treat as a certified electrical safety clearance.
              </span>
            </div>
          </div>
        )}
      </div>

      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 space-y-4">
        <div className="flex items-center justify-between">
          <h3 className="text-base font-semibold text-sky-400 flex items-center gap-2">
            <Cloud className="w-4 h-4" /> AWS Integration & Audit Trail
          </h3>
          <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-800 text-sky-300">
            MODE: {reportsData?.aws_status?.mode ?? 'LOCAL'}
          </span>
        </div>

        {reportsData?.aws_status && (
          <div className="grid grid-cols-2 gap-2 text-xs bg-slate-950 p-3 rounded-lg border border-slate-800 font-mono">
            <div className="text-slate-400">DynamoDB:</div>
            <div className="text-slate-200 truncate">{reportsData.aws_status.dynamodb_table}</div>
            <div className="text-slate-400">S3 Archive:</div>
            <div className="text-slate-200 truncate">{reportsData.aws_status.s3_bucket}</div>
            <div className="text-slate-400">Bedrock:</div>
            <div className="text-slate-200 truncate">{reportsData.aws_status.bedrock_model}</div>
          </div>
        )}

        <div>
          <div className="text-xs font-semibold text-slate-300 mb-2">Recent What-If Simulation Snapshots</div>
          <div className="space-y-2 max-h-60 overflow-y-auto">
            {reportsData?.reports?.length ? (
              reportsData.reports.map((r: any) => (
                <div key={r.report_id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                  <div className="flex justify-between font-mono text-slate-300">
                    <span>{r.report_id} • {r.circuit_id}</span>
                    <span className="text-emerald-400">Delta {r.delta.active_power_w} W</span>
                  </div>
                  <div className="text-[11px] text-slate-500 mt-1 truncate">Storage: {r.storage}</div>
                </div>
              ))
            ) : (
              <p className="text-xs text-slate-500">Run a What-If simulation in Tab 3 to generate an archived report.</p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
