# RescueNet AI

**AI-Powered Emergency Response and Supply Chain Coordination Platform**

RescueNet AI coordinates disaster relief operations during floods, earthquakes, cyclones, and other major emergencies using a 6-agent Python AI system, live/fallback weather monitoring, interactive Leaflet/OpenStreetMap mapping, smart supply allocation with administrator approval, and simulated GPS vehicle tracking.

---

## Key Features

1. **Multi-Agent AI System (`backend/ai_agents/`)**
   - **Weather Agent**: Monitors weather conditions, rainfall, wind, and storm/flood risk across regions.
   - **Supply Agent**: Inspects inventory across regional depots and matches nearest suppliers with sufficient stock.
   - **Route Agent**: Computes safe delivery routes avoiding blocked roads and active hazard zones.
   - **Vehicle Agent**: Tracks delivery vehicles, updates simulated GPS movement, and manages delivery states (`Pending`, `In Transit`, `Delivered`).
   - **Emergency Agent**: Analyzes incoming requests and automatically classifies priority (`Low`, `Medium`, `High`, `Critical`).
   - **Coordinator Agent**: Orchestrates all specialist agents, prevents duplicate allocations/shortages, and generates dispatch proposals requiring **Administrator approval**.
   - Supports optional LLM API (`OPENAI_API_KEY` or `GEMINI_API_KEY`) with a full deterministic **rule-based fallback**.

2. **Interactive Emergency Map (Leaflet + OpenStreetMap)**
   - Color-coded emergency sites, supplier depots, live-updating vehicles, blocked roads/hazard polygons, and safe detour route polylines.

3. **Live Weather Monitoring**
   - Uses the free **Open-Meteo API** when internet access is available and clearly labels data as `Live API (Open-Meteo)` or `Simulated Weather (Offline Fallback)` when offline.

4. **Role-Based Access Control**
   - **Admin**: Full platform control, dispatch approval/rejection, hazard & vehicle management, AI coordinator triggers.
   - **Supplier**: Manage depot supplies, view incoming supply requests & low-stock alerts.
   - **Relief Worker**: Submit emergency requests, monitor map, weather alerts, and delivery status.

---

## Quick Start

### 1. Run Backend + Prebuilt Frontend (Recommended)
```bash
python run.py
```
Then open **http://127.0.0.1:8000** in your browser.

> On Windows if `python` is not on PATH, use:
> `C:\Users\vijay\AppData\Local\Programs\Python\Python312\python.exe run.py`

### 2. Demo Accounts (Password for all: `rescue123`)
- **Admin**: `admin@rescuenet.ai`
- **Supplier**: `supplier@rescuenet.ai`
- **Relief Worker**: `worker@rescuenet.ai`

### 3. Optional Environment Variables
Copy `.env.example` to `.env` if you want to enable an optional LLM API or PostgreSQL connection string:
- `GEMINI_API_KEY` or `OPENAI_API_KEY` (optional — rule-based AI engine works out-of-the-box)
- `OPENWEATHER_API_KEY` (optional — uses free Open-Meteo API by default, with simulated fallback)
- `DATABASE_URL` (defaults to local SQLite `backend/rescuenet.db`)

### 4. Frontend Development Mode (Optional)
If you want to edit the React source in `frontend/src/` with hot reload:
```bash
cd frontend
npm install
npm run dev
```
And build the production bundle served by FastAPI:
```bash
npm run build
```
