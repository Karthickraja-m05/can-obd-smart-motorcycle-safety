"""Stage 6 verification tests for Moving-Average & Linear-Regression Predictive Safety Monitoring."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.predictive_analytics import MIN_SAMPLES_REQUIRED, PredictiveAnalyzer


def make_tbox_sample(
    idx: int,
    *,
    coolant: float = 85.0,
    oil: float = 3.0,
    brake: float = 80.0,
    battery: float = 13.8,
    rpm: int = 2400,
    stale: bool = False,
    connected: bool = True,
) -> Dict[str, Any]:
    ts = (datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc) + timedelta(seconds=idx)).isoformat()
    return {
        "device_id": "ESP32-2",
        "connected": connected,
        "stale_data": stale,
        "can_comm_failure": stale or (not connected),
        "latest_readings": {
            "coolant_temp_c": {"value": coolant, "received_at": ts, "stale": stale},
            "oil_pressure_bar": {"value": oil, "received_at": ts, "stale": stale},
            "brake_pad_remaining_pct": {"value": brake, "received_at": ts, "stale": stale},
            "battery_voltage_v": {"value": battery, "received_at": ts, "stale": stale},
            "engine_rpm": {"value": rpm, "received_at": ts, "stale": stale},
        },
    }


def test_insufficient_data_and_rolling_buffer_capacity() -> None:
    analyzer = PredictiveAnalyzer()
    assert analyzer.buffer_capacity >= 60
    assert analyzer.config.prediction_horizon_sec == 30.0
    assert "not a trained machine learning model" in analyzer.get_snapshot()["algorithm_disclaimer"].lower()

    # Feed 9 samples (< 10 required) -> no predictions or TTC
    snap = {}
    for i in range(MIN_SAMPLES_REQUIRED - 1):
        snap = analyzer.ingest_and_analyze(make_tbox_sample(i, coolant=80.0 + i * 1.0))

    coolant_res = snap["sensors"]["coolant_temp_c"]
    assert coolant_res["sample_count"] == 9
    assert coolant_res["status"] == "INSUFFICIENT DATA"
    assert coolant_res["predicted_value"] is None
    assert coolant_res["time_to_critical_sec"] is None
    assert coolant_res["early_warning"] is False

    # Feed up to 75 samples total -> rolling buffer retains >= 60 samples
    for i in range(MIN_SAMPLES_REQUIRED - 1, 75):
        snap = analyzer.ingest_and_analyze(make_tbox_sample(i, coolant=85.0))
    assert snap["sensors"]["coolant_temp_c"]["sample_count"] >= 60


def test_increasing_coolant_early_warning_before_critical() -> None:
    analyzer = PredictiveAnalyzer()

    # Coolant rising steadily at +1.0 °C/s from 80°C to 93°C (still well below 110°C critical!)
    snap = {}
    for i in range(14):
        snap = analyzer.ingest_and_analyze(make_tbox_sample(i, coolant=80.0 + i * 1.0))

    c = snap["sensors"]["coolant_temp_c"]
    assert c["current_value"] == 93.0
    assert c["current_value"] < 110.0  # Current reading remains below critical threshold
    assert c["early_warning"] is True
    assert c["status"] == "EARLY WARNING"
    assert c["rate_per_sec"] > 0.9
    assert c["predicted_value"] > 110.0
    assert c["time_to_critical_sec"] is not None
    assert 15.0 <= c["time_to_critical_sec"] <= 19.0
    assert any(p["kind"] == "predicted" and p["predicted"] is not None for p in c["chart_series"])
    assert any(p["kind"] == "historical" and p["historical"] is not None for p in c["chart_series"])


def test_decreasing_oil_brake_accelerated_wear_and_battery() -> None:
    analyzer = PredictiveAnalyzer()

    snap = {}
    for i in range(15):
        snap = analyzer.ingest_and_analyze(
            make_tbox_sample(
                i,
                oil=3.4 - i * 0.08,        # dropping 0.08 bar/s -> at 2.28 bar (above 1.0 critical)
                brake=60.0 - i * 0.6,      # dropping 0.6 %/s (accelerated wear!) -> at 51.6%
                battery=13.5 - i * 0.06,   # dropping 0.06 V/s -> at 12.66V (above 11.0 critical)
                rpm=2500,
            )
        )

    oil = snap["sensors"]["oil_pressure_bar"]
    assert oil["early_warning"] is True
    assert oil["time_to_critical_sec"] is not None and oil["time_to_critical_sec"] > 0

    brake = snap["sensors"]["brake_pad_remaining_pct"]
    assert brake["early_warning"] is True
    assert brake["accelerated_brake_wear"] is True
    assert brake["warning_label"] == "ACCELERATED BRAKE WEAR"
    assert brake["time_to_critical_sec"] is not None and brake["time_to_critical_sec"] > 0

    batt = snap["sensors"]["battery_voltage_v"]
    assert batt["early_warning"] is True
    assert batt["time_to_critical_sec"] is not None and batt["time_to_critical_sec"] > 0


def test_stable_moving_away_and_stale_omit_time_to_critical() -> None:
    analyzer = PredictiveAnalyzer()

    # 1. Stable / flat with minor +/-0.02 jitter (smoothed & below min trend)
    snap_flat = {}
    for i in range(15):
        jitter = 0.02 if i % 2 == 0 else -0.02
        snap_flat = analyzer.ingest_and_analyze(
            make_tbox_sample(i, coolant=85.0 + jitter, oil=3.0, brake=80.0, battery=13.8)
        )
    for key in ("coolant_temp_c", "oil_pressure_bar", "brake_pad_remaining_pct", "battery_voltage_v"):
        s = snap_flat["sensors"][key]
        assert s["early_warning"] is False
        assert s["time_to_critical_sec"] is None
        assert s["status"] == "NORMAL"

    # 2. Moving away from critical (coolant cooling down; brake/oil rising)
    analyzer_away = PredictiveAnalyzer()
    snap_away = {}
    for i in range(14):
        snap_away = analyzer_away.ingest_and_analyze(
            make_tbox_sample(
                i,
                coolant=98.0 - i * 0.5,
                oil=2.0 + i * 0.05,
                brake=40.0 + i * 0.5,
                battery=12.1 + i * 0.05,
            )
        )
    for key in ("coolant_temp_c", "oil_pressure_bar", "brake_pad_remaining_pct", "battery_voltage_v"):
        assert snap_away["sensors"][key]["time_to_critical_sec"] is None
        assert snap_away["sensors"][key]["early_warning"] is False

    # 3. Stale data omits predictions & TTC
    snap_stale = analyzer_away.ingest_and_analyze(make_tbox_sample(15, stale=True))
    assert snap_stale["data_healthy"] is False
    assert snap_stale["sensors"]["coolant_temp_c"]["status"] == "STALE / UNAVAILABLE"
    assert snap_stale["sensors"]["coolant_temp_c"]["time_to_critical_sec"] is None
    assert snap_stale["sensors"]["coolant_temp_c"]["predicted_value"] is None


def test_stage6_api_and_websocket_integration() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/predictive/state")
        assert resp.status_code == 200
        assert resp.json()["config"]["prediction_horizon_sec"] == 30.0

        with client.websocket_connect("/ws/telemetry") as ws:
            seen = set()
            for _ in range(6):
                seen.add(ws.receive_json()["type"])
            assert "predictive_telemetry" in seen

            ws.send_json({"type": "predictive_set_config", "payload": {"prediction_horizon_sec": 45.0}})
            p_msg = ws.receive_json()
            while p_msg.get("type") != "predictive_telemetry" or p_msg["data"]["config"]["prediction_horizon_sec"] != 45.0:
                p_msg = ws.receive_json()
            assert p_msg["data"]["config"]["prediction_horizon_sec"] == 45.0

            ws.send_json({"type": "predictive_reset_config"})
            p_rst = ws.receive_json()
            while p_rst.get("type") != "predictive_telemetry" or p_rst["data"]["config"]["prediction_horizon_sec"] != 30.0:
                p_rst = ws.receive_json()
            assert p_rst["data"]["config"]["prediction_horizon_sec"] == 30.0
