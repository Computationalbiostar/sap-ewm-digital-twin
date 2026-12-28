from pydantic import BaseModel, Field
from typing import List, Optional

class ResourceGroupConfig(BaseModel):
    num_pickers: int = Field(default=5, ge=1, le=30)
    num_pack_stations: int = Field(default=3, ge=1, le=20)
    picker_hourly_cost: float = Field(default=24.0, gt=0)
    pack_station_hourly_cost: float = Field(default=35.0, gt=0)

class SimulationRequest(BaseModel):
    shift_hours: int = Field(default=8, ge=1, le=24)
    hourly_demand: List[float] = Field(
        default=[35.0, 65.0, 55.0, 40.0, 45.0, 75.0, 60.0, 30.0],
        description="Expected WarehouseOrders per hour"
    )
    vip_order_ratio: float = Field(default=0.20, ge=0.0, le=1.0)
    resources: ResourceGroupConfig = Field(default_factory=ResourceGroupConfig)
    sla_limit_mins: float = Field(default=20.0, gt=0)
    sla_penalty_eur: float = Field(default=18.0, ge=0)
    mtbf_mins: float = Field(default=180.0, gt=10, description="Mean Time Between Failures (pack station)")
    mttr_mins: float = Field(default=15.0, gt=1, description="Mean Time To Repair (pack station)")
    random_seed: int = Field(default=42)

class ForecastRequest(BaseModel):
    day_of_week: int = Field(default=1, ge=0, le=6, description="0=Mon, 6=Sun")
    promo_multiplier: float = Field(default=1.0, ge=0.5, le=2.5)
    shift_hours: int = Field(default=8, ge=1, le=24)

class OptimizationRequest(BaseModel):
    base_config: SimulationRequest
    n_trials: int = Field(default=35, ge=10, le=200)
    max_pickers: int = Field(default=12, ge=2, le=30)
    max_pack_stations: int = Field(default=10, ge=2, le=20)