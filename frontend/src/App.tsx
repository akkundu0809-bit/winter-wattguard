import { useEffect, useState } from 'react';
import { Activity, AlertTriangle, Cpu, Pause, Play, Sliders, Zap } from 'lucide-react';
import { AIAssistantPanel } from './components/AIAssistantPanel';
import { DigitalTwinGraph } from './components/DigitalTwinGraph';
import { ForecastChart } from './components/ForecastChart';
import { WhatIfPanel } from './components/WhatIfPanel';
import {
  controlSimulation,
  fetchAlerts,
  fetchBuildingNetwork,
  fetchCircuitForecast,
  injectEvent,
  WS_BASE,
} from './services/api';
import { Building, ForecastResponse, RiskAlert, TelemetryFrame } from './types/electrical';

type Tab = 'twin' | 'forecast' | 'whatif' | 'ai';

export default function App() {
  const [tab, setTab] = useState<Tab>('twin');
  const [buildingId, setBuildingId] = useState('H1');
  const [building, setBuilding] = useState<Building | null>(null);
  const [telemetryMap, setTelemetryMap] = useState<Record<string, TelemetryFrame>>({});
  const [selectedCircuitId, setSelectedCircuitId] = useState('H1-C1');
  const [alerts, setAlerts] = useState<RiskAlert[]>([]);
  const [forecast, setForecast] = useState<ForecastResponse | null>(null);
  const [running, setRunning] = useState(true);

  useEffect(() => {
    fetchBuildingNetwork(buildingId).then((data) => {
      setBuilding(data.building);
      setTelemetryMap(data.latest_telemetry);
      setSelectedCircuitId(`${buildingId}-C1`);
    });
    fetchAlerts(buildingId).then(setAlerts);

    const ws = new WebSocket(`${WS_BASE}/${buildingId}`);
    ws.onmessage = (event) => {
      const msg = JSON.parse(event.data);
      setRunning(msg.running);
      const nextMap: Record<string, TelemetryFrame> = {};
      msg.frames.forEach((f: TelemetryFrame) => (nextMap[f.circuit_id] = f));
      setTelemetryMap(nextMap);
      fetchAlerts(buildingId).then(setAlerts);
    };
    return () => ws.close();
  }, [buildingId]);

  useEffect(() => {
    if (selectedCircuitId) {
      fetchCircuitForecast(selectedCircuitId).then(setForecast).catch(() => {});
    }
  }, [selectedCircuitId, tab]);

  const selectedFrame = telemetryMap[selectedCircuitId];

  return (
    <div className="min-h-screen bg-[#0b1120] text-slate-100">
      <header className="border-b border-slate-800 bg-slate-950/80 px-6 py-3 flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <Zap className="w-6 h-6 text-sky-400" />
          <div>
            <h1 className="text-base font-bold tracking-wide text-white">WINTER WATTGUARD</h1>
            <p className="text-[11px] text-slate-400">Hostel Electrical Safety Digital Twin</p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <select
            value={buildingId}
            onChange={(e) => setBuildingId(e.target.value)}
            className="bg-slate-900 border border-slate-700 rounded-lg px-3 py-1.5 text-xs text-slate-200"
          >
            <option value="H1">H1: Himalaya Boys Hostel</option>
            <option value="H2">H2: Nilgiri Girls Hostel</option>
            <option value="H3">H3: Vindhya PG Block</option>
          </select>

          <button
            onClick={() => controlSimulation(running ? 'pause' : 'play').then((r) => setRunning(r.running))}
            className="flex items-center gap-1.5 text-xs px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700"
          >
            {running ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
            {running ? 'Pause' : 'Resume'}
          </button>

          <button
            onClick={() => injectEvent(buildingId, 'WINTER_PEAK')}
            className="text-xs px-3 py-1.5 rounded-lg bg-red-500/20 text-red-300 border border-red-500/40 hover:bg-red-500/30 font-medium"
          >
            Trigger Winter Peak
          </button>
        </div>
      </header>

      <nav className="border-b border-slate-800 px-6 flex gap-6 text-xs font-medium">
        {[
          { id: 'twin', label: '1. Digital Twin & Live Load', icon: Activity },
          { id: 'forecast', label: '2. Risk & Forecast', icon: AlertTriangle },
          { id: 'whatif', label: '3. What-If Simulator', icon: Sliders },
          { id: 'ai', label: '4. AI Assistant & AWS', icon: Cpu },
        ].map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id as Tab)}
            className={`flex items-center gap-2 py-3 border-b-2 transition-colors ${
              tab === id ? 'border-sky-400 text-sky-400' : 'border-transparent text-slate-400 hover:text-slate-200'
            }`}
          >
            <Icon className="w-4 h-4" />
            {label}
          </button>
        ))}
      </nav>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        {tab === 'twin' && building && (
          <div className="space-y-6">
            <DigitalTwinGraph
              buildingName={building.name}
              circuits={building.circuits}
              telemetryMap={telemetryMap}
              selectedCircuitId={selectedCircuitId}
              onSelectCircuit={setSelectedCircuitId}
            />

            {selectedFrame && (
              <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 grid grid-cols-1 md:grid-cols-3 gap-4">
                <div>
                  <div className="text-xs text-slate-400">Selected Circuit Inspector</div>
                  <div className="text-lg font-semibold text-white">{selectedCircuitId}</div>
                  <div className="text-xs text-sky-400 mt-1">Provenance: {selectedFrame.provenance}</div>
                </div>
                <div className="grid grid-cols-2 gap-2 text-xs font-mono">
                  <div>Voltage: {selectedFrame.voltage_v} V</div>
                  <div>Current: {selectedFrame.current_a} A</div>
                  <div>Active P: {selectedFrame.active_power_w} W</div>
                  <div>Reactive Q: {selectedFrame.reactive_power_var} VAR</div>
                  <div>V-Drop: {selectedFrame.voltage_drop_v} V</div>
                  <div>Thermal Idx: {selectedFrame.thermal_index}</div>
                </div>
                <div>
                  <div className="text-xs text-slate-400 mb-1">Active Winter Appliances</div>
                  <div className="flex flex-wrap gap-1.5">
                    {selectedFrame.active_appliances.map((name) => (
                      <span key={name} className="text-[11px] px-2 py-0.5 rounded bg-slate-800 text-slate-200">
                        {name}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        )}

        {tab === 'forecast' && (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2">
              <ForecastChart data={forecast} />
            </div>
            <div className="bg-slate-900/90 border border-slate-800 rounded-xl p-5 max-h-[420px] overflow-y-auto">
              <h3 className="text-base font-semibold text-amber-400 mb-3">Live Risk Alerts</h3>
              <div className="space-y-2.5">
                {alerts.slice(0, 8).map((a) => (
                  <div key={a.alert_id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 text-xs">
                    <div className="flex justify-between font-semibold mb-1">
                      <span className="text-slate-200">{a.circuit_id} • {a.triggering_rule}</span>
                      <span className="text-red-400">{a.severity}</span>
                    </div>
                    <p className="text-slate-400">{a.evidence[0]}</p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {tab === 'whatif' && building && (
          <WhatIfPanel
            buildingId={buildingId}
            circuitId={selectedCircuitId}
            appliances={building.appliances}
          />
        )}

        {tab === 'ai' && (
          <AIAssistantPanel buildingId={buildingId} circuitId={selectedCircuitId} />
        )}
      </main>
    </div>
  );
}
