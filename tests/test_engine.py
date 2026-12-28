from backend.schemas import SimulationRequest, ResourceGroupConfig, OptimizationRequest
from backend.forecaster import DemandForecaster
from backend.simulation import EnterpriseWarehouseTwin
from backend.optimizer import run_pareto_optimization

def test_forecaster_returns_shift_horizon():
    preds = DemandForecaster().predict_shift(day_of_week=1, promo_multiplier=1.2, shift_hours=8)
    assert len(preds) == 8
    assert all(p > 0 for p in preds)

def test_vip_priority_beats_standard_under_load():
    req = SimulationRequest(
        hourly_demand=[80.0] * 8,
        resources=ResourceGroupConfig(num_pickers=3, num_pack_stations=2),
        vip_order_ratio=0.25,
    )
    res = EnterpriseWarehouseTwin(req).run()
    assert res["vip_avg_lead_time_mins"] < res["std_avg_lead_time_mins"]

def test_pareto_optimizer_returns_frontier():
    opt_req = OptimizationRequest(base_config=SimulationRequest(), n_trials=12, max_pickers=6, max_pack_stations=6)
    frontier = run_pareto_optimization(opt_req)
    assert len(frontier) >= 1
    assert "total_cost_eur" in frontier[0]