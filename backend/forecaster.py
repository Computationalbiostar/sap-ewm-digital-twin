import numpy as np
import pandas as pd
import lightgbm as lgb
from typing import List

class DemandForecaster:
    def __init__(self, seed: int = 42):
        self.rng = np.random.default_rng(seed)
        self.model = lgb.LGBMRegressor(
            n_estimators=100, learning_rate=0.08, max_depth=5, random_state=seed, verbose=-1
        )
        self._train_on_synthetic_history()

    def _generate_historical_data(self, days: int = 60) -> pd.DataFrame:
        rows = []
        for day in range(days):
            dow = day % 7
            # Higher volume Mon-Thu, lower on weekends
            dow_factor = 1.15 if dow in (0, 1, 2, 3) else (0.95 if dow == 4 else 0.65)
            promo = 1.35 if self.rng.random() < 0.15 else 1.0

            for hour in range(24):
                # Bimodal peaks at 9 AM (hour 9) and 2 PM (hour 14)
                peak_morning = 35.0 * np.exp(-0.5 * ((hour - 9) / 2.0) ** 2)
                peak_afternoon = 45.0 * np.exp(-0.5 * ((hour - 14) / 2.2) ** 2)
                base_load = 18.0 + peak_morning + peak_afternoon
                orders = max(5.0, base_load * dow_factor * promo + self.rng.normal(0, 4.0))
                rows.append({"day_of_week": dow, "hour": hour, "promo": promo, "orders": orders})
        return pd.DataFrame(rows)

    def _train_on_synthetic_history(self):
        df = self._generate_historical_data()
        X = df[["day_of_week", "hour", "promo"]]
        y = df["orders"]
        self.model.fit(X, y)

    def predict_shift(self, day_of_week: int, promo_multiplier: float = 1.0, shift_hours: int = 8) -> List[float]:
        # Standard daytime shift starting at 08:00
        hours = [(8 + h) % 24 for h in range(shift_hours)]
        X_pred = pd.DataFrame({
            "day_of_week": [day_of_week] * shift_hours,
            "hour": hours,
            "promo": [promo_multiplier] * shift_hours,
        })
        preds = self.model.predict(X_pred)
        return [round(float(max(5.0, p)), 1) for p in preds]