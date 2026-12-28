import optuna
from typing import List, Dict
from backend.schemas import OptimizationRequest
from backend.simulation import EnterpriseWarehouseTwin

optuna.logging.set_verbosity(optuna.logging.WARNING)

def run_pareto_optimization(opt_req: OptimizationRequest) -> List[Dict]:
    def objective(trial: optuna.Trial):
        num_pickers = trial.suggest_int("num_pickers", 1, opt_req.max_pickers)
        num_pack_stations = trial.suggest_int("num_pack_stations", 1, opt_req.max_pack_stations)

        costs, p99s = [], []
        # Average across 3 Monte Carlo seeds for stochastic stability
        for seed in (101, 102, 103):
            sim_req = opt_req.base_config.model_copy(deep=True)
            sim_req.resources.num_pickers = num_pickers
            sim_req.resources.num_pack_stations = num_pack_stations
            sim_req.random_seed = seed

            res = EnterpriseWarehouseTwin(sim_req).run()
            costs.append(res["total_cost_eur"])
            p99s.append(res["p99_lead_time_mins"])

        return sum(costs) / len(costs), sum(p99s) / len(p99s)

    study = optuna.create_study(
        directions=["minimize", "minimize"],
        sampler=optuna.samplers.NSGAIISampler(seed=42),
    )
    study.optimize(objective, n_trials=opt_req.n_trials)

    pareto_points = []
    seen = set()
    for t in study.best_trials:
        key = (t.params["num_pickers"], t.params["num_pack_stations"])
        if key not in seen:
            seen.add(key)
            pareto_points.append({
                "num_pickers": t.params["num_pickers"],
                "num_pack_stations": t.params["num_pack_stations"],
                "total_cost_eur": round(t.values[0], 2),
                "p99_lead_time_mins": round(t.values[1], 2),
            })

    return sorted(pareto_points, key=lambda x: x["total_cost_eur"])