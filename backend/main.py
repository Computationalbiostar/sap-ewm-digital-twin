from fastapi import FastAPI
from backend.schemas import SimulationRequest, ForecastRequest, OptimizationRequest
from backend.forecaster import DemandForecaster
from backend.simulation import EnterpriseWarehouseTwin
from backend.optimizer import run_pareto_optimization

app = FastAPI(
    title="SAP EWM Digital Twin & Optimization API",
    version="1.0.0",
    description="Microservice for ML demand forecasting, discrete-event simulation, and NSGA-II Pareto optimization."
)

forecaster = DemandForecaster()

@app.get("/health")
def health_check():
    return {"status": "healthy"}

@app.post("/api/v1/forecast")
def forecast_demand(req: ForecastRequest):
    hourly_demand = forecaster.predict_shift(
        day_of_week=req.day_of_week,
        promo_multiplier=req.promo_multiplier,
        shift_hours=req.shift_hours,
    )
    return {"hourly_demand": hourly_demand}

@app.post("/api/v1/simulate")
def simulate_shift(req: SimulationRequest):
    return EnterpriseWarehouseTwin(req).run()

@app.post("/api/v1/optimize")
def optimize_resources(req: OptimizationRequest):
    return {"pareto_frontier": run_pareto_optimization(req)}