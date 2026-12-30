# SAP EWM Digital Twin & Pareto Optimizer

A digital-twin prototype for warehouse operations that combines demand forecasting, discrete-event simulation, and multi-objective optimization. It models a shift through the SAP Extended Warehouse Management (EWM) workflow and helps operations teams evaluate the trade-off between resource cost and SLA performance.

![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?logo=streamlit&logoColor=white)

## What It Does

- **Forecasts demand** with LightGBM using day-of-week, hour, and promotion inputs.
- **Simulates warehouse activity** with SimPy across picking and packing stages.
- **Prioritizes VIP orders** with priority queues while standard orders use the normal queue.
- **Models equipment reliability** with configurable MTBF and MTTR breakdown cycles.
- **Optimizes resources** with Optuna NSGA-II to find cost/P99-lead-time trade-offs.
- **Visualizes results** in a Streamlit dashboard with Plotly charts and a Pareto frontier.

## Architecture

```text
┌──────────────────────────────────────────┐
│ Streamlit Dashboard + Plotly             │
│ Port 8501                                │
└────────────────────┬─────────────────────┘
                     │ REST / JSON
                     ▼
┌──────────────────────────────────────────┐
│ FastAPI Service                          │
│ Port 8000                                │
│                                          │
│  /api/v1/forecast                        │
│  /api/v1/simulate                        │
│  /api/v1/optimize                        │
└──┬──────────────┬──────────────┬─────────┘
   │              │              │
   ▼              ▼              ▼
LightGBM       SimPy         Optuna
Demand          Priority      NSGA-II
Forecast        Simulation    Pareto Search
```

## How the Simulation Works

1. LightGBM predicts hourly order demand for an eight-hour shift starting at 08:00.
2. The SimPy engine creates warehouse orders at a time-varying arrival rate.
3. Each order enters the picking resource queue, where VIP orders receive priority.
4. The order moves to an automated packing station and releases when packing completes.
5. Packing stations independently enter breakdown cycles based on MTBF and MTTR distributions.
6. The service calculates cost, percentile lead times, SLA breaches, and equipment downtime.

## Quick Start

### Docker Compose

Docker Compose is the recommended way to run the complete application.

```bash
git clone https://github.com/Computationalbiostar/sap-ewm-digital-twin.git
cd sap-ewm-digital-twin
docker compose up --build
```

Open:

- **Dashboard:** <http://localhost:8501>
- **API:** <http://localhost:8000>
- **Interactive API documentation:** <http://localhost:8000/docs>

Stop the services:

```bash
docker compose down
```

### Local Python Setup

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

# Terminal 1: start the API
uvicorn backend.main:app --host 0.0.0.0 --port 8000

# Terminal 2: start the dashboard
API_URL=http://localhost:8000 \
streamlit run frontend/app.py --server.port 8501
```

On Windows, activate the virtual environment with:

```powershell
venv\Scripts\activate
```

## Dashboard

The dashboard provides three groups of controls:

1. **Demand Forecast**: day of week and promotion multiplier.
2. **Resource Group**: pickers, packing stations, and VIP order share.
3. **SLA and Reliability**: SLA target, equipment MTBF, and MTTR.

The **Digital Twin Simulation** tab shows completed orders, P99 lead time, SLA breach rate, breakdowns, shift cost, forecasted demand, and VIP versus standard lead-time distributions.

The **NSGA-II Pareto Optimization** tab compares total shift cost against P99 lead time. Each Pareto point represents a resource configuration on the cost/service trade-off frontier.

## REST API

### Health Check

```http
GET /health
```

```json
{"status": "healthy"}
```

### Forecast Demand

```http
POST /api/v1/forecast
Content-Type: application/json

{
  "day_of_week": 1,
  "promo_multiplier": 1.2,
  "shift_hours": 8
}
```

### Run a Simulation

```http
POST /api/v1/simulate
Content-Type: application/json

