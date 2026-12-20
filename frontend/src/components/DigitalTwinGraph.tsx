import React from 'react';
import { Circuit, RiskLevel, TelemetryFrame } from '../types/electrical';

interface Props {
  buildingName: string;
  circuits: Circuit[];
  telemetryMap: Record<string, TelemetryFrame>;
  selectedCircuitId: string;
  onSelectCircuit: (id: string) => void;
}

const riskColor: Record<RiskLevel, string> = {
  NORMAL: '#22c55e',
  ELEVATED: '#f59e0b',
  HIGH: '#f97316',
  CRITICAL: '#ef4444',
};

const riskBadgeClass: Record<RiskLevel, string> = {
  NORMAL: 'bg-emerald-500/20 text-emerald-400 border-emerald-500/40',
  ELEVATED: 'bg-amber-500/20 text-amber-400 border-amber-500/40',
  HIGH: 'bg-orange-500/20 text-orange-400 border-orange-500/40',
  CRITICAL: 'bg-red-500/20 text-red-400 border-red-500/40 animate-pulse',
};

export const DigitalTwinGraph: React.FC<Props> = ({
  buildingName,
  circuits,
  telemetryMap,
  selectedCircuitId,
  onSelectCircuit,
}) => {
  const totalKw = Object.values(telemetryMap)
    .reduce((acc, f) => acc + f.active_power_w, 0) / 1000;

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5">
      <div className="flex items-center justify-between mb-4">
        <div>
          <h2 className="text-lg font-semibold text-sky-400">Live Electrical Digital Twin</h2>
          <p className="text-xs text-slate-400">Click any circuit node to inspect electrical parameters</p>
        </div>
        <span className="text-xs px-2.5 py-1 rounded bg-sky-500/10 text-sky-300 border border-sky-500/30">
          {buildingName} • {totalKw.toFixed(2)} kW Total
        </span>
      </div>

      <svg viewBox="0 0 800 130" className="w-full h-28 mb-2">
        <rect x="275" y="6" width="250" height="44" rx="8" fill="#0f172a" stroke="#38bdf8" strokeWidth="2" />
        <text x="400" y="25" textAnchor="middle" fill="#e2e8f0" fontSize="12" fontWeight="600">
          MAIN DISTRIBUTION BOARD (400V 3-Phase)
        </text>
        <text x="400" y="41" textAnchor="middle" fill="#38bdf8" fontSize="11">
          Est. Demand: {totalKw.toFixed(2)} kW
        </text>

        {circuits.map((c, idx) => {
          const xTarget = 100 + idx * 200;
          const frame = telemetryMap[c.circuit_id];
          const risk = frame?.risk_level ?? 'NORMAL';
          const color = riskColor[risk];
          const fast = risk === 'HIGH' || risk === 'CRITICAL';
          return (
            <g key={c.circuit_id}>
              <path
                d={`M 400 50 L 400 82 L ${xTarget} 82 L ${xTarget} 125`}
                fill="none"
                stroke={color}
                strokeWidth={fast ? 3.5 : 2.5}
                className={fast ? 'animate-power-flow-fast' : 'animate-power-flow'}
              />
              <circle cx={xTarget} cy="122" r="4.5" fill={color} />
            </g>
          );
        })}
      </svg>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        {circuits.map((c) => {
          const f = telemetryMap[c.circuit_id];
          const risk = f?.risk_level ?? 'NORMAL';
          const selected = c.circuit_id === selectedCircuitId;
          return (
            <button
              key={c.circuit_id}
              onClick={() => onSelectCircuit(c.circuit_id)}
              className={`text-left p-4 rounded-lg border transition-all ${
                selected
                  ? 'bg-slate-800 border-sky-400 ring-1 ring-sky-400/50'
                  : 'bg-slate-950/70 border-slate-800 hover:border-slate-600'
              }`}
            >
              <div className="flex items-center justify-between gap-2 mb-2">
                <span className="text-xs font-mono text-slate-400">{c.circuit_id}</span>
                <span className={`text-[10px] font-semibold px-2 py-0.5 rounded border ${riskBadgeClass[risk]}`}>
                  {risk}
                </span>
              </div>
              <div className="text-sm font-medium text-slate-100 truncate">{c.name}</div>
              <div className="text-xs text-slate-400 mb-3">
                MCB: {c.rated_current_a}A • {c.phase_type}
              </div>

              <div className="flex justify-between text-xs mb-1">
                <span className="text-slate-400">Utilization</span>
                <span className="font-mono font-semibold text-slate-100">
                  {f ? `${f.utilization_pct}%` : '--'}
                </span>
              </div>
              <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden mb-3">
                <div
                  className="h-full transition-all duration-500"
                  style={{
                    width: `${Math.min(100, f?.utilization_pct ?? 0)}%`,
                    backgroundColor: riskColor[risk],
                  }}
                />
              </div>

              <div className="grid grid-cols-2 gap-1 text-[11px] font-mono text-slate-300">
                <div>{f ? `${f.active_power_w} W` : '--'}</div>
                <div className="text-right">{f ? `${f.current_a} A` : '--'}</div>
                <div className="text-slate-400">{f ? `${f.voltage_v} V` : '--'}</div>
                <div className="text-right text-slate-400">PF {f ? f.power_factor : '--'}</div>
              </div>
            </button>
          );
        })}
      </div>
    </div>
  );
};
