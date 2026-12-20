"""Stage 8 verification tests for synchronized Rider Dashboard telemetry, warnings, and shared state."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app


def test_stage8_shared_state_and_warning_synchronization() -> None:
    with TestClient(app) as client:
        # Verify overview reports Stage 8
        overview = client.get("/api/system/overview").json()
        assert overview["current_stage"] >= 8

        with client.websocket_connect("/ws/telemetry") as ws:
            seen_types = set()
            for _ in range(7):
                seen_types.add(ws.receive_json()["type"])
            assert {
                "stage1_heartbeat",
                "ecu_telemetry",
                "can_telemetry",
                "telematics_telemetry",
                "fault_telemetry",
                "predictive_telemetry",
                "hardware_telemetry",
            } <= seen_types

            # Start engine and push critical coolant (120°C -> ADC ~3510) and speed/RPM
            ws.send_json({"type": "ecu_command", "command": "start"})
            ws.send_json(
                {
                    "type": "ecu_set_inputs",
                    "payload": {
                        "coolant_adc": 3510,
                        "vehicle_speed_kmh": 92.0,
                        "engine_rpm": 5800,
                    },
                }
            )

            # Collect next 1s synchronized broadcast across telematics, fault, and hardware
            latest = {}
            while not (
                latest.get("telematics", {}).get("latest_readings", {}).get("vehicle_speed_kmh", {}).get("value") == 92.0
                and latest.get("fault", {}).get("overall_status") == "CRITICAL"
                and latest.get("hardware", {}).get("buzzer", {}).get("active") is True
            ):
                msg = ws.receive_json()
                t = msg.get("type")
                if t == "telematics_telemetry":
                    latest["telematics"] = msg["data"]
                elif t == "fault_telemetry":
                    latest["fault"] = msg["data"]
                elif t == "hardware_telemetry":
                    latest["hardware"] = msg["data"]

            # Confirm telematics, fault, and hardware (OLED/LED/Buzzer) are all synchronized
            assert latest["telematics"]["latest_readings"]["engine_rpm"]["value"] == 5800
            assert latest["fault"]["active_fault_count"] >= 1
            assert latest["hardware"]["leds"]["red"]["on"] is True
            assert latest["hardware"]["buzzer"]["active"] is True

            # Reset back to clean default state
            ws.send_json({"type": "ecu_command", "command": "reset"})
