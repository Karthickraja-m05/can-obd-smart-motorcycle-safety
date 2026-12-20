"""Stage 5 verification tests for Fault Detection, Safety Classification, Deduplication & Recovery."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.fault_detector import FaultDetector


def make_telematics_snapshot(
    *,
    coolant: float = 85.0,
    oil: float = 3.0,
    brake: float = 80.0,
    battery: float = 13.8,
    rpm: int = 2200,
    connected: bool = True,
    stale_data: bool = False,
    can_comm_failure: bool = False,
) -> Dict[str, Any]:
    return {
        "device_id": "ESP32-2",
        "connected": connected,
        "connection_status": "STALE_TIMEOUT" if stale_data else ("ONLINE" if connected else "DISCONNECTED"),
        "stale_data": stale_data,
        "can_comm_failure": can_comm_failure,
        "latest_readings": {
            "coolant_temp_c": {"value": coolant, "stale": stale_data},
            "oil_pressure_bar": {"value": oil, "stale": stale_data},
            "brake_pad_remaining_pct": {"value": brake, "stale": stale_data},
            "battery_voltage_v": {"value": battery, "stale": stale_data},
            "engine_rpm": {"value": rpm, "stale": stale_data},
        },
    }


def test_normal_warning_and_critical_classifications() -> None:
    detector = FaultDetector()

    # Normal
    norm = detector.evaluate(make_telematics_snapshot(coolant=99.9, oil=1.8, brake=30.1, battery=12.0, rpm=2000))
    assert norm["overall_status"] == "NORMAL"
    assert norm["overall_color"] == "green"
    assert norm["active_fault_count"] == 0
    assert norm["advisory_only"] is True
    assert "no automatic engine shutdown" in norm["auto_control_note"].lower()
    assert "not manufacturer-certified" in norm["threshold_disclaimer"].lower()

    # Warning boundaries
    warn_coolant = detector.evaluate(make_telematics_snapshot(coolant=100.0))
    assert warn_coolant["overall_status"] == "WARNING"
    assert warn_coolant["overall_color"] == "yellow"

    warn_oil = detector.evaluate(make_telematics_snapshot(oil=1.5, rpm=1800))
    assert warn_oil["overall_status"] == "WARNING"
    assert warn_oil["overall_color"] == "yellow"

    warn_brake = detector.evaluate(make_telematics_snapshot(brake=30.0))
    assert warn_brake["overall_status"] == "WARNING"
    assert warn_brake["overall_color"] == "yellow"

    warn_batt = detector.evaluate(make_telematics_snapshot(battery=11.5, rpm=1800))
    assert warn_batt["overall_status"] == "WARNING"
    assert warn_batt["overall_color"] == "yellow"

    # Critical boundaries
    crit_coolant = detector.evaluate(make_telematics_snapshot(coolant=110.0))
    assert crit_coolant["overall_status"] == "CRITICAL"
    assert crit_coolant["overall_color"] == "red"

    crit_oil = detector.evaluate(make_telematics_snapshot(oil=0.95, rpm=1800))
    assert crit_oil["overall_status"] == "CRITICAL"
    assert crit_oil["overall_color"] == "red"

    crit_brake = detector.evaluate(make_telematics_snapshot(brake=15.0))
    assert crit_brake["overall_status"] == "CRITICAL"
    assert crit_brake["overall_color"] == "red"

    crit_batt = detector.evaluate(make_telematics_snapshot(battery=10.9, rpm=1800))
    assert crit_batt["overall_status"] == "CRITICAL"
    assert crit_batt["overall_color"] == "red"


def test_simultaneous_faults_and_engine_off_suppression() -> None:
    detector = FaultDetector()

    # Simultaneous: Warning coolant (105°C) + Critical brake (10%) + Warning battery (11.4V)
    sim = detector.evaluate(make_telematics_snapshot(coolant=105.0, brake=10.0, battery=11.4, rpm=3000))
    assert sim["overall_status"] == "CRITICAL"
    assert sim["overall_color"] == "red"
    assert sim["active_fault_count"] == 3
    keys = {a["key"] for a in sim["active_alerts"]}
    assert keys == {"coolant_temp_c", "brake_pad_remaining_pct", "battery_voltage_v"}

    # Engine intentionally stopped (rpm = 0): low oil pressure (0.0 bar) & battery (11.2V) must be suppressed
    engine_off = detector.evaluate(make_telematics_snapshot(coolant=85.0, oil=0.0, brake=80.0, battery=11.2, rpm=0))
    assert engine_off["overall_status"] == "NORMAL"
    assert engine_off["overall_color"] == "green"
    assert engine_off["active_fault_count"] == 0
    assert engine_off["parameter_statuses"]["oil_pressure_bar"]["suppressed"] is True
    assert engine_off["parameter_statuses"]["battery_voltage_v"]["suppressed"] is True


def test_communication_failure_data_unavailable_deduplication_and_recovery() -> None:
    detector = FaultDetector()

    # Start normal
    detector.evaluate(make_telematics_snapshot())

    # Trigger critical coolant repeatedly (3 ticks) -> must log only 1 FAULT entry (no duplicates)
    for _ in range(3):
        res = detector.evaluate(make_telematics_snapshot(coolant=118.0))
        assert res["overall_status"] == "CRITICAL"
    assert len([h for h in res["fault_history"] if h["key"] == "coolant_temp_c"]) == 1

    # Recover back to normal -> must record 1 RECOVERY entry
    rec = detector.evaluate(make_telematics_snapshot(coolant=85.0))
    assert rec["overall_status"] == "NORMAL"
    coolant_events = [h for h in rec["fault_history"] if h["key"] == "coolant_temp_c"]
    assert len(coolant_events) == 2
    assert coolant_events[0]["event_type"] == "RECOVERY"

    # Simulate CAN communication failure / stale timeout -> DATA UNAVAILABLE (never NORMAL)
    comm_fail = detector.evaluate(
        make_telematics_snapshot(connected=True, stale_data=True, can_comm_failure=True)
    )
    assert comm_fail["overall_status"] == "DATA UNAVAILABLE"
    assert comm_fail["overall_color"] == "gray"
    assert comm_fail["parameter_statuses"]["coolant_temp_c"]["severity"] == "DATA UNAVAILABLE"

    # Recover communication -> NORMAL + RECOVERY event logged for CAN link
    comm_ok = detector.evaluate(make_telematics_snapshot())
    assert comm_ok["overall_status"] == "NORMAL"
    assert any(h["key"] == "can_link" and h["event_type"] == "RECOVERY" for h in comm_ok["fault_history"])


def test_configurable_thresholds_and_stage5_api_websocket() -> None:
    detector = FaultDetector()
    detector.set_thresholds({"coolant_warning_c": 90.0, "coolant_critical_c": 95.0})
    snap = detector.evaluate(make_telematics_snapshot(coolant=92.0))
    assert snap["overall_status"] == "WARNING"
    detector.reset_thresholds()
    snap_default = detector.evaluate(make_telematics_snapshot(coolant=92.0))
    assert snap_default["overall_status"] == "NORMAL"

    with TestClient(app) as client:
        resp = client.get("/api/faults/state")
        assert resp.status_code == 200
        assert resp.json()["stage"] == 5

        with client.websocket_connect("/ws/telemetry") as ws:
            seen = set()
            for _ in range(5):
                seen.add(ws.receive_json()["type"])
            assert "fault_telemetry" in seen

            ws.send_json({"type": "fault_set_thresholds", "payload": {"coolant_warning_c": 95.0}})
            f_msg = ws.receive_json()
            while f_msg.get("type") != "fault_telemetry" or f_msg["data"]["thresholds"]["coolant_warning_c"] != 95.0:
                f_msg = ws.receive_json()
            assert f_msg["data"]["thresholds"]["coolant_warning_c"] == 95.0

            ws.send_json({"type": "fault_reset_thresholds"})
            f_rst = ws.receive_json()
            while f_rst.get("type") != "fault_telemetry" or f_rst["data"]["thresholds"]["coolant_warning_c"] != 100.0:
                f_rst = ws.receive_json()
            assert f_rst["data"]["thresholds"]["coolant_warning_c"] == 100.0
