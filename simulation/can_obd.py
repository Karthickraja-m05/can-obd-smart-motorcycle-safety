"""
Stage 3 — Virtual CAN Bus and Educational OBD-II Communication Module.

Uses python-can VirtualBus so the transmitting Motorcycle ECU node and
receiving CAN Monitor / OBD-II Tester node share the same in-process
virtual channel ("motorcycle_can_bus").

Scope disclaimer:
- Uses custom 11-bit demonstration CAN IDs (0x101–0x106) with big-endian
  unsigned 16-bit fixed-point payloads (DLC=2).
- Provides a separate educational SAE J1979 / ISO 15765-4 Mode 01 OBD-II
  request-response demonstration (0x7DF -> 0x7E8) for PIDs 0x05, 0x0C, 0x0D.
- Does NOT claim universal motorcycle OBD compatibility or simulate electrical
  CAN bus signaling.
"""

from __future__ import annotations

import struct
import threading
from collections import deque
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional

import can


DEFAULT_CAN_CHANNEL = "motorcycle_can_bus"

OBD_REQUEST_ID = 0x7DF
OBD_RESPONSE_ID = 0x7E8

CUSTOM_SIGNAL_SPECS: Dict[int, Dict[str, Any]] = {
    0x101: {
        "key": "coolant_temp_c",
        "section": "converted",
        "parameter": "Coolant Temperature",
        "unit": "°C",
        "scale": 100,
        "decimals": 2,
    },
    0x102: {
        "key": "oil_pressure_bar",
        "section": "converted",
        "parameter": "Engine Oil Pressure",
        "unit": "bar",
        "scale": 100,
        "decimals": 2,
    },
    0x103: {
        "key": "brake_pad_remaining_pct",
        "section": "converted",
        "parameter": "Brake Pad Remaining",
        "unit": "%",
        "scale": 100,
        "decimals": 2,
    },
    0x104: {
        "key": "vehicle_speed_kmh",
        "section": "secondary",
        "parameter": "Vehicle Speed",
        "unit": "km/h",
        "scale": 100,
        "decimals": 2,
    },
    0x105: {
        "key": "engine_rpm",
        "section": "secondary",
        "parameter": "Engine RPM",
        "unit": "RPM",
        "scale": 1,
        "decimals": 0,
    },
    0x106: {
        "key": "battery_voltage_v",
        "section": "secondary",
        "parameter": "Battery Voltage",
        "unit": "V",
        "scale": 100,
        "decimals": 2,
    },
}

OBD_PID_SPECS: Dict[int, Dict[str, str]] = {
    0x05: {
        "pid_hex": "0x05",
        "parameter": "Coolant Temperature (Mode 01 PID 0x05)",
        "unit": "°C",
        "formula": "A - 40",
    },
    0x0C: {
        "pid_hex": "0x0C",
        "parameter": "Engine RPM (Mode 01 PID 0x0C)",
        "unit": "RPM",
        "formula": "((A × 256) + B) / 4",
    },
    0x0D: {
        "pid_hex": "0x0D",
        "parameter": "Vehicle Speed (Mode 01 PID 0x0D)",
        "unit": "km/h",
        "formula": "A",
    },
}


def format_hex_payload(data: bytes | bytearray | List[int]) -> str:
    return " ".join(f"{b:02X}" for b in data)


def encode_custom_value(can_id: int, physical_value: float) -> bytes:
    """Encode a parameter using unsigned 16-bit big-endian fixed-point format (DLC=2)."""
    if can_id not in CUSTOM_SIGNAL_SPECS:
        raise ValueError(f"Unsupported custom demonstration CAN ID: 0x{can_id:03X}")
    spec = CUSTOM_SIGNAL_SPECS[can_id]
    scaled = int(round(float(physical_value) * spec["scale"]))
    clamped = max(0, min(65535, scaled))
    return struct.pack(">H", clamped)


def decode_custom_payload(can_id: int, data: bytes | bytearray) -> Dict[str, Any]:
    """Decode a 2-byte big-endian unsigned 16-bit custom demonstration payload."""
    if can_id not in CUSTOM_SIGNAL_SPECS:
        raise ValueError(f"Unsupported custom demonstration CAN ID: 0x{can_id:03X}")
    if len(data) != 2:
        raise ValueError(f"Expected 2-byte payload for 0x{can_id:03X}, got {len(data)} bytes")

    spec = CUSTOM_SIGNAL_SPECS[can_id]
    raw_u16 = struct.unpack(">H", bytes(data))[0]
    value = raw_u16 if spec["scale"] == 1 else round(raw_u16 / float(spec["scale"]), spec["decimals"])
    display = (
        f"{int(value)} {spec['unit']}"
        if spec["decimals"] == 0
        else f"{value:.{spec['decimals']}f} {spec['unit']}"
    )
    return {
        "can_id": can_id,
        "can_id_hex": f"0x{can_id:03X}",
        "parameter": spec["parameter"],
        "key": spec["key"],
        "raw_uint16": raw_u16,
        "value": value,
        "unit": spec["unit"],
        "display": display,
    }


