import threading
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sqlalchemy.orm import Session
from app.models.fraud import TransactionEvent


class AnomalyScorer:
    """Combines scikit-learn IsolationForest scoring (recalibrated from DB) with graph heuristics."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.scaler = StandardScaler()
        self.model = IsolationForest(contamination=0.12, random_state=42, n_estimators=100)
        self.model_source = "baseline"
        self.training_samples = 0
        self._fit_baseline()

    def _fit_baseline(self) -> None:
        rng = np.random.default_rng(42)
        amounts = rng.lognormal(mean=5.4, sigma=0.8, size=240)
        hours = rng.integers(8, 21, size=240)
        shared_dev = rng.choice([1, 1, 1, 2], size=240)
        shared_ip = rng.choice([1, 1, 2], size=240)
        cycles = rng.choice([0, 0, 0, 0, 1], size=240)
        vel = rng.integers(1, 4, size=240)
        matrix = np.column_stack([np.log1p(amounts), hours, shared_dev, shared_ip, cycles, vel])
        with self._lock:
            scaled = self.scaler.fit_transform(matrix)
            self.model.fit(scaled)
            self.model_source = "baseline"
            self.training_samples = len(matrix)

    def recalibrate_from_db(self, db: Session) -> bool:
        rows = db.query(TransactionEvent).order_by(TransactionEvent.occurred_at.desc()).limit(1000).all()
        if len(rows) < 10:
            return False
        feats = []
        for tx in rows:
            gs = (tx.explanation or {}).get("graph_signals", {})
            feats.append([
                np.log1p(float(tx.amount)),
                tx.occurred_at.hour if tx.occurred_at else 12,
                max(1, int(gs.get("shared_device_accounts", 1))),
                max(1, int(gs.get("shared_ip_accounts", 1))),
                1.0 if gs.get("has_transfer_cycle") else 0.0,
                max(1, int(gs.get("recent_tx_count", 1))),
            ])
        matrix = np.array(feats, dtype=float)
        with self._lock:
            scaler = StandardScaler()
            model = IsolationForest(contamination=0.15, random_state=42, n_estimators=100)
            scaled = scaler.fit_transform(matrix)
            model.fit(scaled)
            self.scaler = scaler
            self.model = model
            self.model_source = "calibrated_db"
            self.training_samples = len(matrix)
        return True

    def score_transaction(
        self,
        *,
        amount: float,
        hour_utc: int,
        graph_signals: dict,
        recent_tx_count: int,
        entity_risk_modifier: float,
        is_watchlisted: bool = False,
    ) -> tuple[float, str, dict]:
        shared_dev = max(1, graph_signals.get("shared_device_accounts", 1))
        shared_ip = max(1, graph_signals.get("shared_ip_accounts", 1))
        has_cycle = 1.0 if graph_signals.get("has_transfer_cycle") else 0.0
        pagerank = float(graph_signals.get("pagerank", 0.0))

        features = np.array(
            [[np.log1p(amount), hour_utc, shared_dev, shared_ip, has_cycle, max(1, recent_tx_count)]]
        )
        with self._lock:
            scaled = self.scaler.transform(features)
            raw_normality = float(self.model.decision_function(scaled)[0])
            ml_source = self.model_source
        ml_risk = max(0.0, min(55.0, (0.25 - raw_normality) * 110.0))

        reasons = []
        heuristic_risk = 0.0

        if shared_dev >= 2:
            pts = min(28.0, 12.0 * (shared_dev - 1))
            heuristic_risk += pts
            reasons.append({"signal": "SHARED_DEVICE_CLUSTER", "contribution": round(pts, 1), "detail": f"Device shared across {shared_dev} distinct accounts"})
        if shared_ip >= 2:
            pts = min(18.0, 8.0 * (shared_ip - 1))
            heuristic_risk += pts
            reasons.append({"signal": "SHARED_IP_ORIGIN", "contribution": round(pts, 1), "detail": f"IP address linked to {shared_ip} accounts"})
        if has_cycle:
            heuristic_risk += 24.0
            reasons.append({"signal": "CIRCULAR_FLOW_DETECTED", "contribution": 24.0, "detail": "Funds loop back to originating cluster within <= 3 hops"})
        if amount >= 5000.0:
            pts = min(20.0, (amount / 5000.0) * 8.0)
            heuristic_risk += pts
            reasons.append({"signal": "HIGH_VALUE_TRANSFER", "contribution": round(pts, 1), "detail": f"Transfer amount ${amount:,.2f} exceeds baseline threshold"})
        if recent_tx_count >= 4:
            pts = min(15.0, recent_tx_count * 3.0)
            heuristic_risk += pts
            reasons.append({"signal": "VELOCITY_BURST", "contribution": round(pts, 1), "detail": f"{recent_tx_count} outbound transfers within 24h window"})
        if hour_utc < 5 or hour_utc >= 23:
            heuristic_risk += 8.0
            reasons.append({"signal": "OFF_HOURS_ACTIVITY", "contribution": 8.0, "detail": f"Executed at {hour_utc:02d}:00 UTC outside standard hours"})
        if pagerank >= 0.25:
            pts = min(10.0, round(pagerank * 20.0, 1))
            heuristic_risk += pts
            reasons.append({"signal": "CENTRALITY_HUB", "contribution": pts, "detail": f"Elevated transfer PageRank ({pagerank:.3f})"})
        if is_watchlisted:
            heuristic_risk += 12.0
            reasons.append({"signal": "WATCHLISTED_ENTITY", "contribution": 12.0, "detail": "Linked to watchlisted fraud entity"})
        if entity_risk_modifier != 0.0:
            heuristic_risk += entity_risk_modifier
            reasons.append({"signal": "ANALYST_FEEDBACK_PRIOR", "contribution": round(entity_risk_modifier, 1), "detail": "Adjusted from historical analyst case verdicts"})

        reasons.append({"signal": "ISOLATION_FOREST_ML", "contribution": round(ml_risk, 1), "detail": f"Unsupervised ML score ({ml_source}, {ml_risk:.1f} pts)"})
        total = max(1.0, min(99.5, round(ml_risk + heuristic_risk, 1)))
        band = "CRITICAL" if total >= 75.0 else ("HIGH" if total >= 55.0 else ("MEDIUM" if total >= 30.0 else "LOW"))
        reasons.sort(key=lambda r: abs(r["contribution"]), reverse=True)
        return total, band, {
            "ml_component": round(ml_risk, 1),
            "ml_model_source": ml_source,
            "graph_signals": {**graph_signals, "recent_tx_count": recent_tx_count},
            "factors": reasons[:5],
        }


anomaly_scorer = AnomalyScorer()
