"""
Exports the trained PyTorch weights (vendorpulse_tft_weights.pt) to a NumPy .npz file used by the
API at runtime, and verifies that NumPy inference matches PyTorch on the held-out test set.

Usage (requires torch):  python -m ml_engine.models.export_weights
"""

import numpy as np
import torch

from .risk_forecaster import VendorPulseRiskEngine
from .numpy_inference import WEIGHTS_NPZ_PATH, NumpyRiskNet
from ..pipelines.feature_pipeline import load_and_preprocess_dataset, get_train_test_split, FEATURE_COLUMNS


def main():
    engine = VendorPulseRiskEngine()  # loads .pt weights, or trains if missing
    state = {k: v.detach().cpu().numpy() for k, v in engine.model.state_dict().items()}
    np.savez(WEIGHTS_NPZ_PATH, **state)
    print(f"Exported {len(state)} tensors to {WEIGHTS_NPZ_PATH}")

    df = load_and_preprocess_dataset()
    _, test_df = get_train_test_split(df, test_days=120)
    X = test_df[FEATURE_COLUMNS + ["compounded_weather_transit_shock"]].values.astype(np.float32)

    with torch.no_grad():
        q_t, p_t = engine.model(torch.tensor(X).to(engine.device))
    q_n, p_n = NumpyRiskNet().forward(X)

    max_diff = max(np.abs(q_t.cpu().numpy() - q_n).max(), np.abs(p_t.cpu().numpy() - p_n).max())
    print(f"Max |torch - numpy| difference on {len(X)} test rows: {max_diff:.2e}")
    assert max_diff < 1e-4, "NumPy inference does not match PyTorch"
    print("Parity check PASSED")


if __name__ == "__main__":
    main()
