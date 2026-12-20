"""Stage 4 verification tests for ESP32-2 Virtual Telematics Box end-to-end CAN pipeline, rejection, and timeout."""

from __future__ import annotations

import struct
import sys
from pathlib import Path

import can
from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.can_obd import VirtualCANNetwork
from simulation.esp32_ecu import VirtualMotorcycleECU
from simulation.telematics_box import VirtualTelematicsBox


def test_complete_end_to_end_pipeline_sensor_to_telematics() -> None:
    """
    Verify: Virtual sensor (ADC) -> ECU -> CAN encoder -> VirtualBus -> Telematics receiver -> Decoded reading.
    """
    channel = "test_stage4_e2e_channel"
    fake_now = [100.0]

    ecu = VirtualMotorcycleECU()
    ecu.start_engine()
    ecu.update_inputs(
        coolant_adc=2048,       # 95.01 °C
        oil_pressure_adc=3276,  # 4.00 bar
        brake_pad_adc=2048,     # 50.01 %
        vehicle_speed_kmh=84.5,
        engine_rpm=5100,
        battery_voltage_v=14.1,
    )

    tbox = VirtualTelematicsBox(channel=channel, stale_timeout_sec=3.0, time_fn=lambda: fake_now[0])
    can_net = VirtualCANNetwork(channel=channel)

    try:
        tbox.connect()
        can_net.connect()

        ecu_snap = ecu.tick()
        can_snap = can_net.transmit_ecu_cycle(ecu_snap)
        assert can_snap["counters"]["tx_frames"] == 6

        tbox_snap = tbox.poll(bus_link_active=can_snap["connected"])
        assert tbox_snap["source_exclusively_can"] is True
        assert tbox_snap["connection_status"] == "ONLINE"
        assert tbox_snap["stale_data"] is False
        assert tbox_snap["can_comm_failure"] is False
        assert tbox_snap["counters"]["frames_received"] == 6
        assert tbox_snap["counters"]["valid_frames"] == 6
        assert tbox_snap["counters"]["rejected_frames"] == 0
        assert len(tbox_snap["history_buffer"]) == 1

        readings = tbox_snap["latest_readings"]
        assert abs(readings["coolant_temp_c"]["value"] - ecu_snap["converted"]["coolant_temp_c"]) <= 0.02
        assert abs(readings["oil_pressure_bar"]["value"] - ecu_snap["converted"]["oil_pressure_bar"]) <= 0.02
        assert abs(readings["brake_pad_remaining_pct"]["value"] - ecu_snap["converted"]["brake_pad_remaining_pct"]) <= 0.02
        assert readings["vehicle_speed_kmh"]["value"] == 84.5
        assert readings["engine_rpm"]["value"] == 5100
        assert readings["battery_voltage_v"]["value"] == 14.1
    finally:
        can_net.disconnect()
        tbox.disconnect()


def test_reject_unknown_ids_malformed_dlc_and_out_of_range_frames() -> None:
    channel = "test_stage4_invalid_frames"
    fake_now = [200.0]

    tbox = VirtualTelematicsBox(channel=channel, stale_timeout_sec=3.0, time_fn=lambda: fake_now[0])
    injector = None
    try:
        tbox.connect()
        injector = can.interface.Bus(channel=channel, interface="virtual")

        # Send 1 valid coolant frame first (85.00 °C)
        injector.send(can.Message(arbitration_id=0x101, data=struct.pack(">H", 8500), is_extended_id=False))
        snap1 = tbox.poll(bus_link_active=True)
        assert snap1["counters"]["valid_frames"] == 1
        assert snap1["latest_readings"]["coolant_temp_c"]["value"] == 85.0

        # 1. Unknown CAN ID 0x299
        injector.send(can.Message(arbitration_id=0x299, data=[0x12, 0x34], is_extended_id=False))
        # 2. Malformed DLC (4 bytes instead of 2) on 0x101
        injector.send(can.Message(arbitration_id=0x101, data=[0x21, 0x34, 0x00, 0x00], is_extended_id=False))
        # 3. Out-of-range coolant temperature (150.00 °C > 130 °C)
        injector.send(can.Message(arbitration_id=0x101, data=struct.pack(">H", 15000), is_extended_id=False))
        # 4. Out-of-range oil pressure (8.50 bar > 5.0 bar)
        injector.send(can.Message(arbitration_id=0x102, data=struct.pack(">H", 850), is_extended_id=False))
        # 5. Out-of-range RPM (14500 > 12000)
        injector.send(can.Message(arbitration_id=0x105, data=struct.pack(">H", 14500), is_extended_id=False))
        # 6. Extended 29-bit CAN ID
        injector.send(can.Message(arbitration_id=0x101, data=struct.pack(">H", 8500), is_extended_id=True))

        snap2 = tbox.poll(bus_link_active=True)
        assert snap2["counters"]["frames_received"] == 7
        assert snap2["counters"]["valid_frames"] == 1
        assert snap2["counters"]["rejected_frames"] == 6
        # Ensure invalid 0x101 frames did NOT overwrite valid 85.0 °C reading
        assert snap2["latest_readings"]["coolant_temp_c"]["value"] == 85.0
        assert snap2["reception_log"][0]["status"] == "REJECTED"
    finally:
        if injector is not None:
            injector.shutdown()
        tbox.disconnect()


