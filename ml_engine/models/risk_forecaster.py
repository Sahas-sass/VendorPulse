"""
VendorPulse - Multi-Horizon Risk Network (TRAINING)
PyTorch network with a quantile head (P50 & P90 foot-traffic drop, pinball loss) and a
classification head (probability of cash-flow collapse, i.e. >= 50% foot-traffic drop).

This module is only needed for training and evaluation. The API serves predictions with
NumPy (see numpy_inference.py / ml_engine/inference.py) using weights exported by
export_weights.py, so PyTorch is not a runtime dependency.
"""

import os
import numpy as np
import pandas as pd
from typing import Dict, Any, Tuple, List, Optional

try:
    import torch
    import torch.nn as nn
    import torch.optim as optim
    HAS_TORCH = True
except ImportError:
    torch = None
    nn = None
    optim = None
    HAS_TORCH = False

from ..pipelines.feature_pipeline import (
    load_and_preprocess_dataset,
    get_train_test_split,
    FEATURE_COLUMNS,
    TARGET_COL_BINARY,
    TARGET_COL_CONTINUOUS
)

MODEL_SAVE_PATH = os.path.join(os.path.dirname(__file__), "vendorpulse_tft_weights.pt")

if HAS_TORCH:
    class QuantileLoss(nn.Module):
        """Pinball / Quantile loss for estimating uncertainty intervals (P50 and P90)."""
        def __init__(self, quantiles: List[float] = [0.5, 0.9]):
            super().__init__()
            self.quantiles = quantiles

        def forward(self, preds: torch.Tensor, target: torch.Tensor) -> torch.Tensor:
            losses = []
            for i, q in enumerate(self.quantiles):
                error = target - preds[:, i]
                loss = torch.max((q - 1) * error, q * error)
                losses.append(loss.mean())
            return torch.stack(losses).mean()

    class TemporalMultiHorizonNet(nn.Module):
        """
        Multi-Modal Temporal Neural Forecaster for 48h-72h cash flow collapse.
        Ingests static zone attributes, observed historical shocks, and known future weather/transit signals.
        """
        def __init__(self, input_dim: int = len(FEATURE_COLUMNS) + 1):
            super().__init__()
            # Input standardisation (set from training-set statistics, saved with the weights)
            self.register_buffer("feat_mean", torch.zeros(input_dim))
            self.register_buffer("feat_std", torch.ones(input_dim))
            self.encoder = nn.Sequential(
                nn.Linear(input_dim, 64),
                nn.LayerNorm(64),
                nn.ReLU(),
                nn.Dropout(0.15),
                nn.Linear(64, 32),
                nn.LayerNorm(32),
                nn.ReLU(),
                nn.Linear(32, 16)
            )
            # Quantile head: outputs [P50, P90] foot traffic drop
            self.quantile_head = nn.Sequential(
                nn.Linear(16, 2),
                nn.Sigmoid()
            )
            # Classification head: outputs probability of cash-flow collapse (threshold >= 50% drop)
            self.classification_head = nn.Sequential(
                nn.Linear(16, 1),
                nn.Sigmoid()
            )

        def forward(self, x: torch.Tensor) -> Tuple[torch.Tensor, torch.Tensor]:
            features = self.encoder((x - self.feat_mean) / self.feat_std)
            quantiles = self.quantile_head(features) # [batch, 2] -> P50, P90
            prob = self.classification_head(features)  # [batch, 1] -> Probability
            return quantiles, prob.squeeze(-1)
else:
    QuantileLoss = object
    TemporalMultiHorizonNet = object

class VendorPulseRiskEngine:
    def __init__(self):
        self.has_torch = HAS_TORCH
        if self.has_torch:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
            self.model = TemporalMultiHorizonNet().to(self.device)
            self.is_trained = False
            self._initialize_or_load()
        else:
            self.device = "cpu"
            self.model = None
            self.is_trained = True

    def _initialize_or_load(self):
        """Loads pretrained weights or quickly trains on historical Colombo data."""
        if not self.has_torch:
            return
        if os.path.exists(MODEL_SAVE_PATH):
            try:
                self.model.load_state_dict(torch.load(MODEL_SAVE_PATH, map_location=self.device, weights_only=True))
                self.model.eval()
                self.is_trained = True
                return
            except Exception:
                pass
        self.train_on_historical_data()

    def train_on_historical_data(self, epochs: int = 150, batch_size: int = 64, val_days: int = 90, seed: int = 42):
        """
        Trains on the historical dataset (excluding the 120-day test window).
        The last `val_days` of the training period are held out for checkpoint selection, so the
        test window is never seen during training or model selection.
        """
        if not self.has_torch:
            return
        torch.manual_seed(seed)
        np.random.seed(seed)
        df = load_and_preprocess_dataset()
        train_df, _ = get_train_test_split(df, test_days=120)
        fit_df, val_df = get_train_test_split(train_df, test_days=val_days)

        feature_cols = FEATURE_COLUMNS + ["compounded_weather_transit_shock"]

        def tensors(frame):
            return (
                torch.tensor(frame[feature_cols].values, dtype=torch.float32).to(self.device),
                torch.tensor(frame[TARGET_COL_CONTINUOUS].values, dtype=torch.float32).to(self.device),
                torch.tensor(frame[TARGET_COL_BINARY].values, dtype=torch.float32).to(self.device),
            )

        X_fit, yq_fit, yc_fit = tensors(fit_df)
        X_val, yq_val, yc_val = tensors(val_df)

        self.model = TemporalMultiHorizonNet().to(self.device)
        self.model.feat_mean.copy_(X_fit.mean(dim=0))
        self.model.feat_std.copy_(X_fit.std(dim=0).clamp_min(1e-6))

        optimizer = optim.AdamW(self.model.parameters(), lr=1e-3, weight_decay=1e-4)
        criterion_q = QuantileLoss(quantiles=[0.5, 0.9])
        criterion_bce = nn.BCELoss()

        def loss_fn(X, yq, yc):
            q_preds, prob_preds = self.model(X)
            return criterion_q(q_preds, yq) + 1.5 * criterion_bce(prob_preds, yc)

        best_val, best_state = float("inf"), None
        n = len(X_fit)
        for epoch in range(epochs):
            self.model.train()
            perm = torch.randperm(n, device=self.device)
            for start in range(0, n, batch_size):
                idx = perm[start:start + batch_size]
                optimizer.zero_grad()
                loss = loss_fn(X_fit[idx], yq_fit[idx], yc_fit[idx])
                loss.backward()
                optimizer.step()
            self.model.eval()
            with torch.no_grad():
                val_loss = float(loss_fn(X_val, yq_val, yc_val))
            if val_loss < best_val:
                best_val = val_loss
                best_state = {k: v.detach().clone() for k, v in self.model.state_dict().items()}

        self.model.load_state_dict(best_state)
        self.model.eval()
        self.is_trained = True
        print(f"Training complete. Best validation loss: {best_val:.4f}")
        torch.save(self.model.state_dict(), MODEL_SAVE_PATH)


if __name__ == "__main__":
    # python -m ml_engine.models.risk_forecaster  -> retrain from scratch
    eng = VendorPulseRiskEngine.__new__(VendorPulseRiskEngine)
    eng.has_torch, eng.device = HAS_TORCH, torch.device("cuda" if torch.cuda.is_available() else "cpu")
    eng.train_on_historical_data()
