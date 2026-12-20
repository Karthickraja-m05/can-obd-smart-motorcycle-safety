"""
Stage 6 — Predictive Safety Monitoring and Trend Analysis Module.

Uses timestamped historical sensor readings received through the virtual CAN
network (ESP32-2 Telematics Box) to compute:
- Rolling buffers of >= 60 recent samples per sensor (default capacity: 90).
- Moving average smoothing (to reduce sensor jitter & false warnings).
- Ordinary least-squares (OLS) linear regression trend estimation.
- Rate of change (unit/s and unit/min).
- Projected future value at a configurable prediction horizon (default: 30s).
- Estimated time to reach the critical threshold (omitted when data is
  insufficient, stale, flat, or moving away from the critical threshold).

Disclaimer:
- This is a deterministic moving-average and linear-regression trend estimator
  for software simulation only. It is NOT a trained machine learning model
  and NOT a validated real-world failure predictor.
"""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional, Tuple

from simulation.fault_detector import FaultThresholds


ALGORITHM_DISCLAIMER = (
    "Deterministic moving-average and linear-regression trend estimator for simulation only — "
    "NOT a trained machine learning model or validated real-world failure predictor."
)

MIN_SAMPLES_REQUIRED = 10
DEFAULT_BUFFER_CAPACITY = 90  # >= 60 samples per sensor
DEFAULT_HORIZON_SEC = 30.0


@dataclass
class PredictiveConfig:
    """Configurable horizon, smoothing, and minimum-trend parameters."""

    prediction_horizon_sec: float = DEFAULT_HORIZON_SEC
    smoothing_window: int = 5
    moving_avg_window: int = 10
    regression_window: int = 20
    min_coolant_slope_c_per_sec: float = 0.05
    min_oil_slope_bar_per_sec: float = 0.015
    min_brake_slope_pct_per_sec: float = 0.05
    accelerated_brake_wear_pct_per_sec: float = 0.15
    min_battery_slope_v_per_sec: float = 0.015

    def validate(self) -> None:
        if not (5.0 <= self.prediction_horizon_sec <= 300.0):
            raise ValueError("Prediction horizon must be between 5 and 300 seconds.")
        if not (1 <= self.smoothing_window <= 15):
            raise ValueError("Smoothing window must be between 1 and 15 samples.")
        if not (5 <= self.regression_window <= DEFAULT_BUFFER_CAPACITY):
            raise ValueError(f"Regression window must be between 5 and {DEFAULT_BUFFER_CAPACITY}.")


SENSOR_TREND_META: Dict[str, Dict[str, Any]] = {
    "coolant_temp_c": {
        "parameter": "Coolant Temperature",
        "unit": "°C",
        "decimals": 2,
        "direction": "high",
        "min_slope_field": "min_coolant_slope_c_per_sec",
        "requires_engine_running": False,
        "early_warning_label": "RAPID COOLANT RISE",
    },
    "oil_pressure_bar": {
        "parameter": "Engine Oil Pressure",
        "unit": "bar",
        "decimals": 2,
        "direction": "low",
        "min_slope_field": "min_oil_slope_bar_per_sec",
        "requires_engine_running": True,
        "early_warning_label": "PERSISTENT OIL PRESSURE DROP",
    },
    "brake_pad_remaining_pct": {
        "parameter": "Brake Pad Remaining",
        "unit": "%",
        "decimals": 2,
        "direction": "low",
        "min_slope_field": "min_brake_slope_pct_per_sec",
        "requires_engine_running": False,
        "early_warning_label": "BRAKE PAD DEPLETION TREND",
    },
    "battery_voltage_v": {
        "parameter": "Battery Voltage",
        "unit": "V",
        "decimals": 2,
        "direction": "low",
        "min_slope_field": "min_battery_slope_v_per_sec",
        "requires_engine_running": True,
        "early_warning_label": "BATTERY VOLTAGE DROP",
    },
}


def _parse_iso_epoch_sec(ts_str: str) -> float:
    return datetime.fromisoformat(ts_str).timestamp()


