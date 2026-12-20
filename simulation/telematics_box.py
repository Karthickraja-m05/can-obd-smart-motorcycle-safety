"""
Stage 4 — Virtual ESP32 2 Telematics Box (CAN Receiver & Telemetry Aggregator).

Receives raw CAN frames exclusively through python-can VirtualBus on the
shared channel ("motorcycle_can_bus"), identifies 11-bit CAN IDs, validates
DLC and documented sensor ranges, rejects unknown or malformed frames,
maintains rolling history & reception logs, and detects stale data / CAN
communication failures after a configurable timeout (default 3.0 seconds).
"""

from __future__ import annotations

import struct
import threading
import time
from collections import deque
from datetime import datetime, timezone
from typing import Any, Callable, Deque, Dict, List, Optional

import can

from simulation.can_obd import (
    CUSTOM_SIGNAL_SPECS,
    DEFAULT_CAN_CHANNEL,
    OBD_REQUEST_ID,
    OBD_RESPONSE_ID,
    format_hex_payload,
)


SENSOR_RANGES: Dict[int, Dict[str, Any]] = {
    0x101: {"min": 60.0, "max": 130.0},
    0x102: {"min": 0.0, "max": 5.0},
    0x103: {"min": 0.0, "max": 100.0},
    0x104: {"min": 0.0, "max": 160.0},
    0x105: {"min": 0.0, "max": 12000.0},
    0x106: {"min": 9.0, "max": 15.0},
}


