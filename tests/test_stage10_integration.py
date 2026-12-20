"""Stage 10 final end-to-end integration and CSV export verification tests."""

from __future__ import annotations

import csv
import io
import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app


def test_stage10_full_e2e_scenario_switching_reset_and_csv_exports() -> None:
    with TestClient(app) as client:
        overview = client.get("/api/system/overview").json()
        assert overview["current_stage"] == 10

        # Start engine, inject gradual overheating or critical coolant, verify full propagation
        with client.websocket_connect("/ws/telemetry") as ws:
            for _ in range(8):
                ws.receive_json()

            # Switch scenario -> invalid_can_frame -> then gradual_overheating -> then reset
            ws.send_json({"type": "demo_control", "action": "start_scenario", "scenario_id": "invalid_can_frame"})
            d1 = ws.receive_json()
            while d1.get("type") != "demo_telemetry" or d1["data"]["active_scenario_id"] != "invalid_can_frame":
                d1 = ws.receive_json()

            # Wait for 1 Hz tick to process injected invalid frames on VirtualBus
            tbox_msg = ws.receive_json()
            while tbox_msg.get("type") != "telematics_telemetry" or tbox_msg["data"]["counters"]["rejected_frames"] < 1:
                tbox_msg = ws.receive_json()
            assert tbox_msg["data"]["counters"]["rejected_frames"] >= 3

            # Trigger critical coolant via ECU -> VirtualBus -> Telematics -> Faults -> Hardware
            ws.send_json({"type": "demo_control", "action": "stop"})
            ws.send_json({"type": "ecu_command", "command": "start"})
            ws.send_json({"type": "ecu_set_inputs", "payload": {"coolant_adc": 3510}})

            hw_msg = ws.receive_json()
            while hw_msg.get("type") != "hardware_telemetry" or hw_msg["data"]["overall_status"] != "CRITICAL":
                hw_msg = ws.receive_json()
            assert hw_msg["data"]["leds"]["red"]["on"] is True
            assert hw_msg["data"]["buzzer"]["active"] is True

            # Verify CSV exports contain non-empty headers and simulated rows
            for endpoint, expected_header in [
                ("/api/export/sensors.csv", "coolant_temp_c"),
                ("/api/export/can-logs.csv", "payload_hex"),
                ("/api/export/fault-history.csv", "recommended_action"),
            ]:
                resp = client.get(endpoint)
                assert resp.status_code == 200
                assert "text/csv" in resp.headers["content-type"]
                rows = list(csv.reader(io.StringIO(resp.text)))
                assert len(rows) >= 2
                assert expected_header in rows[0]

            # Simulation reset restores clean NORMAL/STANDBY state
            ws.send_json({"type": "demo_control", "action": "reset"})
            hw_rst = ws.receive_json()
            while hw_rst.get("type") != "hardware_telemetry" or hw_rst["data"]["overall_status"] != "NORMAL":
                hw_rst = ws.receive_json()
            assert hw_rst["data"]["leds"]["green"]["on"] is True
            assert hw_rst["data"]["buzzer"]["active"] is False
