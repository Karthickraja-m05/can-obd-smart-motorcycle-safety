"""
ESP32 1 — Virtual Motorcycle ECU & Sensor Simulation Module (Stage 2).

Simulates 12-bit ESP32 ADC channels (0-4095) for primary motorcycle sensors,
secondary vehicle parameters, engine state transitions, ECU health status,
and a live timestamped serial monitor stream.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional


ADC_MAX = 4095
DEFAULT_COOLANT_ADC = round(((85.0 - 60.0) / 70.0) * ADC_MAX)  # 1463 -> ~85.0 °C
DEFAULT_OIL_PRESSURE_ADC = round((3.0 / 5.0) * ADC_MAX)        # 2457 -> 3.00 bar
DEFAULT_BRAKE_PAD_ADC = round((80.0 / 100.0) * ADC_MAX)        # 3276 -> 80.0 %

DEFAULT_SPEED_KMH = 0.0
DEFAULT_RPM = 0
DEFAULT_BATTERY_V = 12.6
IDLE_RPM = 1400
RUNNING_BATTERY_V = 13.8


def clamp_adc(value: int) -> int:
    """Clamp an integer ADC value to ESP32 12-bit range [0, 4095]."""
    return max(0, min(ADC_MAX, int(round(value))))


def adc_to_coolant_c(adc: int) -> float:
    """Coolant = 60 + (ADC / 4095) * 70  [60-130 °C]."""
    adc = clamp_adc(adc)
    return round(60.0 + (adc / ADC_MAX) * 70.0, 2)


def adc_to_oil_pressure_bar(adc: int) -> float:
    """Oil pressure = (ADC / 4095) * 5  [0-5 bar]."""
    adc = clamp_adc(adc)
    return round((adc / ADC_MAX) * 5.0, 2)


def adc_to_brake_remaining_pct(adc: int) -> float:
    """Brake remaining = (ADC / 4095) * 100  [0-100 %]."""
    adc = clamp_adc(adc)
    return round((adc / ADC_MAX) * 100.0, 2)


def coolant_c_to_adc(temp_c: float) -> int:
    clamped = max(60.0, min(130.0, float(temp_c)))
    return clamp_adc(round(((clamped - 60.0) / 70.0) * ADC_MAX))


def oil_pressure_bar_to_adc(pressure_bar: float) -> int:
    clamped = max(0.0, min(5.0, float(pressure_bar)))
    return clamp_adc(round((clamped / 5.0) * ADC_MAX))


def brake_remaining_pct_to_adc(remaining_pct: float) -> int:
    clamped = max(0.0, min(100.0, float(remaining_pct)))
    return clamp_adc(round((clamped / 100.0) * ADC_MAX))


@dataclass
class VirtualSensorInputs:
    """Raw simulated sensor inputs fed into ESP32 1."""

    coolant_adc: int = DEFAULT_COOLANT_ADC
    oil_pressure_adc: int = DEFAULT_OIL_PRESSURE_ADC
    brake_pad_adc: int = DEFAULT_BRAKE_PAD_ADC
    vehicle_speed_kmh: float = DEFAULT_SPEED_KMH
    engine_rpm: int = DEFAULT_RPM
    battery_voltage_v: float = DEFAULT_BATTERY_V


class VirtualMotorcycleECU:
    """Represents ESP32 1, the virtual motorcycle Engine Control Unit."""

    ecu_id: str = "ESP32-1"

    def __init__(self, max_serial_lines: int = 80) -> None:
        self.inputs = VirtualSensorInputs()
        self.engine_running: bool = False
        self.sample_index: int = 0
        self.last_timestamp: str = self._now_iso()
        self._serial_buffer: Deque[Dict[str, str]] = deque(maxlen=max_serial_lines)
        self._append_serial("INFO", "ESP32-1 Virtual Motorcycle ECU initialized (12-bit ADC ready, SIMULATED).")

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def _append_serial(self, level: str, message: str, timestamp: Optional[str] = None) -> Dict[str, str]:
        ts = timestamp or self._now_iso()
        entry = {
            "timestamp": ts,
            "level": level,
            "source": self.ecu_id,
            "message": message,
        }
        self._serial_buffer.append(entry)
        return entry

    def compute_ecu_status(self) -> Dict[str, Any]:
        """Evaluate overall ECU health status and active advisories from simulated readings."""
        coolant = adc_to_coolant_c(self.inputs.coolant_adc)
        oil = adc_to_oil_pressure_bar(self.inputs.oil_pressure_adc)
        brake = adc_to_brake_remaining_pct(self.inputs.brake_pad_adc)
        batt = self.inputs.battery_voltage_v

        warnings: List[str] = []
        severity = "STANDBY" if not self.engine_running else "NOMINAL"

        if coolant >= 115.0:
            warnings.append(f"SIMULATED Coolant Overheat ({coolant:.1f} °C)")
            severity = "CRITICAL"
        elif coolant >= 105.0:
            warnings.append(f"SIMULATED Coolant High ({coolant:.1f} °C)")
            if severity != "CRITICAL":
                severity = "WARNING"

        if self.engine_running and oil <= 0.8:
            warnings.append(f"SIMULATED Low Oil Pressure ({oil:.2f} bar)")
            severity = "CRITICAL"
        elif self.engine_running and oil <= 1.5:
            warnings.append(f"SIMULATED Reduced Oil Pressure ({oil:.2f} bar)")
            if severity != "CRITICAL":
                severity = "WARNING"

        if brake <= 15.0:
            warnings.append(f"SIMULATED Critical Brake Pad Wear ({brake:.1f}%)")
            severity = "CRITICAL"
        elif brake <= 30.0:
            warnings.append(f"SIMULATED Low Brake Pad Remaining ({brake:.1f}%)")
            if severity != "CRITICAL":
                severity = "WARNING"

        if batt < 11.2:
            warnings.append(f"SIMULATED Low Battery Voltage ({batt:.1f} V)")
            if severity != "CRITICAL":
                severity = "WARNING"
        elif batt > 14.8:
            warnings.append(f"SIMULATED Over-Voltage ({batt:.1f} V)")
            if severity != "CRITICAL":
                severity = "WARNING"

        return {
            "state": severity,
            "engine_state": "RUNNING" if self.engine_running else "STOPPED",
            "warnings": warnings,
        }

    def start_engine(self) -> Dict[str, Any]:
        """Start the virtual motorcycle engine."""
        was_running = self.engine_running
        self.engine_running = True
        if self.inputs.engine_rpm < IDLE_RPM:
            self.inputs.engine_rpm = IDLE_RPM
        if abs(self.inputs.battery_voltage_v - DEFAULT_BATTERY_V) < 0.05:
            self.inputs.battery_voltage_v = RUNNING_BATTERY_V

        if not was_running:
            self._append_serial(
                "EVENT",
                f"Engine STARTED -> Ignition ON | Idle {self.inputs.engine_rpm} RPM | Charging {self.inputs.battery_voltage_v:.1f}V (SIMULATED)",
            )
        return self.get_snapshot()

    def stop_engine(self) -> Dict[str, Any]:
        """Stop the virtual motorcycle engine and zero rotational/motion outputs."""
        was_running = self.engine_running
        self.engine_running = False
        self.inputs.engine_rpm = 0
        self.inputs.vehicle_speed_kmh = 0.0
        if abs(self.inputs.battery_voltage_v - RUNNING_BATTERY_V) < 0.05:
            self.inputs.battery_voltage_v = DEFAULT_BATTERY_V

        if was_running:
            self._append_serial(
                "EVENT",
                "Engine STOPPED -> Ignition OFF | Speed 0.0 km/h | RPM 0 (SIMULATED)",
            )
        return self.get_snapshot()

    def reset(self) -> Dict[str, Any]:
        """Reset ESP32 1 virtual sensor inputs and engine state to Stage 2 defaults."""
        self.inputs = VirtualSensorInputs()
        self.engine_running = False
        self.sample_index = 0
        self.last_timestamp = self._now_iso()
        self._serial_buffer.clear()
        self._append_serial(
            "EVENT",
            "ECU RESET -> Coolant 85.0°C (ADC 1463), Oil 3.00 bar (ADC 2457), Brake 80.0% (ADC 3276) (SIMULATED)",
            timestamp=self.last_timestamp,
        )
        return self.get_snapshot()

    def update_inputs(
        self,
        *,
        coolant_adc: Optional[int] = None,
        oil_pressure_adc: Optional[int] = None,
        brake_pad_adc: Optional[int] = None,
        vehicle_speed_kmh: Optional[float] = None,
        engine_rpm: Optional[int] = None,
        battery_voltage_v: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Update simulated ADC potentiometers and secondary ECU parameters."""
        changes: List[str] = []

        if coolant_adc is not None:
            new_val = clamp_adc(coolant_adc)
            if new_val != self.inputs.coolant_adc:
                self.inputs.coolant_adc = new_val
                changes.append(f"Coolant ADC={new_val} ({adc_to_coolant_c(new_val):.1f}°C)")

        if oil_pressure_adc is not None:
            new_val = clamp_adc(oil_pressure_adc)
            if new_val != self.inputs.oil_pressure_adc:
                self.inputs.oil_pressure_adc = new_val
                changes.append(f"Oil ADC={new_val} ({adc_to_oil_pressure_bar(new_val):.2f} bar)")

        if brake_pad_adc is not None:
            new_val = clamp_adc(brake_pad_adc)
            if new_val != self.inputs.brake_pad_adc:
                self.inputs.brake_pad_adc = new_val
                changes.append(f"Brake ADC={new_val} ({adc_to_brake_remaining_pct(new_val):.1f}%)")

        if vehicle_speed_kmh is not None:
            clamped_speed = round(max(0.0, min(160.0, float(vehicle_speed_kmh))), 1)
            if not self.engine_running:
                clamped_speed = 0.0
            if clamped_speed != self.inputs.vehicle_speed_kmh:
                self.inputs.vehicle_speed_kmh = clamped_speed
                changes.append(f"Speed={clamped_speed:.1f} km/h")

        if engine_rpm is not None:
            clamped_rpm = max(0, min(12000, int(round(engine_rpm))))
            if not self.engine_running:
                clamped_rpm = 0
            if clamped_rpm != self.inputs.engine_rpm:
                self.inputs.engine_rpm = clamped_rpm
                changes.append(f"RPM={clamped_rpm}")

        if battery_voltage_v is not None:
            clamped_batt = round(max(9.0, min(15.0, float(battery_voltage_v))), 2)
            if clamped_batt != self.inputs.battery_voltage_v:
                self.inputs.battery_voltage_v = clamped_batt
                changes.append(f"Batt={clamped_batt:.2f}V")

        if changes:
            self._append_serial("INPUT", f"Pot/Sensor Update: {', '.join(changes)} (SIMULATED)")

        return self.get_snapshot()

    def tick(self) -> Dict[str, Any]:
        """Advance ESP32 1 by one 1-second sampling interval and emit a serial monitor line."""
        self.sample_index += 1
        ts = self._now_iso()
        self.last_timestamp = ts

        coolant = adc_to_coolant_c(self.inputs.coolant_adc)
        oil = adc_to_oil_pressure_bar(self.inputs.oil_pressure_adc)
        brake = adc_to_brake_remaining_pct(self.inputs.brake_pad_adc)
        ecu_status = self.compute_ecu_status()

        level = "WARN" if ecu_status["state"] in ("WARNING", "CRITICAL") else "DATA"
        self._append_serial(
            level,
            (
                f"#{self.sample_index:04d} [{ecu_status['engine_state']}/{ecu_status['state']}] "
                f"CLT={coolant:.1f}°C(ADC:{self.inputs.coolant_adc}) "
                f"OIL={oil:.2f}bar(ADC:{self.inputs.oil_pressure_adc}) "
                f"BRK={brake:.1f}%(ADC:{self.inputs.brake_pad_adc}) "
                f"SPD={self.inputs.vehicle_speed_kmh:.1f}km/h "
                f"RPM={self.inputs.engine_rpm} BAT={self.inputs.battery_voltage_v:.2f}V"
            ),
            timestamp=ts,
        )
        return self.get_snapshot()

    def get_snapshot(self) -> Dict[str, Any]:
        """Return full JSON-serializable ESP32 1 ECU telemetry snapshot."""
        coolant = adc_to_coolant_c(self.inputs.coolant_adc)
        oil = adc_to_oil_pressure_bar(self.inputs.oil_pressure_adc)
        brake = adc_to_brake_remaining_pct(self.inputs.brake_pad_adc)
        status = self.compute_ecu_status()

        return {
            "ecu_id": self.ecu_id,
            "simulated": True,
            "stage": 2,
            "sample_index": self.sample_index,
            "timestamp": self.last_timestamp,
            "engine_running": self.engine_running,
            "ecu_status": status,
            "adc": {
                "resolution_bits": 12,
                "max_value": ADC_MAX,
                "coolant_adc": self.inputs.coolant_adc,
                "oil_pressure_adc": self.inputs.oil_pressure_adc,
                "brake_pad_adc": self.inputs.brake_pad_adc,
            },
            "converted": {
                "coolant_temp_c": coolant,
                "oil_pressure_bar": oil,
                "brake_pad_remaining_pct": brake,
            },
            "secondary": {
                "vehicle_speed_kmh": self.inputs.vehicle_speed_kmh,
                "engine_rpm": self.inputs.engine_rpm,
                "battery_voltage_v": self.inputs.battery_voltage_v,
            },
            "serial_logs": list(self._serial_buffer),
        }
