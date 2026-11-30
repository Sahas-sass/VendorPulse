"""
VendorPulse - Dependency-free (NumPy) inference for the multi-horizon risk network.

The network is trained with PyTorch (see risk_forecaster.py), then its weights are exported
to `vendorpulse_weights.npz` by `export_weights.py`. The API server only needs NumPy at
runtime, which keeps the serverless bundle small (PyTorch alone exceeds Vercel's size limit).
"""

import os
from typing import Tuple

import numpy as np

WEIGHTS_NPZ_PATH = os.path.join(os.path.dirname(__file__), "vendorpulse_weights.npz")

# Order of the input vector. Must match FEATURE_COLUMNS + ["compounded_weather_transit_shock"]
# in ml_engine/pipelines/feature_pipeline.py.
INPUT_FEATURES = [
    "baseline_vulnerability",
    "rain_observed_past_24h_mm",
    "rain_forecast_48h_mm",
    "traffic_congestion_index",
    "traffic_speed_drop_pct",
    "suspended_routes_count",
    "nlp_civic_severity",
    "day_of_week",
    "is_weekend",
    "compounded_weather_transit_shock",
]


def _sigmoid(x: np.ndarray) -> np.ndarray:
    return 1.0 / (1.0 + np.exp(-x))


def _layer_norm(x: np.ndarray, gamma: np.ndarray, beta: np.ndarray, eps: float = 1e-5) -> np.ndarray:
    mean = x.mean(axis=-1, keepdims=True)
    var = x.var(axis=-1, keepdims=True)
    return (x - mean) / np.sqrt(var + eps) * gamma + beta


class NumpyRiskNet:
    """Mirror of TemporalMultiHorizonNet's forward pass in eval mode (dropout disabled)."""

    def __init__(self, weights_path: str = WEIGHTS_NPZ_PATH):
        if not os.path.exists(weights_path):
            raise FileNotFoundError(
                f"Model weights not found at {weights_path}. "
                "Run `python -m ml_engine.models.export_weights` to export them."
            )
        w = np.load(weights_path)
        self.w = {k: w[k].astype(np.float64) for k in w.files}

    def _linear(self, x: np.ndarray, name: str) -> np.ndarray:
        return x @ self.w[f"{name}.weight"].T + self.w[f"{name}.bias"]

    def forward(self, x: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """x: [batch, 10] -> (quantiles [batch, 2] = P50/P90 foot-traffic drop, collapse prob [batch])."""
        x = np.atleast_2d(np.asarray(x, dtype=np.float64))
        x = (x - self.w["feat_mean"]) / self.w["feat_std"]
        h = self._linear(x, "encoder.0")
        h = _layer_norm(h, self.w["encoder.1.weight"], self.w["encoder.1.bias"])
        h = np.maximum(h, 0.0)
        h = self._linear(h, "encoder.4")
        h = _layer_norm(h, self.w["encoder.5.weight"], self.w["encoder.5.bias"])
        h = np.maximum(h, 0.0)
        h = self._linear(h, "encoder.7")
        quantiles = _sigmoid(self._linear(h, "quantile_head.0"))
        prob = _sigmoid(self._linear(h, "classification_head.0"))[:, 0]
        return quantiles, prob
