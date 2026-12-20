import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


class AnomalyScorer:
    """Combines scikit-learn IsolationForest behavioral scoring with explainable graph heuristics."""

    def __init__(self) -> None:
        self.scaler = StandardScaler()
        self.model = IsolationForest(contamination=0.12, random_state=42, n_estimators=100)
        self._fitted = False
        self._fit_baseline()

    def _fit_baseline(self) -> None:
        rng = np.random.default_rng(42)
        amounts = rng.lognormal(mean=5.4, sigma=0.8, size=240)
        hours = rng.integers(8, 21, size=240)
        shared_dev = rng.choice([1, 1, 1, 2], size=240)
        shared_ip = rng.choice([1, 1, 2], size=240)
        cycles = np.zeros(240)
        vel = rng.integers(1, 4, size=240)
        matrix = np.column_stack([np.log1p(amounts), hours, shared_dev, shared_ip, cycles, vel])
        scaled = self.scaler.fit_transform(matrix)
        self.model.fit(scaled)
        self._fitted = True

    def score_transaction(
        self,
        *,
        amount: float,
        hour_utc: int,
        graph_signals: dict,
        recent_tx_count: int,
        entity_risk_modifier: float,
    ) -> tuple[float, str, dict]:
        shared_dev = max(1, graph_signals.get("shared_device_accounts", 1))
        shared_ip = max(1, graph_signals.get("shared_ip_accounts", 1))
        has_cycle = 1.0 if graph_signals.get("has_transfer_cycle") else 0.0

        features = np.array(
            [[np.log1p(amount), hour_utc, shared_dev, shared_ip, has_cycle, max(1, recent_tx_count)]]
        )
        scaled = self.scaler.transform(features)
        raw_normality = float(self.model.decision_function(scaled)[0])
        ml_risk = max(0.0, min(55.0, (0.25 - raw_normality) * 110.0))

        reasons = []
        heuristic_risk = 0.0

        if shared_dev >= 2:
            pts = min(28.0, 12.0 * (shared_dev - 1))
            heuristic_risk += pts
            reasons.append({
                "signal": "SHARED_DEVICE_CLUSTER",
                "contribution": round(pts, 1),
                "detail": f"Device shared across {shared_dev} distinct accounts",
            })

        if shared_ip >= 2:
            pts = min(18.0, 8.0 * (shared_ip - 1))
            heuristic_risk += pts
            reasons.append({
                "signal": "SHARED_IP_ORIGIN",
                "contribution": round(pts, 1),
                "detail": f"IP address linked to {shared_ip} accounts",
            })

        if has_cycle:
            heuristic_risk += 24.0
            reasons.append({
                "signal": "CIRCULAR_FLOW_DETECTED",
                "contribution": 24.0,
                "detail": "Funds loop back to originating cluster within <= 3 hops",
            })

        if amount >= 5000.0:
            pts = min(20.0, (amount / 5000.0) * 8.0)
            heuristic_risk += pts
            reasons.append({
                "signal": "HIGH_VALUE_TRANSFER",
                "contribution": round(pts, 1),
                "detail": f"Transfer amount ${amount:,.2f} exceeds baseline threshold",
            })

        if recent_tx_count >= 4:
            pts = min(15.0, recent_tx_count * 3.0)
            heuristic_risk += pts
            reasons.append({
                "signal": "VELOCITY_BURST",
                "contribution": round(pts, 1),
                "detail": f"{recent_tx_count} outbound transfers within 24h window",
            })

        if hour_utc < 5 or hour_utc >= 23:
            heuristic_risk += 8.0
            reasons.append({
                "signal": "OFF_HOURS_ACTIVITY",
                "contribution": 8.0,
                "detail": f"Executed at {hour_utc:02d}:00 UTC outside standard hours",
            })

        if entity_risk_modifier != 0.0:
            heuristic_risk += entity_risk_modifier
            reasons.append({
                "signal": "ANALYST_FEEDBACK_PRIOR",
                "contribution": round(entity_risk_modifier, 1),
                "detail": "Adjusted from historical analyst case verdicts",
            })

        reasons.append({
            "signal": "ISOLATION_FOREST_ML",
            "contribution": round(ml_risk, 1),
            "detail": f"Unsupervised anomaly score component ({ml_risk:.1f} pts)",
        })

        total = max(1.0, min(99.5, round(ml_risk + heuristic_risk, 1)))
        if total >= 75.0:
            band = "CRITICAL"
        elif total >= 55.0:
            band = "HIGH"
        elif total >= 30.0:
            band = "MEDIUM"
        else:
            band = "LOW"

        reasons.sort(key=lambda r: r["contribution"], reverse=True)
        return total, band, {
            "ml_component": round(ml_risk, 1),
            "graph_signals": graph_signals,
            "factors": reasons[:5],
        }


anomaly_scorer = AnomalyScorer()