def test_stale_timeout_and_interrupted_can_communication() -> None:
    channel = "test_stage4_timeout"
    fake_now = [1000.0]

    ecu = VirtualMotorcycleECU()
    tbox = VirtualTelematicsBox(channel=channel, stale_timeout_sec=3.0, time_fn=lambda: fake_now[0])
    can_net = VirtualCANNetwork(channel=channel)

    try:
        tbox.connect()
        can_net.connect()

        # Default timeout must be 3.0s
        assert tbox.stale_timeout_sec == 3.0

        # Receive 1 valid cycle at t=1000.0
        can_net.transmit_ecu_cycle(ecu.tick())
        s1 = tbox.poll(bus_link_active=True)
        assert s1["connection_status"] == "ONLINE"
        assert s1["stale_data"] is False
        assert s1["can_comm_failure"] is False

        # Advance 2.5s (still within 3.0s timeout)
        fake_now[0] = 1002.5
        s2 = tbox.poll(bus_link_active=True)
        assert s2["connection_status"] == "ONLINE"
        assert s2["stale_data"] is False

        # Advance past 3.0s timeout without new frames -> STALE_TIMEOUT & COMM FAILURE
        fake_now[0] = 1003.5
        s3 = tbox.poll(bus_link_active=True)
        assert s3["stale_data"] is True
        assert s3["can_comm_failure"] is True
        assert s3["connection_status"] == "STALE_TIMEOUT"
        assert s3["latest_readings"]["coolant_temp_c"]["stale"] is True

        # Recovery when valid frames resume
        can_net.transmit_ecu_cycle(ecu.tick())
        s4 = tbox.poll(bus_link_active=True)
        assert s4["stale_data"] is False
        assert s4["can_comm_failure"] is False
        assert s4["connection_status"] == "ONLINE"

        # Interrupted CAN bus link -> COMM_FAILURE
        can_net.disconnect()
        s5 = tbox.poll(bus_link_active=False)
        assert s5["can_comm_failure"] is True
        assert s5["connection_status"] == "COMM_FAILURE"
    finally:
        can_net.disconnect()
        tbox.disconnect()


def test_stage4_api_and_websocket_integration() -> None:
    with TestClient(app) as client:
        state_resp = client.get("/api/telematics/state")
        assert state_resp.status_code == 200
        assert state_resp.json()["device_id"] == "ESP32-2"

        with client.websocket_connect("/ws/telemetry") as ws:
            seen = set()
            for _ in range(4):
                msg = ws.receive_json()
                seen.add(msg["type"])
            assert {"stage1_heartbeat", "ecu_telemetry", "can_telemetry", "telematics_telemetry"} <= seen

            # Change timeout via WebSocket
            ws.send_json({"type": "telematics_control", "action": "set_timeout", "timeout_sec": 5.0})
            tbox_msg = ws.receive_json()
            while tbox_msg.get("type") != "telematics_telemetry" or tbox_msg["data"]["stale_timeout_sec"] != 5.0:
                tbox_msg = ws.receive_json()
            assert tbox_msg["data"]["stale_timeout_sec"] == 5.0

            # Restore default 3.0s timeout
            ws.send_json({"type": "telematics_control", "action": "set_timeout", "timeout_sec": 3.0})
            tbox_reset = ws.receive_json()
            while tbox_reset.get("type") != "telematics_telemetry" or tbox_reset["data"]["stale_timeout_sec"] != 3.0:
                tbox_reset = ws.receive_json()
            assert tbox_reset["data"]["stale_timeout_sec"] == 3.0
