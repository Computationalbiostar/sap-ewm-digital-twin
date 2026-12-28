import simpy
import numpy as np
from typing import Dict, List
from backend.schemas import SimulationRequest

class EnterpriseWarehouseTwin:
    def __init__(self, req: SimulationRequest):
        self.req = req
        self.rng = np.random.default_rng(req.random_seed)
        self.env = simpy.Environment()
        self.duration_mins = req.shift_hours * 60

        # PriorityResource: -1 = Maintenance/Breakdown, 0 = VIP Order, 1 = Standard Order
        self.pickers = simpy.PriorityResource(self.env, capacity=req.resources.num_pickers)
        self.pack_stations = simpy.PriorityResource(self.env, capacity=req.resources.num_pack_stations)

        self.lead_times: List[float] = []
        self.vip_lead_times: List[float] = []
        self.std_lead_times: List[float] = []
        self.total_downtime_mins: float = 0.0
        self.breakdown_count: int = 0

    def process_warehouse_order(self, is_vip: bool):
        arrival_time = self.env.now
        priority = 0 if is_vip else 1

        # Stage 1: Picking (Handling Unit creation)
        with self.pickers.request(priority=priority) as req:
            yield req
            pick_time = max(1.0, self.rng.normal(4.5, 1.1))
            yield self.env.timeout(pick_time)

        # Stage 2: Automated Packing Station
        with self.pack_stations.request(priority=priority) as req:
            yield req
            pack_time = max(0.8, self.rng.normal(2.8, 0.6))
            yield self.env.timeout(pack_time)

        lead_time = self.env.now - arrival_time
        self.lead_times.append(lead_time)
        (self.vip_lead_times if is_vip else self.std_lead_times).append(lead_time)

    def non_homogeneous_order_generator(self):
        """Generates orders whose arrival rate varies hour-by-hour."""
        while self.env.now < self.duration_mins:
            hour_idx = min(int(self.env.now // 60), len(self.req.hourly_demand) - 1)
            rate_per_hour = max(1.0, self.req.hourly_demand[hour_idx])
            interarrival = self.rng.exponential(60.0 / rate_per_hour)
            yield self.env.timeout(interarrival)

            if self.env.now < self.duration_mins:
                is_vip = self.rng.random() < self.req.vip_order_ratio
                self.env.process(self.process_warehouse_order(is_vip))

    def pack_station_breakdown_process(self):
        """Models stochastic equipment downtime (MTBF / MTTR) by seizing a station at priority -1."""
        while self.env.now < self.duration_mins:
            time_to_fail = self.rng.exponential(self.req.mtbf_mins)
            yield self.env.timeout(time_to_fail)
            if self.env.now >= self.duration_mins:
                break

            with self.pack_stations.request(priority=-1) as req:
                yield req
                repair_time = max(2.0, self.rng.exponential(self.req.mttr_mins))
                self.breakdown_count += 1
                self.total_downtime_mins += repair_time
                yield self.env.timeout(repair_time)

    def run(self) -> Dict:
        self.env.process(self.non_homogeneous_order_generator())
        # One independent failure loop per packing station
        for _ in range(self.req.resources.num_pack_stations):
            self.env.process(self.pack_station_breakdown_process())

        self.env.run(until=self.duration_mins)

        completed = len(self.lead_times)
        if completed == 0:
            return {"completed_orders": 0, "total_cost_eur": 1e9, "p99_lead_time_mins": 999.0}

        sla_breaches = sum(1 for t in self.lead_times if t > self.req.sla_limit_mins)
        labor_cost = self.req.shift_hours * (
            self.req.resources.num_pickers * self.req.resources.picker_hourly_cost
            + self.req.resources.num_pack_stations * self.req.resources.pack_station_hourly_cost
        )
        penalty_cost = sla_breaches * self.req.sla_penalty_eur

        return {
            "completed_orders": completed,
            "avg_lead_time_mins": round(float(np.mean(self.lead_times)), 2),
            "p95_lead_time_mins": round(float(np.percentile(self.lead_times, 95)), 2),
            "p99_lead_time_mins": round(float(np.percentile(self.lead_times, 99)), 2),
            "vip_avg_lead_time_mins": round(float(np.mean(self.vip_lead_times)), 2) if self.vip_lead_times else 0.0,
            "std_avg_lead_time_mins": round(float(np.mean(self.std_lead_times)), 2) if self.std_lead_times else 0.0,
            "sla_breaches": sla_breaches,
            "sla_breach_rate_pct": round((sla_breaches / completed) * 100.0, 2),
            "breakdown_count": self.breakdown_count,
            "total_downtime_mins": round(self.total_downtime_mins, 1),
            "labor_cost_eur": round(labor_cost, 2),
            "penalty_cost_eur": round(penalty_cost, 2),
            "total_cost_eur": round(labor_cost + penalty_cost, 2),
            "vip_lead_times": [round(x, 2) for x in self.vip_lead_times],
            "std_lead_times": [round(x, 2) for x in self.std_lead_times],
        }