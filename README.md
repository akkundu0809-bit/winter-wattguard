# WINTER WATTGUARD
**AI-Powered Winter Electrical Safety Digital Twin for College Hostels**

Winter WattGuard is an interactive electrical engineering digital twin built to prevent winter hostel circuit overloads. It models a hostel's electrical distribution network, simulates real-time winter appliance loading, detects overload and thermal-stress risks deterministically, forecasts +15/+30/+60 minute demand, and lets facility managers run What-If load-shedding scenarios—paired with evidence-grounded Amazon Bedrock explanations.

## Quick Start (Local Development)

### 1. Backend
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -v
uvicorn app.main:app --reload --port 8000
```

### 2. Frontend
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. Click **Trigger Winter Peak** to simulate an overload on Circuit A (`H1-C1`), then test **3. Optimized Schedule** in the What-If tab.

## AWS Deployment (Serverless SAM)
```bash
cd infrastructure/aws
sam build
sam deploy --guided
```
