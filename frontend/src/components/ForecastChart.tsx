import React from 'react';
import {
  Area,
  ComposedChart,
  Line,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { ForecastResponse } from '../types/electrical';

export const ForecastChart: React.FC<{ data: ForecastResponse | null }> = ({ data }) => {
  if (!data) {
    return <div className="p-6 text-slate-400 text-sm">Loading forecast...</div>;
  }

  const chartData = [
    ...data.history.slice(-10).map((h, i) => ({
      label: `T-${(10 - i) * 5}m`,
      actual: h.active_power_w,
      predicted: null as number | null,
      band: null as [number, number] | null,
    })),
    ...data.forecast.forecasts.map((f) => ({
      label: `+${f.horizon_min}m`,
      actual: null as number | null,
      predicted: f.predicted_w,
      band: [f.lower_w, f.upper_w] as [number, number],
    })),
  ];

  return (
    <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5">
      <div className="flex flex-wrap items-center justify-between gap-2 mb-4">
        <div>
          <h3 className="text-base font-semibold text-sky-400">
            Short-Term Load Forecast ({data.circuit_id})
          </h3>
          <p className="text-xs text-slate-400">{data.forecast.method}</p>
        </div>
        <div className="flex gap-2 text-xs font-mono">
          <span className="px-2 py-1 rounded bg-slate-800 text-slate-200">
            MAE: {data.forecast.validation.mae_w} W
          </span>
          <span className="px-2 py-1 rounded bg-slate-800 text-slate-200">
            RMSE: {data.forecast.validation.rmse_w} W
          </span>
        </div>
      </div>

      <div className="h-64 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <ComposedChart data={chartData}>
            <XAxis dataKey="label" stroke="#94a3b8" fontSize={11} />
            <YAxis stroke="#94a3b8" fontSize={11} unit="W" />
            <Tooltip
              contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', fontSize: 12 }}
            />
            <ReferenceLine
              y={data.forecast.rated_capacity_w}
              stroke="#ef4444"
              strokeDasharray="5 5"
              label={{ value: 'MCB Limit', fill: '#ef4444', fontSize: 11, position: 'insideTopRight' }}
            />
            <Area dataKey="band" fill="#38bdf8" fillOpacity={0.18} stroke="none" name="Uncertainty Band" />
            <Line type="monotone" dataKey="actual" stroke="#38bdf8" strokeWidth={2.5} dot={false} name="Observed (W)" />
            <Line
              type="monotone"
              dataKey="predicted"
              stroke="#f59e0b"
              strokeWidth={2.5}
              strokeDasharray="4 4"
              name="Forecast (W)"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
      <p className="text-[11px] text-slate-500 mt-2">{data.forecast.disclaimer}</p>
    </div>
  );
};