{
  "shift_hours": 8,
  "hourly_demand": [35, 65, 55, 40, 45, 75, 60, 30],
  "vip_order_ratio": 0.2,
  "resources": {
    "num_pickers": 5,
    "num_pack_stations": 3,
    "picker_hourly_cost": 24,
    "pack_station_hourly_cost": 35
  },
  "sla_limit_mins": 20,
  "sla_penalty_eur": 18,
  "mtbf_mins": 180,
  "mttr_mins": 15,
  "random_seed": 42
}
```

The response includes completed order count, average and percentile lead times, VIP and standard performance, SLA breaches, breakdown metrics, and labor/penalty costs.

### Optimize Resources

```http
POST /api/v1/optimize
Content-Type: application/json

{
  "base_config": {
    "shift_hours": 8,
    "hourly_demand": [35, 65, 55, 40, 45, 75, 60, 30],
    "vip_order_ratio": 0.2,
    "sla_limit_mins": 20,
    "sla_penalty_eur": 18,
    "mtbf_mins": 180,
    "mttr_mins": 15,
    "random_seed": 42
  },
  "n_trials": 35,
  "max_pickers": 12,
  "max_pack_stations": 10
}
```

Each trial evaluates three Monte Carlo seeds and returns the unique cost/P99-lead-time resource configurations found on the Pareto frontier.

## Configuration

| Area | Parameter | Default | Description |
|---|---|---:|---|
| Shift | `shift_hours` | 8 | Shift duration, from 1 to 24 hours |
| Demand | `hourly_demand` | Built-in profile | Warehouse orders per hour |
| Demand | `promo_multiplier` | 1.0 | Forecast promotion factor |
| Orders | `vip_order_ratio` | 0.20 | Share of priority VIP orders |
| Resources | `num_pickers` | 5 | Available picking resources |
| Resources | `num_pack_stations` | 3 | Available packing stations |
| SLA | `sla_limit_mins` | 20 | Maximum target lead time |
| SLA | `sla_penalty_eur` | 18 | Penalty cost per SLA breach |
| Reliability | `mtbf_mins` | 180 | Mean time between failures |
| Reliability | `mttr_mins` | 15 | Mean time to repair |
| Optimization | `n_trials` | 35 | NSGA-II optimization trials |

The dashboard sets `API_URL` from the environment; it defaults to `http://localhost:8000`. Docker Compose overrides it to `http://backend:8000`.

## Testing

```bash
pytest -q
```

The test suite covers:

- Forecast output length and positive demand values.
- VIP priority behavior under load.
- Pareto frontier generation.

## Project Structure

```text
.
├── backend/
│   ├── main.py          # FastAPI application and API routes
│   ├── schemas.py       # Pydantic request models and validation
│   ├── forecaster.py    # LightGBM synthetic demand forecasting
│   ├── simulation.py    # SimPy warehouse digital twin
│   └── optimizer.py     # Optuna NSGA-II Pareto optimization
├── frontend/
│   └── app.py           # Streamlit dashboard and Plotly charts
├── tests/
│   └── test_engine.py   # Forecast, priority, and optimizer tests
├── Dockerfile.backend
├── Dockerfile.frontend
├── docker-compose.yml
└── requirements.txt
```

## Technology Stack

| Component | Technology |
|---|---|
| API | FastAPI, Uvicorn, Pydantic |
| Forecasting | LightGBM, NumPy, pandas |
| Simulation | SimPy |
| Optimization | Optuna NSGA-II |
| Dashboard | Streamlit, Plotly |
| Packaging | Docker, Docker Compose |
| Testing | pytest |

## Notes

This repository is a simulation and decision-support prototype. The forecaster is trained on synthetic historical data, and the warehouse behavior uses modeled distributions rather than live SAP EWM telemetry. Results should therefore be validated against real operational data before making production decisions.

## License

Copyright (c) 2026 Computationalbiostar. The code is released under the [MIT License](LICENSE).