class VirtualTelematicsBox:
    """Represents ESP32 2, the onboard CAN-OBD Telematics Box receiver."""

    device_id: str = "ESP32-2"

    def __init__(
        self,
        channel: str = DEFAULT_CAN_CHANNEL,
        stale_timeout_sec: float = 3.0,
        max_history: int = 60,
        max_log: int = 150,
        time_fn: Callable[[], float] = time.monotonic,
    ) -> None:
        self.channel = channel
        self.stale_timeout_sec = max(0.1, float(stale_timeout_sec))
        self._time_fn = time_fn
        self._lock = threading.Lock()
        self._bus_rx: Optional[can.BusABC] = None

        self.connected: bool = False
        self.frames_received: int = 0
        self.valid_frames: int = 0
        self.rejected_frames: int = 0
        self.last_received_at: Optional[str] = None
        self._last_valid_rx_mono: Optional[float] = None
        self._connected_at_mono: Optional[float] = None
        self.last_error: Optional[str] = None

        self._latest_readings: Dict[str, Dict[str, Any]] = {}
        self._last_rx_mono_by_key: Dict[str, float] = {}
        self._history_buffer: Deque[Dict[str, Any]] = deque(maxlen=max_history)
        self._reception_log: Deque[Dict[str, Any]] = deque(maxlen=max_log)

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def connect(self) -> Dict[str, Any]:
        """Open VirtualBus RX node on the shared virtual CAN channel."""
        with self._lock:
            if not self.connected:
                self._bus_rx = can.interface.Bus(channel=self.channel, interface="virtual")
                self.connected = True
                self._connected_at_mono = self._time_fn()
                self.last_error = None
            return self._build_state_unlocked()

    def disconnect(self) -> Dict[str, Any]:
        """Close VirtualBus RX node."""
        with self._lock:
            if self._bus_rx is not None:
                self._bus_rx.shutdown()
                self._bus_rx = None
            self.connected = False
            return self._build_state_unlocked()

    def set_stale_timeout(self, timeout_sec: float) -> Dict[str, Any]:
        """Configure the missing/stale data detection timeout in seconds."""
        with self._lock:
            self.stale_timeout_sec = max(0.5, min(60.0, float(timeout_sec)))
            return self._build_state_unlocked()

    def clear_buffers(self) -> Dict[str, Any]:
        """Clear rolling history and reception log buffers."""
        with self._lock:
            self._history_buffer.clear()
            self._reception_log.clear()
            return self._build_state_unlocked()

    def _record_rejected(self, msg: can.Message, reason: str, ts: str) -> None:
        self.rejected_frames += 1
        can_id_str = f"0x{msg.arbitration_id:03X}"
        self._reception_log.append(
            {
                "id": f"rx-{self.frames_received}-{can_id_str}",
                "timestamp": ts,
                "can_id": can_id_str,
                "parameter": CUSTOM_SIGNAL_SPECS.get(msg.arbitration_id, {}).get("parameter", "Unknown / Invalid"),
                "dlc": int(msg.dlc),
                "payload_hex": format_hex_payload(msg.data),
                "status": "REJECTED",
                "detail": reason,
            }
        )

    def _process_single_frame(self, msg: can.Message, ts: str, now_mono: float) -> bool:
        """
        Validate and decode a single CAN frame received from VirtualBus.
        Returns True if the frame was accepted as a valid telemetry reading.
        """
        # Ignore educational OBD-II tester traffic so it does not pollute telemetry rejections
        if not msg.is_extended_id and msg.arbitration_id in (OBD_REQUEST_ID, OBD_RESPONSE_ID):
            return False

        self.frames_received += 1

        if msg.is_extended_id:
            self._record_rejected(msg, "Extended 29-bit CAN ID not supported (expected 11-bit)", ts)
            return False

        can_id = msg.arbitration_id
        if can_id not in CUSTOM_SIGNAL_SPECS:
            self._record_rejected(msg, f"Unknown CAN ID 0x{can_id:03X}", ts)
            return False

        if msg.dlc != 2 or len(msg.data) != 2:
            self._record_rejected(
                msg,
                f"Malformed payload length (expected DLC=2, got DLC={msg.dlc} / {len(msg.data)} bytes)",
                ts,
            )
            return False

        spec = CUSTOM_SIGNAL_SPECS[can_id]
        raw_u16 = struct.unpack(">H", bytes(msg.data))[0]
        value = raw_u16 if spec["scale"] == 1 else round(raw_u16 / float(spec["scale"]), spec["decimals"])

        bounds = SENSOR_RANGES[can_id]
        if value < bounds["min"] or value > bounds["max"]:
            self._record_rejected(
                msg,
                f"Out-of-range {spec['parameter']}: {value} {spec['unit']} (allowed {bounds['min']}–{bounds['max']})",
                ts,
            )
            return False

        self.valid_frames += 1
        self.last_received_at = ts
        self._last_valid_rx_mono = now_mono

        key = spec["key"]
        display = (
            f"{int(value)} {spec['unit']}"
            if spec["decimals"] == 0
            else f"{value:.{spec['decimals']}f} {spec['unit']}"
        )
        self._latest_readings[key] = {
            "key": key,
            "can_id": f"0x{can_id:03X}",
            "parameter": spec["parameter"],
            "value": value,
            "unit": spec["unit"],
            "display": display,
            "payload_hex": format_hex_payload(msg.data),
            "raw_uint16": raw_u16,
            "received_at": ts,
        }
        self._last_rx_mono_by_key[key] = now_mono

        self._reception_log.append(
            {
                "id": f"rx-{self.frames_received}-0x{can_id:03X}",
                "timestamp": ts,
                "can_id": f"0x{can_id:03X}",
                "parameter": spec["parameter"],
                "dlc": msg.dlc,
                "payload_hex": format_hex_payload(msg.data),
                "status": "VALID",
                "detail": display,
            }
        )
        return True

    def poll(self, bus_link_active: bool = True) -> Dict[str, Any]:
        """
        Drain all pending CAN frames from VirtualBus, decode & validate them,
        append to rolling history if new valid readings arrived, and evaluate
        link health / stale timeout.
        """
        with self._lock:
            now_mono = self._time_fn()
            ts = self._now_iso()
            any_valid = False

            if self.connected and self._bus_rx is not None:
                try:
                    while True:
                        msg = self._bus_rx.recv(timeout=0.0)
                        if msg is None:
                            break
                        if self._process_single_frame(msg, ts, now_mono):
                            any_valid = True
                    self.last_error = None
                except Exception as exc:
                    self.last_error = str(exc)

            if any_valid and self._latest_readings:
                self._history_buffer.append(
                    {
                        "timestamp": ts,
                        "time_label": datetime.now(timezone.utc).strftime("%H:%M:%S"),
                        "coolant_temp_c": self._latest_readings.get("coolant_temp_c", {}).get("value"),
                        "oil_pressure_bar": self._latest_readings.get("oil_pressure_bar", {}).get("value"),
                        "brake_pad_remaining_pct": self._latest_readings.get("brake_pad_remaining_pct", {}).get("value"),
                        "vehicle_speed_kmh": self._latest_readings.get("vehicle_speed_kmh", {}).get("value"),
                        "engine_rpm": self._latest_readings.get("engine_rpm", {}).get("value"),
                        "battery_voltage_v": self._latest_readings.get("battery_voltage_v", {}).get("value"),
                    }
                )

            return self._build_state_unlocked(now_mono=now_mono, bus_link_active=bus_link_active)

    def _build_state_unlocked(
        self,
        *,
        now_mono: Optional[float] = None,
        bus_link_active: bool = True,
    ) -> Dict[str, Any]:
        now = now_mono if now_mono is not None else self._time_fn()

        age_sec: Optional[float] = None
        if self._last_valid_rx_mono is not None:
            age_sec = round(max(0.0, now - self._last_valid_rx_mono), 2)

        wait_since_connect = (
            max(0.0, now - self._connected_at_mono) if self._connected_at_mono is not None else 0.0
        )
        stale_data = False
        if self.connected:
            if self._last_valid_rx_mono is not None:
                stale_data = (now - self._last_valid_rx_mono) > self.stale_timeout_sec
            elif wait_since_connect > self.stale_timeout_sec:
                stale_data = True

        can_comm_failure = (not self.connected) or (not bus_link_active) or (self.last_error is not None) or stale_data

        if not self.connected:
            conn_status = "DISCONNECTED"
        elif self.last_error is not None or not bus_link_active:
            conn_status = "COMM_FAILURE"
        elif stale_data:
            conn_status = "STALE_TIMEOUT"
        elif self.valid_frames > 0:
            conn_status = "ONLINE"
        else:
            conn_status = "LISTENING"

        readings_with_freshness: Dict[str, Any] = {}
        for key, item in self._latest_readings.items():
            key_age = round(max(0.0, now - self._last_rx_mono_by_key.get(key, now)), 2)
            readings_with_freshness[key] = {
                **item,
                "age_sec": key_age,
                "stale": key_age > self.stale_timeout_sec,
            }

        return {
            "device_id": self.device_id,
            "simulated": True,
            "source_exclusively_can": True,
            "stage": 4,
            "channel": self.channel,
            "connected": self.connected,
            "connection_status": conn_status,
            "stale_data": stale_data,
            "can_comm_failure": can_comm_failure,
            "stale_timeout_sec": self.stale_timeout_sec,
            "last_received_at": self.last_received_at,
            "last_received_age_sec": age_sec,
            "last_error": self.last_error,
            "counters": {
                "frames_received": self.frames_received,
                "valid_frames": self.valid_frames,
                "rejected_frames": self.rejected_frames,
            },
            "latest_readings": readings_with_freshness,
            "history_buffer": list(self._history_buffer),
            "reception_log": list(reversed(self._reception_log)),
        }

    def get_snapshot(self, bus_link_active: bool = True) -> Dict[str, Any]:
        with self._lock:
            return self._build_state_unlocked(bus_link_active=bus_link_active)
