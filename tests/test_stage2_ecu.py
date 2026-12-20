"""Stage 2 verification tests for ESP32-1 Virtual Motorcycle ECU, 12-bit ADC formulas, and WebSocket controls."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.esp32_ecu import (
    DEFAULT_BRAKE_PAD_ADC,
    DEFAULT_COOLANT_ADC,
    DEFAULT_OIL_PRESSURE_ADC,
    VirtualMotorcycleECU,
    adc_to_brake_remaining_pct,
    adc_to_coolant_c,
    adc_to_oil_pressure_bar,
)


def test_esp32_adc_conversion_formulas() -> None:
    # Min ADC (0)
    assert adc_to_coolant_c(0) == 60.0
    assert adc_to_oil_pressure_bar(0) == 0.0
    assert adc_to_brake_remaining_pct(0) == 0.0

    # Max ADC (4095)
    assert adc_to_coolant_c(4095) == 130.0
    assert adc_to_oil_pressure_bar(4095) == 5.0
    assert adc_to_brake_remaining_pct(4095) == 100.0

    # Defaults (85°C, 3 bar, 80%)
    assert abs(adc_to_coolant_c(DEFAULT_COOLANT_ADC) - 85.0) <= 0.05
    assert abs(adc_to_oil_pressure_bar(DEFAULT_OIL_PRESSURE_ADC) - 3.0) <= 0.01
    assert abs(adc_to_brake_remaining_pct(DEFAULT_BRAKE_PAD_ADC) - 80.0) <= 0.05


def test_esp32_tick_and_lifecycle_commands() -> None:
    ecu = VirtualMotorcycleECU()
    snap0 = ecu.reset()
    assert snap0["ecu_id"] == "ESP32-1"
    assert snap0["simulated"] is True
    assert snap0["engine_running"] is False
    assert snap0["ecu_status"]["state"] == "STANDBY"

    # Start engine -> RUNNING, idle RPM & charging voltage
    started = ecu.start_engine()
    assert started["engine_running"] is True
    assert started["ecu_status"]["engine_state"] == "RUNNING"
    assert started["secondary"]["engine_rpm"] >= 1400

    # 1-second tick generates timestamped reading and serial line
    ticked = ecu.tick()
    assert ticked["sample_index"] == 1
    assert len(ticked["serial_logs"]) >= 2
    assert "#0001" in ticked["serial_logs"][-1]["message"]

    # Stop engine -> STOPPED, speed and RPM zeroed
    stopped = ecu.stop_engine()
    assert stopped["engine_running"] is False
    assert stopped["secondary"]["engine_rpm"] == 0
    assert stopped["secondary"]["vehicle_speed_kmh"] == 0.0


def test_rotating_each_potentiometer_updates_ecu_via_websocket() -> None:
    with TestClient(app) as client:
        client.post("/api/ecu/command", json={"command": "reset"})

        with client.websocket_connect("/ws/telemetry") as ws:
            # Consume initial stage1_heartbeat and initial ecu_telemetry
            msg1 = ws.receive_json()
            msg2 = ws.receive_json()
            assert msg1["type"] == "stage1_heartbeat"
            assert msg2["type"] == "ecu_telemetry"

            # 1. Rotate Coolant Potentiometer -> 4095 (130.0 °C)
            ws.send_json({"type": "ecu_set_inputs", "payload": {"coolant_adc": 4095}})
            resp_coolant = ws.receive_json()
            while resp_coolant.get("type") != "ecu_telemetry":
                resp_coolant = ws.receive_json()
            assert resp_coolant["data"]["adc"]["coolant_adc"] == 4095
            assert resp_coolant["data"]["converted"]["coolant_temp_c"] == 130.0
            assert resp_coolant["data"]["ecu_status"]["state"] == "CRITICAL"

            # 2. Rotate Oil Pressure Potentiometer -> 4095 (5.0 bar)
            ws.send_json({"type": "ecu_set_inputs", "payload": {"oil_pressure_adc": 4095}})
            resp_oil = ws.receive_json()
            while resp_oil.get("type") != "ecu_telemetry":
                resp_oil = ws.receive_json()
            assert resp_oil["data"]["adc"]["oil_pressure_adc"] == 4095
            assert resp_oil["data"]["converted"]["oil_pressure_bar"] == 5.0

            # 3. Rotate Brake Pad Potentiometer -> 0 (0.0 %)
            ws.send_json({"type": "ecu_set_inputs", "payload": {"brake_pad_adc": 0}})
            resp_brake = ws.receive_json()
            while resp_brake.get("type") != "ecu_telemetry":
                resp_brake = ws.receive_json()
            assert resp_brake["data"]["adc"]["brake_pad_adc"] == 0
            assert resp_brake["data"]["converted"]["brake_pad_remaining_pct"] == 0.0

            # 4. Start engine & adjust secondary parameters
            ws.send_json({"type": "ecu_command", "command": "start"})
            resp_start = ws.receive_json()
            while resp_start.get("type") != "ecu_telemetry":
                resp_start = ws.receive_json()
            assert resp_start["data"]["engine_running"] is True

            ws.send_json(
                {
                    "type": "ecu_set_inputs",
                    "payload": {
                        "vehicle_speed_kmh": 88.5,
                        "engine_rpm": 6200,
                        "battery_voltage_v": 14.1,
                    },
                }
            )
            resp_sec = ws.receive_json()
            while resp_sec.get("type") != "ecu_telemetry":
                resp_sec = ws.receive_json()
            assert resp_sec["data"]["secondary"]["vehicle_speed_kmh"] == 88.5
            assert resp_sec["data"]["secondary"]["engine_rpm"] == 6200
            assert resp_sec["data"]["secondary"]["battery_voltage_v"] == 14.1

            # 5. Reset ECU back to defaults
            ws.send_json({"type": "ecu_command", "command": "reset"})
            resp_reset = ws.receive_json()
            while resp_reset.get("type") != "ecu_telemetry":
                resp_reset = ws.receive_json()
            assert resp_reset["data"]["engine_running"] is False
            assert resp_reset["data"]["adc"]["coolant_adc"] == DEFAULT_COOLANT_ADC
            assert resp_reset["data"]["adc"]["oil_pressure_adc"] == DEFAULT_OIL_PRESSURE_ADC
            assert resp_reset["data"]["adc"]["brake_pad_adc"] == DEFAULT_BRAKE_PAD_ADC
