from typing import Dict, List
import numpy as np


def _fit_and_predict_ets(series: np.ndarray, steps: int, alpha: float = 0.4, beta: float = 0.2) -> List[float]:
    level = float(series[0])
    trend = float(series[1] - series[0]) if len(series) > 1 else 0.0
    damping = 0.85

    for val in series[1:]:
        prev_level = level
        level = alpha * float(val) + (1.0 - alpha) * (level + damping * trend)
        trend = beta * (level - prev_level) + (1.0 - beta) * (damping * trend)

    preds = []
    for h in range(1, steps + 1):
        damp_sum = sum(damping ** k for k in range(1, h + 1))
        preds.append(max(0.0, level + damp_sum * trend))
    return preds


def forecast_circuit_load(
    historical_power_w: List[float],
    rated_capacity_w: float,
    step_minutes: int = 5,
) -> Dict:
    if len(historical_power_w) < 6:
        baseline = historical_power_w[-1] if historical_power_w else 0.0
        return {
            "method": "Persistence Fallback (Insufficient History)",
            "rated_capacity_w": round(rated_capacity_w, 1),
            "validation": {"mae_w": 0.0, "rmse_w": 0.0, "test_samples": 0},
            "forecasts": [
                {"horizon_min": m, "predicted_w": round(baseline, 1), "lower_w": round(baseline * 0.9, 1), "upper_w": round(baseline * 1.1, 1)}
                for m in (15, 30, 60)
            ],
            "disclaimer": "Statistical load trend estimate - not a confirmed electrical fault prediction.",
        }

    arr = np.array(historical_power_w, dtype=float)
    split_idx = max(3, int(len(arr) * 0.8))
    train, test = arr[:split_idx], arr[split_idx:]
    test_preds = np.array(_fit_and_predict_ets(train, steps=len(test)))

    errors = test - test_preds
    mae = float(np.mean(np.abs(errors)))
    rmse = float(np.sqrt(np.mean(errors ** 2)))

    horizons_min = [15, 30, 60]
    max_steps = max(1, 60 // step_minutes)
    future_curve = _fit_and_predict_ets(arr, steps=max_steps)

    forecasts = []
    for mins in horizons_min:
        idx = min(len(future_curve) - 1, max(0, (mins // step_minutes) - 1))
        pred = future_curve[idx]
        band = max(rmse, 50.0) * (1.0 + 0.15 * (mins / 15.0))
        forecasts.append(
            {
                "horizon_min": mins,
                "predicted_w": round(pred, 1),
                "lower_w": round(max(0.0, pred - band), 1),
                "upper_w": round(pred + band, 1),
            }
        )

    return {
        "method": "Damped Holt Exponential Smoothing",
        "rated_capacity_w": round(rated_capacity_w, 1),
        "validation": {
            "mae_w": round(mae, 1),
            "rmse_w": round(rmse, 1),
            "test_samples": len(test),
        },
        "forecasts": forecasts,
        "disclaimer": "Statistical load trend estimate - not a confirmed electrical fault prediction.",
    }
