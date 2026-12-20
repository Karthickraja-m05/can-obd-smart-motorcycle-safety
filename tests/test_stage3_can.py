"""Stage 3 verification tests for Virtual CAN Bus encoding, VirtualBus TX/RX, and educational OBD-II Mode 01."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.can_obd import (
    VirtualCANNetwork,
    decode_custom_payload,
    encode_custom_value,
    encode_ecu_snapshot_frames,
)
from simulation.esp32_ecu import VirtualMotorcycleECU


def test_custom_big_endian_u16_encoding_and_decoding() -> None:
    # 2-byte big-endian fixed-point x100 for temp, oil, brake, speed, voltage; integer for RPM
    p_temp = encode_custom_value(0x101, 85.25)
    assert len(p_temp) == 2
    assert struct.unpack(">H", p_temp)[0] == 8525
    assert decode_custom_payload(0x101, p_temp)["value"] == 85.25

    p_oil = encode_custom_value(0x102, 3.45)
    assert len(p_oil) == 2
    assert struct.unpack(">H", p_oil)[0] == 345
    assert decode_custom_payload(0x102, p_oil)["value"] == 3.45

    p_brake = encode_custom_value(0x103, 79.5)
    assert len(p_brake) == 2
    assert struct.unpack(">H", p_brake)[0] == 7950
    assert decode_custom_payload(0x103, p_brake)["value"] == 79.5

    p_speed = encode_custom_value(0x104, 112.4)
    assert len(p_speed) == 2
    assert struct.unpack(">H", p_speed)[0] == 11240
    assert decode_custom_payload(0x104, p_speed)["value"] == 112.4

    p_rpm = encode_custom_value(0x105, 6500)
    assert len(p_rpm) == 2
    assert struct.unpack(">H", p_rpm)[0] == 6500
    assert decode_custom_payload(0x105, p_rpm)["value"] == 6500

    p_volt = encode_custom_value(0x106, 13.85)
    assert len(p_volt) == 2
    assert struct.unpack(">H", p_volt)[0] == 1385
    assert decode_custom_payload(0x106, p_volt)["value"] == 13.85


def test_virtual_can_network_tx_rx_and_obd_demo() -> None:
    ecu = VirtualMotorcycleECU()
    ecu.start_engine()
    ecu.update_inputs(coolant_adc=2048, vehicle_speed_kmh=64.0, engine_rpm=4500)
    snapshot = ecu.tick()

    frames = encode_ecu_snapshot_frames(snapshot)
    assert [f.arbitration_id for f in frames] == [0x101, 0x102, 0x103, 0x104, 0x105, 0x106]
    assert all(f.dlc == 2 and not f.is_extended_id for f in frames)

    net = VirtualCANNetwork(channel="test_stage3_virtual_bus")
    try:
        state = net.connect()
        assert state["connected"] is True

        tx_state = net.transmit_ecu_cycle(snapshot)
        assert tx_state["counters"]["tx_frames"] == 6
        assert tx_state["counters"]["rx_frames"] == 6
        assert tx_state["counters"]["custom_frames"] == 6
        assert tx_state["counters"]["errors"] == 0
        assert tx_state["latest_custom_decoded"]["0x104"]["value"] == 64.0
        assert tx_state["latest_custom_decoded"]["0x105"]["value"] == 4500

        # Educational OBD-II Mode 01 requests (0x05, 0x0C, 0x0D)
        res_temp = net.send_obd_diagnostic_request(0x05, snapshot)
        assert res_temp["exchange"]["request_id"] == "0x7DF"
        assert res_temp["exchange"]["response_id"] == "0x7E8"
        assert "°C" in res_temp["exchange"]["decoded_value"]

        res_rpm = net.send_obd_diagnostic_request(0x0C, snapshot)
        assert "4500 RPM" in res_rpm["exchange"]["decoded_value"]

        res_speed = net.send_obd_diagnostic_request(0x0D, snapshot)
        assert "64 km/h" in res_speed["exchange"]["decoded_value"]
        assert res_speed["can_state"]["counters"]["obd_frames"] == 6

        # Pause, clear, disconnect
        paused = net.set_paused(True)
        assert paused["paused"] is True
        net.transmit_ecu_cycle(snapshot)
        assert net.get_snapshot()["counters"]["custom_frames"] == 6  # unchanged while paused

        cleared = net.clear_log()
        assert len(cleared["frames"]) == 0
    finally:
        net.disconnect()


def test_stage3_api_and_websocket_integration() -> None:
    with TestClient(app) as client:
        client.post("/api/ecu/command", json={"command": "reset"})
        client.post("/api/ecu/command", json={"command": "start"})
        client.post("/api/ecu/inputs", json={"vehicle_speed_kmh": 55.0, "engine_rpm": 3800})

        with client.websocket_connect("/ws/telemetry") as ws:
            # Consume initial stage1_heartbeat, ecu_telemetry, can_telemetry
            seen_types = set()
            for _ in range(3):
                msg = ws.receive_json()
                seen_types.add(msg["type"])
            assert {"stage1_heartbeat", "ecu_telemetry", "can_telemetry"} <= seen_types

            # Trigger educational OBD-II PID 0x0C over WebSocket
            ws.send_json({"type": "can_obd_request", "pid": 12})
            can_msg = ws.receive_json()
            while can_msg.get("type") != "can_telemetry" or not can_msg["data"].get("last_obd_exchange"):
                can_msg = ws.receive_json()
            assert can_msg["data"]["last_obd_exchange"]["pid_hex"] == "0x0C"
            assert "3800 RPM" in can_msg["data"]["last_obd_exchange"]["decoded_value"]

            # Pause & Clear via WebSocket
            ws.send_json({"type": "can_control", "action": "pause"})
            paused_msg = ws.receive_json()
            while paused_msg.get("type") != "can_telemetry" or paused_msg["data"]["paused"] is not True:
                paused_msg = ws.receive_json()
            assert paused_msg["data"]["paused"] is True

            ws.send_json({"type": "can_control", "action": "resume"})
            resumed_msg = ws.receive_json()
            while resumed_msg.get("type") != "can_telemetry" or resumed_msg["data"]["paused"] is not False:
                resumed_msg = ws.receive_json()
            assert resumed_msg["data"]["paused"] is False