def encode_ecu_snapshot_frames(ecu_snapshot: Dict[str, Any]) -> List[can.Message]:
    """Encode all 6 virtual motorcycle ECU parameters into 11-bit CAN frames."""
    frames: List[can.Message] = []
    for can_id, spec in CUSTOM_SIGNAL_SPECS.items():
        val = ecu_snapshot[spec["section"]][spec["key"]]
        payload = encode_custom_value(can_id, val)
        frames.append(
            can.Message(
                arbitration_id=can_id,
                data=payload,
                is_extended_id=False,
            )
        )
    return frames


def build_obd_request_frame(pid: int) -> can.Message:
    """Build an educational SAE J1979 Mode 01 request frame on functional ID 0x7DF."""
    if pid not in OBD_PID_SPECS:
        raise ValueError(f"Unsupported educational OBD-II PID: 0x{pid:02X}")
    return can.Message(
        arbitration_id=OBD_REQUEST_ID,
        data=[0x02, 0x01, pid, 0x00, 0x00, 0x00, 0x00, 0x00],
        is_extended_id=False,
    )


def build_obd_response_frame(pid: int, ecu_snapshot: Dict[str, Any]) -> can.Message:
    """Build an educational SAE J1979 Mode 01 response frame on ECU ID 0x7E8."""
    if pid == 0x05:
        temp_c = float(ecu_snapshot["converted"]["coolant_temp_c"])
        byte_a = max(0, min(255, int(round(temp_c)) + 40))
        data = [0x03, 0x41, 0x05, byte_a, 0x00, 0x00, 0x00, 0x00]
    elif pid == 0x0C:
        rpm = float(ecu_snapshot["secondary"]["engine_rpm"])
        raw = max(0, min(65535, int(round(rpm * 4.0))))
        byte_a = (raw >> 8) & 0xFF
        byte_b = raw & 0xFF
        data = [0x04, 0x41, 0x0C, byte_a, byte_b, 0x00, 0x00, 0x00]
    elif pid == 0x0D:
        speed = float(ecu_snapshot["secondary"]["vehicle_speed_kmh"])
        byte_a = max(0, min(255, int(round(speed))))
        data = [0x03, 0x41, 0x0D, byte_a, 0x00, 0x00, 0x00, 0x00]
    else:
        raise ValueError(f"Unsupported educational OBD-II PID: 0x{pid:02X}")

    return can.Message(
        arbitration_id=OBD_RESPONSE_ID,
        data=data,
        is_extended_id=False,
    )


def decode_obd_frame(msg: can.Message) -> Dict[str, Any]:
    """Decode an educational OBD-II Mode 01 request (0x7DF) or response (0x7E8) frame."""
    data = list(msg.data)
    if msg.arbitration_id == OBD_REQUEST_ID and len(data) >= 3 and data[1] == 0x01:
        pid = data[2]
        spec = OBD_PID_SPECS.get(pid, {"parameter": f"OBD-II Mode 01 PID 0x{pid:02X}", "unit": ""})
        return {
            "category": "OBD_REQUEST",
            "pid": pid,
            "pid_hex": f"0x{pid:02X}",
            "parameter": f"OBD-II Req · {spec['parameter']}",
            "display": f"Mode 0x01 PID 0x{pid:02X} Poll",
            "value": None,
            "unit": spec["unit"],
        }

    if msg.arbitration_id == OBD_RESPONSE_ID and len(data) >= 4 and data[1] == 0x41:
        pid = data[2]
        if pid == 0x05:
            val = float(data[3] - 40)
            return {
                "category": "OBD_RESPONSE",
                "pid": pid,
                "pid_hex": "0x05",
                "parameter": OBD_PID_SPECS[0x05]["parameter"],
                "value": val,
                "unit": "°C",
                "display": f"{val:.0f} °C (OBD A-40)",
            }
        if pid == 0x0C and len(data) >= 5:
            val = round(((data[3] * 256) + data[4]) / 4.0, 2)
            return {
                "category": "OBD_RESPONSE",
                "pid": pid,
                "pid_hex": "0x0C",
                "parameter": OBD_PID_SPECS[0x0C]["parameter"],
                "value": val,
                "unit": "RPM",
                "display": f"{val:.0f} RPM (OBD (256A+B)/4)",
            }
        if pid == 0x0D:
            val = float(data[3])
            return {
                "category": "OBD_RESPONSE",
                "pid": pid,
                "pid_hex": "0x0D",
                "parameter": OBD_PID_SPECS[0x0D]["parameter"],
                "value": val,
                "unit": "km/h",
                "display": f"{val:.0f} km/h (OBD A)",
            }

    return {
        "category": "OBD_OTHER",
        "pid": None,
        "pid_hex": "--",
        "parameter": "OBD-II Frame",
        "value": None,
        "unit": "",
        "display": "Unparsed OBD-II payload",
    }


