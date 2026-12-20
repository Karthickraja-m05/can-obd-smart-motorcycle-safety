"""Stage 7 verification tests for Virtual Hardware OLED, LEDs, Buzzer, and Reference Firmware."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.virtual_hardware import VirtualHardwareEmulator


def test_virtual_hardware_oled_leds_and_buzzer_outputs() -> None:
    emu = VirtualHardwareEmulator()
    tbox_normal = {
        "latest_readings": {
            "coolant_temp_c": {"value": 85.0, "stale": False},
            "oil_pressure_bar": {"value": 3.0, "stale": False},
            "brake_pad_remaining_pct": {"value": 80.0, "stale": False},
            "vehicle_speed_kmh": {"value": 52.0, "stale": False},
            "engine_rpm": {"value": 3400, "stale": False},
            "battery_voltage_v": {"value": 13.8, "stale": False},
        }
    }

    # Normal -> Green LED ON, Yellow/Red OFF, Buzzer OFF, OLED shows decoded readings
    out_norm = emu.compute_outputs(
        telematics_snapshot=tbox_normal,
        fault_snapshot={"overall_status": "NORMAL", "active_alerts": []},
        predictive_snapshot={"early_warnings": []},
        can_snapshot={"connected": True, "paused": False, "counters": {"tx_frames": 12}},
    )
    assert out_norm["leds"]["green"]["on"] is True
    assert out_norm["leds"]["yellow"]["on"] is False
    assert out_norm["leds"]["red"]["on"] is False
    assert out_norm["buzzer"]["active"] is False
    assert out_norm["can_bus_active"] is True
    assert any("85.0C" in line for line in out_norm["oled"]["lines"])
    assert any("52km/h" in line for line in out_norm["oled"]["lines"])

    # Warning -> Yellow LED ON, Red OFF, Buzzer OFF
    out_warn = emu.compute_outputs(
        telematics_snapshot=tbox_normal,
        fault_snapshot={
            "overall_status": "WARNING",
            "active_alerts": [{"severity": "WARNING", "parameter": "Coolant Temperature", "value": "104.0 °C"}],
        },
    )
    assert out_warn["leds"]["green"]["on"] is False
    assert out_warn["leds"]["yellow"]["on"] is True
    assert out_warn["leds"]["red"]["on"] is False
    assert out_warn["buzzer"]["active"] is False

    # Critical -> Red LED ON, Buzzer ACTIVE
    out_crit = emu.compute_outputs(
        telematics_snapshot=tbox_normal,
        fault_snapshot={
            "overall_status": "CRITICAL",
            "active_alerts": [{"severity": "CRITICAL", "parameter": "Coolant Temperature", "value": "116.0 °C"}],
        },
    )
    assert out_crit["leds"]["red"]["on"] is True
    assert out_crit["buzzer"]["active"] is True
    assert out_crit["buzzer"]["mode"] == "CRITICAL_PULSE"
    assert out_crit["buzzer"]["frequency_hz"] == 2400

    # Data Unavailable -> Yellow LED ON, Green/Red OFF, OLED displays NO DATA / UNAVAILABLE
    out_unavail = emu.compute_outputs(
        telematics_snapshot={"latest_readings": {}},
        fault_snapshot={"overall_status": "DATA UNAVAILABLE", "active_alerts": []},
    )
    assert out_unavail["leds"]["green"]["on"] is False
    assert out_unavail["leds"]["yellow"]["on"] is True
    assert out_unavail["oled"]["data_valid"] is False


def test_reference_firmware_files_and_hardware_endpoint() -> None:
    ecu_ino = PROJECT_ROOT / "firmware_references" / "esp32_1_ecu_tx" / "esp32_1_ecu_tx.ino"
    tbox_ino = PROJECT_ROOT / "firmware_references" / "esp32_2_telematics_rx" / "esp32_2_telematics_rx.ino"
    assert ecu_ino.exists() and "0x101" in ecu_ino.read_text(encoding="utf-8")
    assert tbox_ino.exists() and "Adafruit_SSD1306" in tbox_ino.read_text(encoding="utf-8")

    with TestClient(app) as client:
        resp = client.get("/api/hardware/state")
        assert resp.status_code == 200
        data = resp.json()
        assert data["oled"]["sda_gpio"] == 21
        assert data["oled"]["scl_gpio"] == 22
        assert data["leds"]["green"]["gpio"] == 25
        assert data["leds"]["yellow"]["gpio"] == 26
        assert data["leds"]["red"]["gpio"] == 27
        assert data["buzzer"]["gpio"] == 33

        with client.websocket_connect("/ws/telemetry") as ws:
            seen = {ws.receive_json()["type"] for _ in range(7)}
            assert "hardware_telemetry" in seen
