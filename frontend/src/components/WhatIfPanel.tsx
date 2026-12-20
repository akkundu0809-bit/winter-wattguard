import React, { useEffect, useState } from 'react';
import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { runWhatIf } from '../services/api';
import { Appliance, WhatIfResult } from '../types/electrical';

interface Props {
  buildingId: string;
  circuitId: string;
  appliances: Appliance[];
}

export const WhatIfPanel: React.FC<Props> = ({ buildingId, circuitId, appliances }) => {
  const circuitApps = appliances.filter((a) => a.circuit_id === circuitId);
  const [toggles, setToggles] = useState<Record<string, boolean>>({});
  const [result, setResult] = useState<WhatIfResult | null>(null);

  useEffect(() => {
    const init: Record<string, boolean> = {};
    circuitApps.forEach((a) => (init[a.appliance_id] = a.is_on));
    setToggles(init);
    execute(init);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [circuitId, buildingId]);

  const execute = async (changes: Record<string, boolean>) => {
    const res = await runWhatIf(buildingId, circuitId, changes);
    setResult(res);
  };

  const applyPreset = (mode: 'peak' | 'simultaneous' | 'optimized') => {
    const next: Record<string, boolean> = {};
    circuitApps.forEach((a) => {
      if (mode === 'peak') next[a.appliance_id] = true;
      else if (mode === 'simultaneous') next[a.appliance_id] = !a.name.includes('Immersion');
      else next[a.appliance_id] = !a.name.includes('Immersion') && !a.name.includes('Kettle');
    });
    setToggles(next);
    execute(next);
  };

  const chartData = result
    ? [
        { metric: 'Load (W)', Baseline: result.baseline.active_power_w, Alternative: result.alternative.active_power_w },
        { metric: 'Util (%)', Baseline: result.baseline.utilization_pct, Alternative: result.alternative.utilization_pct },
      ]
    : [];

  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5">
        <h3 className="text-base font-semibold text-sky-400 mb-1">What-If Appliance Schedule ({circuitId})</h3>
        <p className="text-xs text-slate-400 mb-4">Toggle appliances or pick a winter preset to test load reduction.</p>

        <div className="flex flex-wrap gap-2 mb-4">
          <button onClick={() => applyPreset('peak')} className="text-xs px-3 py-1.5 rounded bg-red-500/20 text-red-300 border border-red-500/40 hover:bg-red-500/30">
            1. Winter Peak
          </button>
          <button onClick={() => applyPreset('simultaneous')} className="text-xs px-3 py-1.5 rounded bg-amber-500/20 text-amber-300 border border-amber-500/40 hover:bg-amber-500/30">
            2. Simultaneous Usage
          </button>
          <button onClick={() => applyPreset('optimized')} className="text-xs px-3 py-1.5 rounded bg-emerald-500/20 text-emerald-300 border border-emerald-500/40 hover:bg-emerald-500/30">
            3. Optimized Schedule
          </button>
        </div>

        <div className="space-y-2">
          {circuitApps.map((app) => (
            <label key={app.appliance_id} className="flex items-center justify-between p-3 rounded-lg bg-slate-950/70 border border-slate-800 cursor-pointer">
              <div>
                <div className="text-sm font-medium text-slate-100">{app.name}</div>
                <div className="text-xs text-slate-400">Room {app.room_id} • PF {app.power_factor}</div>
              </div>
              <input
                type="checkbox"
                checked={!!toggles[app.appliance_id]}
                onChange={(e) => {
                  const updated = { ...toggles, [app.appliance_id]: e.target.checked };
                  setToggles(updated);
                  execute(updated);
                }}
                className="w-4 h-4 accent-sky-400"
              />
            </label>
          ))}
        </div>
      </div>

      <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5">
        <h3 className="text-base font-semibold text-sky-400 mb-4">Before vs. After Comparison</h3>
        {result && (
          <>
            <div className="grid grid-cols-2 gap-3 mb-4 text-xs">
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Baseline Utilization</div>
                <div className="text-xl font-mono font-bold text-red-400">{result.baseline.utilization_pct}%</div>
                <div className="text-slate-400">{result.baseline.current_a} A • V-Drop {result.baseline.voltage_drop_v}V</div>
              </div>
              <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                <div className="text-slate-400">Alternative Utilization</div>
                <div className="text-xl font-mono font-bold text-emerald-400">{result.alternative.utilization_pct}%</div>
                <div className="text-slate-400">{result.alternative.current_a} A • V-Drop {result.alternative.voltage_drop_v}V</div>
              </div>
            </div>

            <div className="h-48 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={chartData}>
                  <XAxis dataKey="metric" stroke="#94a3b8" fontSize={12} />
                  <YAxis stroke="#94a3b8" fontSize={11} />
                  <Tooltip contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155' }} />
                  <Bar dataKey="Baseline" fill="#ef4444" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="Alternative" fill="#22c55e" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
            <p className="text-[11px] text-amber-300/80 mt-3">{result.safety_note}</p>
          </>
        )}
      </div>
    </div>
  );
};
