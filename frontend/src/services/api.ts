const API_BASE = 'http://localhost:8000/api/v1';
export const WS_BASE = 'ws://localhost:8000/ws/telemetry';

export async function fetchBuildings() {
  const res = await fetch(`${API_BASE}/buildings`);
  if (!res.ok) throw new Error('Failed to load buildings');
  return res.json();
}

export async function fetchBuildingNetwork(buildingId: string) {
  const res = await fetch(`${API_BASE}/buildings/${buildingId}/network`);
  if (!res.ok) throw new Error('Failed to load network');
  return res.json();
}

export async function fetchAlerts(buildingId: string) {
  const res = await fetch(`${API_BASE}/alerts?building_id=${buildingId}`);
  if (!res.ok) throw new Error('Failed to load alerts');
  return res.json();
}

export async function fetchCircuitForecast(circuitId: string) {
  const res = await fetch(`${API_BASE}/circuits/${circuitId}/forecast`);
  if (!res.ok) throw new Error('Failed to load forecast');
  return res.json();
}

export async function controlSimulation(action: 'play' | 'pause' | 'reset') {
  const res = await fetch(`${API_BASE}/simulation/control`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action }),
  });
  return res.json();
}

export async function injectEvent(building_id: string, event_type: string) {
  const res = await fetch(`${API_BASE}/simulation/events`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ building_id, event_type }),
  });
  return res.json();
}

export async function runWhatIf(
  building_id: string,
  circuit_id: string,
  appliance_changes: Record<string, boolean>
) {
  const res = await fetch(`${API_BASE}/what-if/run`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ building_id, circuit_id, appliance_changes }),
  });
  return res.json();
}

export async function fetchAIExplanation(building_id: string, circuit_id: string, question?: string) {
  const res = await fetch(`${API_BASE}/ai/explain`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ building_id, circuit_id, question }),
  });
  if (!res.ok) throw new Error('Failed to get AI explanation');
  return res.json();
}

export async function fetchReportsHistory() {
  const res = await fetch(`${API_BASE}/reports/history`);
  if (!res.ok) throw new Error('Failed to load reports');
  return res.json();
}