def _trailing_moving_average(values: List[float], window: int) -> List[float]:
    if window <= 1 or len(values) <= 1:
        return list(values)
    smoothed: List[float] = []
    for idx in range(len(values)):
        start = max(0, idx - window + 1)
        chunk = values[start : idx + 1]
        smoothed.append(sum(chunk) / len(chunk))
    return smoothed


def _ordinary_least_squares(xs: List[float], ys: List[float]) -> Tuple[float, float]:
    """Return (slope, intercept) for y = slope * x + intercept."""
    n = len(xs)
    if n < 2:
        return 0.0, ys[-1] if ys else 0.0
    x_mean = sum(xs) / n
    y_mean = sum(ys) / n
    denom = sum((x - x_mean) ** 2 for x in xs)
    if denom <= 1e-9:
        return 0.0, y_mean
    numer = sum((x - x_mean) * (y - y_mean) for x, y in zip(xs, ys))
    slope = numer / denom
    intercept = y_mean - slope * x_mean
    return slope, intercept


class PredictiveAnalyzer:
    """
    Rolling-buffer trend estimator and early-warning generator fed exclusively
    from CAN-decoded telematics readings.
    """

    def __init__(self, buffer_capacity: int = DEFAULT_BUFFER_CAPACITY) -> None:
        if buffer_capacity < 60:
            raise ValueError("Rolling buffer capacity must be at least 60 samples per sensor.")
        self._lock = threading.Lock()
        self.buffer_capacity = buffer_capacity
        self.config = PredictiveConfig()
        self._buffers: Dict[str, Deque[Dict[str, Any]]] = {
            key: deque(maxlen=buffer_capacity) for key in SENSOR_TREND_META
        }
        self._last_ingested_ts_by_key: Dict[str, str] = {}
        self._last_snapshot: Optional[Dict[str, Any]] = None

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def set_config(self, updates: Dict[str, Any]) -> PredictiveConfig:
        with self._lock:
            candidate = PredictiveConfig(
                prediction_horizon_sec=float(
                    updates.get("prediction_horizon_sec", self.config.prediction_horizon_sec)
                ),
                smoothing_window=int(updates.get("smoothing_window", self.config.smoothing_window)),
                moving_avg_window=int(updates.get("moving_avg_window", self.config.moving_avg_window)),
                regression_window=int(updates.get("regression_window", self.config.regression_window)),
                min_coolant_slope_c_per_sec=float(
                    updates.get("min_coolant_slope_c_per_sec", self.config.min_coolant_slope_c_per_sec)
                ),
                min_oil_slope_bar_per_sec=float(
                    updates.get("min_oil_slope_bar_per_sec", self.config.min_oil_slope_bar_per_sec)
                ),
                min_brake_slope_pct_per_sec=float(
                    updates.get("min_brake_slope_pct_per_sec", self.config.min_brake_slope_pct_per_sec)
                ),
                accelerated_brake_wear_pct_per_sec=float(
                    updates.get(
                        "accelerated_brake_wear_pct_per_sec",
                        self.config.accelerated_brake_wear_pct_per_sec,
                    )
                ),
                min_battery_slope_v_per_sec=float(
                    updates.get("min_battery_slope_v_per_sec", self.config.min_battery_slope_v_per_sec)
                ),
            )
            candidate.validate()
            self.config = candidate
            return self.config

    def reset_config(self) -> PredictiveConfig:
        with self._lock:
            self.config = PredictiveConfig()
            return self.config

    def clear_buffers(self) -> None:
        with self._lock:
            for buf in self._buffers.values():
                buf.clear()
            self._last_ingested_ts_by_key.clear()

    def ingest_and_analyze(
        self,
        telematics_snapshot: Dict[str, Any],
        thresholds: Optional[FaultThresholds] = None,
    ) -> Dict[str, Any]:
        """Ingest valid fresh CAN readings from ESP32-2 and compute trend predictions."""
        thresh = thresholds or FaultThresholds()

        with self._lock:
            connected = bool(telematics_snapshot.get("connected", False))
            stale_data = bool(telematics_snapshot.get("stale_data", False))
            comm_failure = bool(telematics_snapshot.get("can_comm_failure", False))
            readings = telematics_snapshot.get("latest_readings") or {}

            data_healthy = connected and (not stale_data) and (not comm_failure)

            if data_healthy:
                for key in SENSOR_TREND_META:
                    r = readings.get(key)
                    if r is not None and not r.get("stale", False):
                        ts_str = str(r.get("received_at") or self._now_iso())
                        if self._last_ingested_ts_by_key.get(key) != ts_str:
                            self._last_ingested_ts_by_key[key] = ts_str
                            epoch_sec = _parse_iso_epoch_sec(ts_str)
                            self._buffers[key].append(
                                {
                                    "timestamp": ts_str,
                                    "time_label": datetime.fromisoformat(ts_str).strftime("%H:%M:%S"),
                                    "epoch_sec": epoch_sec,
                                    "value": float(r["value"]),
                                }
                            )

            rpm_entry = readings.get("engine_rpm")
            is_engine_running = bool(rpm_entry and float(rpm_entry.get("value", 0.0)) > 0.0)

            sensors_out: Dict[str, Dict[str, Any]] = {}
            early_warnings: List[Dict[str, Any]] = []

            for key, meta in SENSOR_TREND_META.items():
                result = self._analyze_sensor(
                    key=key,
                    meta=meta,
                    thresholds=thresh,
                    data_healthy=data_healthy,
                    is_engine_running=is_engine_running,
                )
                sensors_out[key] = result
                if result["early_warning"]:
                    early_warnings.append(
                        {
                            "key": key,
                            "parameter": meta["parameter"],
                            "label": result["warning_label"],
                            "current_value": result["current_value"],
                            "predicted_value": result["predicted_value"],
                            "time_to_critical_sec": result["time_to_critical_sec"],
                            "rate_per_min": result["rate_per_min"],
                            "unit": meta["unit"],
                        }
                    )

            snapshot = {
                "simulated": True,
                "stage": 6,
                "algorithm_disclaimer": ALGORITHM_DISCLAIMER,
                "model_type": "Moving Average + Linear Regression (Non-ML)",
                "buffer_capacity": self.buffer_capacity,
                "min_samples_required": MIN_SAMPLES_REQUIRED,
                "data_healthy": data_healthy,
                "engine_running": is_engine_running,
                "evaluated_at": self._now_iso(),
                "config": asdict(self.config),
                "early_warning_count": len(early_warnings),
                "early_warnings": early_warnings,
                "sensors": sensors_out,
            }
            self._last_snapshot = snapshot
            return snapshot

    def _thresholds_for_sensor(self, key: str, thresholds: FaultThresholds) -> Tuple[float, float]:
        if key == "coolant_temp_c":
            return thresholds.coolant_warning_c, thresholds.coolant_critical_c
        if key == "oil_pressure_bar":
            return thresholds.oil_warning_below_bar, thresholds.oil_critical_below_bar
        if key == "brake_pad_remaining_pct":
            return thresholds.brake_warning_at_or_below_pct, thresholds.brake_critical_at_or_below_pct
        if key == "battery_voltage_v":
            return thresholds.battery_warning_below_v, thresholds.battery_critical_below_v
        raise KeyError(key)

    def _analyze_sensor(
        self,
        *,
        key: str,
        meta: Dict[str, Any],
        thresholds: FaultThresholds,
        data_healthy: bool,
        is_engine_running: bool,
    ) -> Dict[str, Any]:
        buf = list(self._buffers[key])
        sample_count = len(buf)
        warn_thresh, crit_thresh = self._thresholds_for_sensor(key, thresholds)
        horizon = self.config.prediction_horizon_sec
        min_slope = float(getattr(self.config, meta["min_slope_field"]))
        decimals = int(meta["decimals"])
        unit = str(meta["unit"])

        current_val: Optional[float] = round(buf[-1]["value"], decimals) if buf else None
        recent_avg: Optional[float] = None
        if buf:
            avg_slice = [p["value"] for p in buf[-self.config.moving_avg_window :]]
            recent_avg = round(sum(avg_slice) / len(avg_slice), decimals)

        # Build historical chart points (visually distinct from predicted trajectory)
        chart_series: List[Dict[str, Any]] = [
            {
                "label": p["time_label"],
                "historical": round(p["value"], decimals),
                "predicted": None,
                "kind": "historical",
            }
            for p in buf
        ]

        base_payload: Dict[str, Any] = {
            "key": key,
            "parameter": meta["parameter"],
            "unit": unit,
            "sample_count": sample_count,
            "min_samples_required": MIN_SAMPLES_REQUIRED,
            "buffer_capacity": self.buffer_capacity,
            "current_value": current_val,
            "recent_average": recent_avg,
            "warning_threshold": warn_thresh,
            "critical_threshold": crit_thresh,
            "rate_per_sec": None,
            "rate_per_min": None,
            "predicted_value": None,
            "time_to_critical_sec": None,
            "trend_direction": "UNAVAILABLE",
            "early_warning": False,
            "accelerated_brake_wear": False,
            "warning_label": None,
            "status": "STALE / UNAVAILABLE",
            "status_reason": "CAN telemetry stale or unavailable.",
            "chart_series": chart_series,
        }

        if not data_healthy:
            return base_payload

        if sample_count < MIN_SAMPLES_REQUIRED:
            base_payload["trend_direction"] = "INSUFFICIENT_DATA"
            base_payload["status"] = "INSUFFICIENT DATA"
            base_payload["status_reason"] = (
                f"Collecting CAN baseline ({sample_count}/{MIN_SAMPLES_REQUIRED} minimum valid samples)."
            )
            return base_payload

        # Regression over recent window with moving-average smoothing
        window_pts = buf[-self.config.regression_window :]
        t0 = window_pts[0]["epoch_sec"]
        xs = [p["epoch_sec"] - t0 for p in window_pts]
        raw_ys = [p["value"] for p in window_pts]
        w = min(self.config.smoothing_window, len(raw_ys))
        smoothed_ys = _trailing_moving_average(raw_ys, w)

        # Use full-window moving-average points (skipping partial warm-up) so linear trends keep exact slope
        if len(smoothed_ys) >= w + 4 and w > 1:
            reg_xs = xs[w - 1 :]
            reg_ys = smoothed_ys[w - 1 :]
        else:
            reg_xs = xs
            reg_ys = smoothed_ys

        slope, _intercept = _ordinary_least_squares(reg_xs, reg_ys)
        rate_per_sec = round(slope, 4)
        rate_per_min = round(slope * 60.0, 2)

        assert current_val is not None
        predicted_val = round(current_val + slope * horizon, decimals)

        direction = meta["direction"]
        suppressed_engine_off = bool(meta["requires_engine_running"] and not is_engine_running)

        ttc_sec: Optional[float] = None
        early_warning = False
        accelerated_wear = False
        warning_label: Optional[str] = None

        if direction == "high":
            if slope >= min_slope:
                trend_dir = "INCREASING"
                if current_val >= crit_thresh:
                    status = "CRITICAL"
                    status_reason = f"Current reading ({current_val} {unit}) is already at/above critical ({crit_thresh} {unit})."
                    ttc_sec = 0.0
                else:
                    ttc_sec = round((crit_thresh - current_val) / slope, 1)
                    if predicted_val >= warn_thresh or ttc_sec <= horizon * 2.0:
                        early_warning = True
                        warning_label = meta["early_warning_label"]
                        status = "EARLY WARNING"
                        status_reason = (
                            f"Rapidly increasing (+{rate_per_min:.2f} {unit}/min); projected {predicted_val} {unit} "
                            f"in {int(horizon)}s (est. critical in {ttc_sec:.1f}s)."
                        )
                    else:
                        status = "MONITORING RISE"
                        status_reason = f"Gradual upward trend (+{rate_per_min:.2f} {unit}/min)."
            elif slope <= -min_slope:
                trend_dir = "DECREASING (SAFE)"
                status = "NORMAL"
                status_reason = "Moving away from critical high threshold; no time-to-critical estimate."
            else:
                trend_dir = "FLAT"
                status = "NORMAL"
                status_reason = "Trend is flat/stable; no time-to-critical estimate."
        else:
            # Low-side critical threshold (oil pressure, brake pad, battery voltage)
            if slope <= -min_slope:
                trend_dir = "DECREASING"
                if key == "brake_pad_remaining_pct" and slope <= -self.config.accelerated_brake_wear_pct_per_sec:
                    accelerated_wear = True

                if suppressed_engine_off:
                    status = "SUPPRESSED (ENGINE OFF)"
                    status_reason = "Engine stopped; decreasing check suppressed and no critical ETA issued."
                elif current_val <= crit_thresh:
                    status = "CRITICAL"
                    status_reason = f"Current reading ({current_val} {unit}) is already at/below critical ({crit_thresh} {unit})."
                    ttc_sec = 0.0
                else:
                    ttc_sec = round((current_val - crit_thresh) / abs(slope), 1)
                    if accelerated_wear or predicted_val <= warn_thresh or ttc_sec <= horizon * 2.0:
                        early_warning = True
                        warning_label = (
                            "ACCELERATED BRAKE WEAR"
                            if accelerated_wear
                            else str(meta["early_warning_label"])
                        )
                        status = "EARLY WARNING"
                        status_reason = (
                            f"{'Accelerated brake wear detected! ' if accelerated_wear else ''}"
                            f"Decreasing ({rate_per_min:.2f} {unit}/min); projected {predicted_val} {unit} "
                            f"in {int(horizon)}s (est. critical in {ttc_sec:.1f}s)."
                        )
                    else:
                        status = "MONITORING DROP"
                        status_reason = f"Gradual downward trend ({rate_per_min:.2f} {unit}/min)."
            elif slope >= min_slope:
                trend_dir = "INCREASING (SAFE)"
                status = "NORMAL"
                status_reason = "Moving away from critical low threshold; no time-to-critical estimate."
            else:
                trend_dir = "FLAT"
                status = "NORMAL"
                status_reason = "Trend is flat/stable; no time-to-critical estimate."

        # Append bridge point + projected future trajectory points (visually distinct predicted series)
        if chart_series:
            chart_series[-1]["predicted"] = current_val
            steps = 6
            for step_idx in range(1, steps + 1):
                dt = (horizon / steps) * step_idx
                proj = round(current_val + slope * dt, decimals)
                chart_series.append(
                    {
                        "label": f"+{int(round(dt))}s",
                        "historical": None,
                        "predicted": proj,
                        "kind": "predicted",
                    }
                )

        return {
            **base_payload,
            "rate_per_sec": rate_per_sec,
            "rate_per_min": rate_per_min,
            "predicted_value": predicted_val,
            "time_to_critical_sec": ttc_sec,
            "trend_direction": trend_dir,
            "early_warning": early_warning,
            "accelerated_brake_wear": accelerated_wear,
            "warning_label": warning_label,
            "status": status,
            "status_reason": status_reason,
            "chart_series": chart_series,
        }

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            if self._last_snapshot is not None:
                return self._last_snapshot
            return {
                "simulated": True,
                "stage": 6,
                "algorithm_disclaimer": ALGORITHM_DISCLAIMER,
                "model_type": "Moving Average + Linear Regression (Non-ML)",
                "buffer_capacity": self.buffer_capacity,
                "min_samples_required": MIN_SAMPLES_REQUIRED,
                "data_healthy": False,
                "engine_running": False,
                "evaluated_at": None,
                "config": asdict(self.config),
                "early_warning_count": 0,
                "early_warnings": [],
                "sensors": {},
            }