class VirtualCANNetwork:
    """
    In-process software CAN network linking the ECU TX/Responder node and
    Monitor/Diagnostic RX node over python-can VirtualBus.
    """

    def __init__(self, channel: str = DEFAULT_CAN_CHANNEL, max_log_entries: int = 180) -> None:
        self.channel = channel
        self._lock = threading.Lock()
        self._bus_ecu: Optional[can.BusABC] = None
        self._bus_monitor: Optional[can.BusABC] = None

        self.connected: bool = False
        self.paused: bool = False
        self.tx_count: int = 0
        self.rx_count: int = 0
        self.custom_frame_count: int = 0
        self.obd_frame_count: int = 0
        self.error_count: int = 0
        self.last_transmission_at: Optional[str] = None
        self.last_error: Optional[str] = None

        self._frame_log: Deque[Dict[str, Any]] = deque(maxlen=max_log_entries)
        self._latest_custom_decoded: Dict[str, Dict[str, Any]] = {}
        self._last_obd_exchange: Optional[Dict[str, Any]] = None

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def connect(self) -> Dict[str, Any]:
        """Connect both ECU and Monitor VirtualBus endpoints on the same channel."""
        with self._lock:
            if not self.connected:
                self._bus_ecu = can.interface.Bus(channel=self.channel, interface="virtual")
                self._bus_monitor = can.interface.Bus(channel=self.channel, interface="virtual")
                self.connected = True
                self.last_error = None
            return self._build_state_unlocked()

    def disconnect(self) -> Dict[str, Any]:
        """Shut down VirtualBus endpoints cleanly."""
        with self._lock:
            if self._bus_monitor is not None:
                self._bus_monitor.shutdown()
                self._bus_monitor = None
            if self._bus_ecu is not None:
                self._bus_ecu.shutdown()
                self._bus_ecu = None
            self.connected = False
            return self._build_state_unlocked()

    def set_paused(self, paused: bool) -> Dict[str, Any]:
        with self._lock:
            self.paused = bool(paused)
            return self._build_state_unlocked()

    def clear_log(self) -> Dict[str, Any]:
        with self._lock:
            self._frame_log.clear()
            return self._build_state_unlocked()

    def _drain_bus(self, bus: can.BusABC) -> None:
        while bus.recv(timeout=0.0) is not None:
            pass

    def transmit_ecu_cycle(self, ecu_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """Encode and transmit all 6 custom ECU frames (0x101–0x106) over VirtualBus."""
        with self._lock:
            if not self.connected or self._bus_ecu is None or self._bus_monitor is None:
                return self._build_state_unlocked()
            if self.paused:
                return self._build_state_unlocked()

            self._drain_bus(self._bus_monitor)
            frames = encode_ecu_snapshot_frames(ecu_snapshot)
            cycle_ts = self._now_iso()

            for tx_msg in frames:
                spec = CUSTOM_SIGNAL_SPECS[tx_msg.arbitration_id]
                try:
                    self._bus_ecu.send(tx_msg)
                    self.tx_count += 1
                    rx_msg = self._bus_monitor.recv(timeout=0.2)

                    if rx_msg is not None and rx_msg.arbitration_id == tx_msg.arbitration_id:
                        self.rx_count += 1
                        self.custom_frame_count += 1
                        decoded = decode_custom_payload(rx_msg.arbitration_id, bytes(rx_msg.data))
                        self._latest_custom_decoded[decoded["can_id_hex"]] = decoded
                        self._frame_log.append(
                            {
                                "id": f"{self.tx_count}-{decoded['can_id_hex']}",
                                "timestamp": cycle_ts,
                                "can_id": decoded["can_id_hex"],
                                "frame_kind": "CUSTOM_SIM",
                                "parameter": decoded["parameter"],
                                "dlc": rx_msg.dlc,
                                "payload_hex": format_hex_payload(rx_msg.data),
                                "decoded_value": decoded["display"],
                                "status": "RX_VERIFIED",
                            }
                        )
                    else:
                        self.error_count += 1
                        self._frame_log.append(
                            {
                                "id": f"{self.tx_count}-0x{tx_msg.arbitration_id:03X}",
                                "timestamp": cycle_ts,
                                "can_id": f"0x{tx_msg.arbitration_id:03X}",
                                "frame_kind": "CUSTOM_SIM",
                                "parameter": spec["parameter"],
                                "dlc": tx_msg.dlc,
                                "payload_hex": format_hex_payload(tx_msg.data),
                                "decoded_value": "--",
                                "status": "RX_TIMEOUT",
                            }
                        )
                except Exception as exc:
                    self.error_count += 1
                    self.last_error = str(exc)

            self.last_transmission_at = cycle_ts
            return self._build_state_unlocked()

    def send_obd_diagnostic_request(self, pid: int, ecu_snapshot: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute an educational Mode 01 OBD-II request-response cycle (0x7DF -> 0x7E8)
        across the same python-can VirtualBus channel.
        """
        if pid not in OBD_PID_SPECS:
            raise ValueError(f"Unsupported educational OBD-II PID: 0x{pid:02X}")

        with self._lock:
            if not self.connected or self._bus_ecu is None or self._bus_monitor is None:
                raise RuntimeError("Virtual CAN bus is disconnected. Connect VirtualBus before sending OBD-II requests.")

            self._drain_bus(self._bus_ecu)
            self._drain_bus(self._bus_monitor)

            ts = self._now_iso()
            req_msg = build_obd_request_frame(pid)
            self._bus_monitor.send(req_msg)
            self.tx_count += 1

            ecu_rx = self._bus_ecu.recv(timeout=0.3)
            if ecu_rx is None or ecu_rx.arbitration_id != OBD_REQUEST_ID:
                self.error_count += 1
                raise RuntimeError("ECU VirtualBus node did not receive OBD-II 0x7DF request.")

            self.rx_count += 1
            self.obd_frame_count += 1
            req_decoded = decode_obd_frame(ecu_rx)
            req_entry = {
                "id": f"{self.tx_count}-0x7DF",
                "timestamp": ts,
                "can_id": "0x7DF",
                "frame_kind": "STANDARD_OBD_II",
                "parameter": req_decoded["parameter"],
                "dlc": ecu_rx.dlc,
                "payload_hex": format_hex_payload(ecu_rx.data),
                "decoded_value": req_decoded["display"],
                "status": "OBD_REQ_TX_RX",
            }
            self._frame_log.append(req_entry)

            resp_msg = build_obd_response_frame(pid, ecu_snapshot)
            self._bus_ecu.send(resp_msg)
            self.tx_count += 1

            tester_rx = self._bus_monitor.recv(timeout=0.3)
            if tester_rx is None or tester_rx.arbitration_id != OBD_RESPONSE_ID:
                self.error_count += 1
                raise RuntimeError("Diagnostic Monitor node did not receive OBD-II 0x7E8 response.")

            self.rx_count += 1
            self.obd_frame_count += 1
            resp_decoded = decode_obd_frame(tester_rx)
            resp_ts = self._now_iso()
            resp_entry = {
                "id": f"{self.tx_count}-0x7E8",
                "timestamp": resp_ts,
                "can_id": "0x7E8",
                "frame_kind": "STANDARD_OBD_II",
                "parameter": resp_decoded["parameter"],
                "dlc": tester_rx.dlc,
                "payload_hex": format_hex_payload(tester_rx.data),
                "decoded_value": resp_decoded["display"],
                "status": "OBD_RESP_VERIFIED",
            }
            self._frame_log.append(resp_entry)

            self._last_obd_exchange = {
                "timestamp": resp_ts,
                "pid_hex": f"0x{pid:02X}",
                "parameter": OBD_PID_SPECS[pid]["parameter"],
                "formula": OBD_PID_SPECS[pid]["formula"],
                "request_id": "0x7DF",
                "request_hex": format_hex_payload(req_msg.data),
                "response_id": "0x7E8",
                "response_hex": format_hex_payload(tester_rx.data),
                "decoded_value": resp_decoded["display"],
            }
            self.last_transmission_at = resp_ts
            return {
                "exchange": self._last_obd_exchange,
                "can_state": self._build_state_unlocked(),
            }

    def _build_state_unlocked(self) -> Dict[str, Any]:
        return {
            "simulated": True,
            "stage": 3,
            "interface": "virtual",
            "channel": self.channel,
            "python_can_version": getattr(can, "__version__", "unknown"),
            "connected": self.connected,
            "paused": self.paused,
            "counters": {
                "tx_frames": self.tx_count,
                "rx_frames": self.rx_count,
                "custom_frames": self.custom_frame_count,
                "obd_frames": self.obd_frame_count,
                "errors": self.error_count,
            },
            "last_transmission_at": self.last_transmission_at,
            "last_error": self.last_error,
            "latest_custom_decoded": self._latest_custom_decoded,
            "last_obd_exchange": self._last_obd_exchange,
            "frames": list(reversed(self._frame_log)),
            "disclaimer": (
                "Software-emulated VirtualBus only. Custom IDs (0x101–0x106) and educational "
                "Mode 01 OBD-II demos (0x7DF/0x7E8) do not claim universal motorcycle OBD "
                "compatibility or electrical CAN bus simulation."
            ),
        }

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return self._build_state_unlocked()
