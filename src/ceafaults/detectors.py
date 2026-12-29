"""Detectors. Each one returns a score per scored point; higher means more likely faulty.

`fit(windows, channel, seed)` sees clean training windows only. `score(x, partner, hour)` returns an
array of shape (scenarios, SCORED).
"""

import lightgbm as lgb
import numpy as np
from sklearn.ensemble import IsolationForest

from .config import CONTEXT, PARTNER, PER_DAY, PER_HOUR, SCORED
from .faults import make_scenarios
from .features import (
    hampel,
    local_ridge_score,
    own_features,
    partner_features,
    partner_levels,
    run_length,
    stack,
)

LGB_PARAMS = dict(
    n_estimators=300,
    learning_rate=0.05,
    num_leaves=31,
    min_child_samples=200,
    subsample=0.8,
    subsample_freq=1,
    colsample_bytree=0.8,
    verbose=-1,
)


class Rules:
    """Stuck for more than an hour, or a Hampel outlier (k = 6). Impossible values cannot occur here."""

    name, trained, binary = "rules", False, True

    def fit(self, windows, channel, seed, threads=1):
        return self

    def score(self, x, partner, hour):
        flags = (run_length(x) > PER_HOUR) | (hampel(x) > 6)
        return flags[:, CONTEXT:].astype(float)


class DayDifference(Rules):
    """Absolute difference from the reading 24 hours earlier."""

    name, binary = "day_difference", False

    def score(self, x, partner, hour):
        return np.abs(x[:, CONTEXT:] - x[:, CONTEXT - PER_DAY : -PER_DAY])


class LocalRidge(Rules):
    name, binary = "local_ridge", False

    def score(self, x, partner, hour):
        return local_ridge_score(x, partner, hour)


class Forest:
    """Isolation Forest on the target channel's own features, as in most of the greenhouse literature."""

    name, trained, binary = "isolation_forest", True, False

    def fit(self, windows, channel, seed, threads=1):
        features = stack(own_features(windows.values[channel]))
        flat = features.reshape(-1, features.shape[-1])
        self.model = IsolationForest(n_estimators=200, random_state=seed, n_jobs=threads).fit(flat)
        return self

    def score(self, x, partner, hour):
        features = stack(own_features(x))
        return -self.model.score_samples(features.reshape(-1, features.shape[-1])).reshape(len(x), SCORED)


class CrossSensor:
    """Predict the channel from the other one and score the error."""

    name, trained, binary = "cross_sensor", True, False

    def fit(self, windows, channel, seed, threads=1):
        features = stack(partner_levels(windows.values[PARTNER[channel]]))
        self.model = lgb.LGBMRegressor(**LGB_PARAMS, random_state=seed, n_jobs=threads)
        self.model.fit(features.reshape(-1, features.shape[-1]), windows.values[channel][:, CONTEXT:].ravel())
        return self

    def score(self, x, partner, hour):
        features = stack(partner_levels(partner))
        expected = self.model.predict(features.reshape(-1, features.shape[-1])).reshape(len(x), SCORED)
        return np.abs(x[:, CONTEXT:] - expected)


class Supervised:
    """LightGBM classifier trained on faults injected into the training windows."""

    name, trained, binary = "supervised", True, False

    def __init__(self, exclude: str | None = None):
        self.exclude = exclude

    @staticmethod
    def features(x, partner):
        return stack({**own_features(x), **partner_features(partner)})

    def fit(self, windows, channel, seed, threads=1, weights=None):
        """`weights` optionally gives one weight per training window."""
        scenarios = make_scenarios(windows, channel, seed + 1, severities=None)
        keep = scenarios["fault"] != self.exclude
        x, label, index = (scenarios[k][keep] for k in ("x", "label", "window"))
        features = self.features(x, windows.values[PARTNER[channel]][index])[:, ::3]
        self.model = lgb.LGBMClassifier(**LGB_PARAMS, random_state=seed, n_jobs=threads)
        weight = None if weights is None else np.repeat(weights[index], features.shape[1])
        target = label[:, CONTEXT:][:, ::3].ravel()
        self.model.fit(features.reshape(-1, features.shape[-1]), target, sample_weight=weight)
        return self

    def score(self, x, partner, hour):
        features = self.features(x, partner)
        flat = features.reshape(-1, features.shape[-1])
        return self.model.predict_proba(flat)[:, 1].reshape(len(x), SCORED)


class LstmAutoencoder:
    """Sequence autoencoder on the channel alone, standardized with the training mean and deviation.

    The score at time t is the mean squared error over the last hour of the 4-hour sequence that ends at
    t, so it stays causal. Scores are computed every 15 minutes and held in between.
    """

    name, trained, binary = "lstm_autoencoder", True, False
    length, stride, hidden = 4 * PER_HOUR, 3, 32

    def _sequences(self, x, stride):
        view = np.lib.stride_tricks.sliding_window_view(x, self.length, axis=1)
        return view[:, CONTEXT - self.length + 1 :: stride]

    def fit(self, windows, channel, seed, threads=1, epochs=60):
        import torch
        from torch import nn

        torch.manual_seed(seed)
        torch.set_num_threads(threads)
        x = windows.values[channel]
        self.mean, self.scale = x.mean(), x.std()

        class Net(nn.Module):
            def __init__(self, hidden):
                super().__init__()
                self.encoder = nn.LSTM(1, hidden, batch_first=True)
                self.decoder = nn.LSTM(hidden, hidden, batch_first=True)
                self.out = nn.Linear(hidden, 1)

            def forward(self, z):
                code = self.encoder(z)[1][0][-1]
                return self.out(self.decoder(code[:, None].expand(-1, z.shape[1], -1))[0])

        self.net = Net(self.hidden)
        data = self._sequences((x - self.mean) / self.scale, 6).reshape(-1, self.length, 1)
        data = torch.tensor(data.copy(), dtype=torch.float32)
        optimizer = torch.optim.Adam(self.net.parameters(), 3e-3)
        for _ in range(epochs):
            for batch in torch.randperm(len(data)).split(128):
                loss = ((self.net(data[batch]) - data[batch]) ** 2).mean()
                optimizer.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(self.net.parameters(), 1.0)
                optimizer.step()
        return self

    def score(self, x, partner, hour):
        import torch

        sequences = self._sequences((x - self.mean) / self.scale, self.stride)
        shape = sequences.shape[:2]
        flat = sequences.reshape(-1, self.length, 1)
        errors = []
        with torch.no_grad():
            for start in range(0, len(flat), 8192):
                batch = torch.tensor(flat[start : start + 8192].copy(), dtype=torch.float32)
                errors.append(((self.net(batch) - batch) ** 2)[:, -PER_HOUR:, 0].mean(1).numpy())
        return np.repeat(np.concatenate(errors).reshape(shape), self.stride, axis=1)[:, :SCORED]


DETECTORS = [Rules, DayDifference, LocalRidge, Forest, CrossSensor, Supervised, LstmAutoencoder]
