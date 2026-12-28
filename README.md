# Enterprise Warehouse Digital Twin & Pareto Optimizer

A decoupled microservice digital twin and multi-objective resource optimizer modeled on **SAP Extended Warehouse Management (EWM)** and **Digital Supply Chain** workflows. 

It combines **Machine Learning demand forecasting (LightGBM)**, **discrete-event simulation (SimPy)**, and **evolutionary multi-objective optimization (Optuna NSGA-II)** to help warehouse operations balance labor/equipment costs against strict SLA lead-time targets.

## Architecture

```text
[Streamlit + Plotly Dashboard] 
        │  (REST / JSON)
        ▼
[FastAPI Microservice] (/api/v1/forecast, /simulate, /optimize)
        ├── LightGBM Forecaster (Hourly shift demand prediction)
        ├── SimPy Engine (Priority queues, time-varying arrivals, MTBF/MTTR breakdowns)
        └── Optuna NSGA-II Optimizer (Cost vs. P99 Lead Time Pareto frontier)