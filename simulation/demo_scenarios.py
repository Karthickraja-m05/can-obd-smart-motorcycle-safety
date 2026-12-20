"""
Stage 9 — Automatic Fault Scenarios and Presentation Demonstration Engine.

Modifies ONLY the virtual sensor / ECU inputs (`ESP32-1`) or CAN communication
layer (`VirtualCANNetwork`), allowing every change to propagate organically
through the full pipeline:
  Virtual Sensors -> ESP32-1 ECU -> CAN VirtualBus -> ESP32-2 Telematics Box
  -> Fault Detection -> Predictive Analytics -> Virtual Hardware & Dashboard.

Never bypasses the simulation by directly mutating dashboard warning states.
"""

from __future__ import annotations

import struct
import threading
import time
from typing import Any, Callable, Dict, List, Optional

import can

from simulation.can_obd import VirtualCANNetwork
from simulation.esp32_ecu import (
    VirtualMotorcycleECU,
    brake_remaining_pct_to_adc,
    coolant_c_to_adc,
    oil_pressure_bar_to_adc,
)


SCENARIO_CATALOG: List[Dict[str, str]] = [
    {
        "id": "normal_riding",
        "name": "1. Normal Riding",
        "description": "Healthy motorcycle cruising (82°C coolant, 3.2 bar oil, 82% brakes, 58 km/h, 4400 RPM, 13.8V).",
    },
    {
        "id": "gradual_overheating",
        "name": "2. Gradual Engine Overheating",
        "description": "Steadily ramps virtual coolant sensor ADC upward from 80°C through warning (100°C) into critical (115°C).",
    },
    {
        "id": "gradual_oil_drop",
        "name": "3. Gradual Oil Pressure Reduction",
        "description": "Steadily lowers oil pressure sensor ADC from 3.4 bar through warning (<1.8 bar) into critical (<1.0 bar).",
    },
    {
        "id": "accelerated_brake_wear",
        "name": "4. Accelerated Brake Pad Wear",
        "description": "Rapidly reduces brake pad ADC from 52% down to 10%, triggering accelerated wear prediction and critical alert.",
    },
    {
        "id": "simultaneous_faults",
        "name": "5. Multiple Simultaneous Faults",
        "description": "Drives coolant overheat, low oil pressure, and worn brake pads simultaneously through the CAN pipeline.",
    },
    {
        "id": "can_interruption",
        "name": "6. CAN Communication Interruption",
        "description": "Pauses VirtualBus CAN transmission so ESP32-2 detects stale timeout (>3s) and reports DATA UNAVAILABLE.",
    },
    {
        "id": "low_battery_voltage",
        "name": "7. Low Battery Voltage",
        "description": "Drops simulated charging voltage from 13.2V through warning (<12V) into critical (<11V) while engine runs.",
    },
    {
        "id": "invalid_can_frame",
        "name": "8. Invalid Sensor / CAN Frame",
        "description": "Injects unknown CAN ID (0x299), malformed DLC, and out-of-range 0x101 payloads onto VirtualBus for ESP32-2 rejection.",
    },
]

LIVE_DEMO_ID = "live_project_demonstration"


class ScenarioManager:
    """Single-timer-free state machine advanced by the 1 Hz backend telemetry loop."""

    def __init__(self, time_fn: Callable[[], float] = time.monotonic) -> None:
        self._lock = threading.Lock()
        self._time_fn = time_fn

        self.active_id: Optional[str] = None
        self.status: str = "IDLE"  # IDLE | RUNNING | PAUSED | COMPLETED
        self.tick_count: int = 0
        self.elapsed_sec: float = 0.0
        self._last_step_mono: Optional[float] = None

        self.phase_title: str = "Standby"
        self.phase_explanation: str = (
            "Select any fault scenario or press START LIVE PROJECT DEMONSTRATION to run the automated 70-second showcase."
        )

        # Recorded timing metrics (seconds from scenario/demo start)
        self.detection_time_sec: Optional[float] = None
        self.prediction_time_sec: Optional[float] = None
        self.critical_crossing_time_sec: Optional[float] = None
        self.early_warning_lead_time_sec: Optional[float] = None
        self._invalid_injected_this_run: bool = False

    def _reset_metrics_unlocked(self) -> None:
        self.tick_count = 0
        self.elapsed_sec = 0.0
        self._last_step_mono = self._time_fn()
        self.detection_time_sec = None
        self.prediction_time_sec = None
        self.critical_crossing_time_sec = None
        self.early_warning_lead_time_sec = None
        self._invalid_injected_this_run = False

    def start_scenario(
        self,
        scenario_id: str,
        *,
        ecu: VirtualMotorcycleECU,
        can_net: VirtualCANNetwork,
        clear_predictive_fn: Optional[Callable[[], None]] = None,
        clear_faults_fn: Optional[Callable[[], None]] = None,
    ) -> Dict[str, Any]:
        valid_ids = {s["id"] for s in SCENARIO_CATALOG} | {LIVE_DEMO_ID}
        if scenario_id not in valid_ids:
            raise ValueError(f"Unknown scenario ID: {scenario_id}")

        with self._lock:
            # Atomically replace any active scenario (prevents conflicting timers)
            self.active_id = scenario_id
            self.status = "RUNNING"
            self._reset_metrics_unlocked()

            # Ensure clean baseline propagation through VirtualBus
            can_net.connect()
            can_net.set_paused(False)

            if scenario_id == LIVE_DEMO_ID:
                ecu.reset()
                ecu.start_engine()
                if clear_predictive_fn:
                    clear_predictive_fn()
                if clear_faults_fn:
                    clear_faults_fn()
                self.phase_title = "Phase 1: Normal Riding Baseline"
                self.phase_explanation = (
                    "Collecting >=10 valid CAN samples at healthy cruising parameters before trend prediction."
                )
            elif scenario_id == "normal_riding":
                ecu.start_engine()
                self.phase_title = "Normal Riding"
                self.phase_explanation = "Healthy cruising telemetry propagating across VirtualBus."
            elif scenario_id == "can_interruption":
                ecu.start_engine()
                self.phase_title = "CAN Communication Interruption"
                self.phase_explanation = "Running healthy briefly, then pausing VirtualBus TX to trigger ESP32-2 stale timeout."
            elif scenario_id == "invalid_can_frame":
                ecu.start_engine()
                self.phase_title = "Invalid CAN Frame Injection"
                self.phase_explanation = "Injecting unknown ID, malformed DLC, and out-of-range frames onto VirtualBus."
            else:
                ecu.start_engine()
                if clear_predictive_fn:
                    clear_predictive_fn()
                self.phase_title = next(s["name"] for s in SCENARIO_CATALOG if s["id"] == scenario_id)
                self.phase_explanation = next(s["description"] for s in SCENARIO_CATALOG if s["id"] == scenario_id)

            # Apply initial t=0 sensor values immediately
            self._apply_step_unlocked(ecu=ecu, can_net=can_net)
            return self._build_snapshot_unlocked()

    def pause(self) -> Dict[str, Any]:
        with self._lock:
            if self.status == "RUNNING":
                self.status = "PAUSED"
            return self._build_snapshot_unlocked()

    def resume(self) -> Dict[str, Any]:
        with self._lock:
            if self.status == "PAUSED":
                self.status = "RUNNING"
                self._last_step_mono = self._time_fn()
            return self._build_snapshot_unlocked()

    def stop(self, can_net: Optional[VirtualCANNetwork] = None) -> Dict[str, Any]:
        with self._lock:
            self.status = "IDLE"
            self.active_id = None
            self.phase_title = "Stopped"
            self.phase_explanation = "Scenario stopped. Manual ECU & CAN controls remain active."
            if can_net is not None:
                can_net.connect()
                can_net.set_paused(False)
            return self._build_snapshot_unlocked()

    def reset_all(
        self,
        *,
        ecu: VirtualMotorcycleECU,
        can_net: VirtualCANNetwork,
        clear_predictive_fn: Optional[Callable[[], None]] = None,
        clear_faults_fn: Optional[Callable[[], None]] = None,
    ) -> Dict[str, Any]:
        with self._lock:
            self.active_id = None
            self.status = "IDLE"
            self._reset_metrics_unlocked()
            self.phase_title = "Standby"
            self.phase_explanation = (
                "Simulation reset to clean Stage 2–8 defaults. Ready for scenarios or live demonstration."
            )
            can_net.connect()
            can_net.set_paused(False)
            ecu.reset()
            if clear_predictive_fn:
                clear_predictive_fn()
            if clear_faults_fn:
                clear_faults_fn()
            return self._build_snapshot_unlocked()

    def _inject_invalid_frames_on_bus(self, channel: str) -> None:
        bus = None
        try:
            bus = can.interface.Bus(channel=channel, interface="virtual")
            bus.send(can.Message(arbitration_id=0x299, data=[0xDE, 0xAD], is_extended_id=False))
            bus.send(can.Message(arbitration_id=0x101, data=[0x21, 0x34, 0x00, 0x00], is_extended_id=False))
            bus.send(can.Message(arbitration_id=0x101, data=struct.pack(">H", 15000), is_extended_id=False))
        finally:
            if bus is not None:
                bus.shutdown()

    def _apply_step_unlocked(self, *, ecu: VirtualMotorcycleECU, can_net: VirtualCANNetwork) -> None:
        t = self.tick_count
        sid = self.active_id

        if sid == LIVE_DEMO_ID:
            # 40-second guided demo (< 70 seconds):
            # t=0..10: Normal riding (11 samples >= 10 minimum)
            # t=11..20: Developing coolant rise (+1.8°C/tick from 82°C -> 100°C) -> Early Warning
            # t=21..26: Warning state (100°C -> 109°C)
            # t=27..35: Critical state (110.8°C -> 116°C)
            # t>=36: Complete
            if t <= 10:
                self.phase_title = "Phase 1: Normal Riding"
                self.phase_explanation = (
                    f"Collecting baseline CAN telemetry ({t + 1}/11 samples) at 82.0°C coolant, 3.20 bar oil, 82% brakes."
                )
                ecu.update_inputs(
                    coolant_adc=coolant_c_to_adc(82.0),
                    oil_pressure_adc=oil_pressure_bar_to_adc(3.2),
                    brake_pad_adc=brake_remaining_pct_to_adc(82.0),
                    vehicle_speed_kmh=58.0,
                    engine_rpm=4400,
                    battery_voltage_v=13.8,
                )
            elif t <= 20:
                coolant = round(82.0 + (t - 10) * 1.8, 2)
                self.phase_title = (
                    "Phase 3: Predictive Early Warning"
                    if self.prediction_time_sec is not None
                    else "Phase 2: Developing Thermal Fault"
                )
                self.phase_explanation = (
                    f"Coolant rising (+1.8°C/s, now {coolant:.1f}°C). Linear regression detects impending overheat before critical."
                )
                ecu.update_inputs(
                    coolant_adc=coolant_c_to_adc(coolant),
                    vehicle_speed_kmh=64.0,
                    engine_rpm=5100,
                )
            elif t <= 26:
                coolant = round(100.5 + (t - 21) * 1.6, 2)  # 100.5 .. 108.5 °C
                self.phase_title = "Phase 4: Warning State (100–110°C)"
                self.phase_explanation = (
                    f"Coolant at {coolant:.1f}°C triggers Stage 5 WARNING classification (Yellow LED ON, rider advisory)."
                )
                ecu.update_inputs(coolant_adc=coolant_c_to_adc(coolant))
            elif t <= 35:
                coolant = min(116.0, round(110.5 + (t - 27) * 1.1, 2))
                self.phase_title = "Phase 5: Critical Overheat State (>=110°C)"
                self.phase_explanation = (
                    f"Coolant crossed critical ({coolant:.1f}°C): Red LED ON, OLED CRITICAL alert, Web Audio buzzer active."
                )
                ecu.update_inputs(coolant_adc=coolant_c_to_adc(coolant))
                if t == 35:
                    self.status = "COMPLETED"
            else:
                self.status = "COMPLETED"

        elif sid == "normal_riding":
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(82.0),
                oil_pressure_adc=oil_pressure_bar_to_adc(3.2),
                brake_pad_adc=brake_remaining_pct_to_adc(82.0),
                vehicle_speed_kmh=58.0,
                engine_rpm=4400,
                battery_voltage_v=13.8,
            )

        elif sid == "gradual_overheating":
            if t < 10:
                coolant = 80.0
            else:
                coolant = min(118.0, 80.0 + (t - 9) * 1.6)
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(coolant),
                oil_pressure_adc=oil_pressure_bar_to_adc(3.1),
                brake_pad_adc=brake_remaining_pct_to_adc(80.0),
                vehicle_speed_kmh=62.0,
                engine_rpm=4800,
                battery_voltage_v=13.8,
            )

        elif sid == "gradual_oil_drop":
            if t < 10:
                oil = 3.4
            else:
                oil = max(0.6, 3.4 - (t - 9) * 0.14)
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(86.0),
                oil_pressure_adc=oil_pressure_bar_to_adc(oil),
                brake_pad_adc=brake_remaining_pct_to_adc(80.0),
                vehicle_speed_kmh=54.0,
                engine_rpm=4100,
                battery_voltage_v=13.7,
            )

        elif sid == "accelerated_brake_wear":
            if t < 10:
                brake = 52.0
            else:
                brake = max(8.0, 52.0 - (t - 9) * 2.2)
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(85.0),
                oil_pressure_adc=oil_pressure_bar_to_adc(3.1),
                brake_pad_adc=brake_remaining_pct_to_adc(brake),
                vehicle_speed_kmh=68.0,
                engine_rpm=5000,
                battery_voltage_v=13.8,
            )

        elif sid == "simultaneous_faults":
            if t < 8:
                coolant, oil, brake = 88.0, 2.8, 45.0
            else:
                step = t - 7
                coolant = min(116.0, 88.0 + step * 2.0)
                oil = max(0.75, 2.8 - step * 0.16)
                brake = max(10.0, 45.0 - step * 2.5)
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(coolant),
                oil_pressure_adc=oil_pressure_bar_to_adc(oil),
                brake_pad_adc=brake_remaining_pct_to_adc(brake),
                vehicle_speed_kmh=48.0,
                engine_rpm=3900,
                battery_voltage_v=13.5,
            )

        elif sid == "can_interruption":
            if t < 2:
                ecu.update_inputs(
                    coolant_adc=coolant_c_to_adc(84.0),
                    oil_pressure_adc=oil_pressure_bar_to_adc(3.0),
                    brake_pad_adc=brake_remaining_pct_to_adc(80.0),
                    vehicle_speed_kmh=50.0,
                    engine_rpm=3800,
                    battery_voltage_v=13.8,
                )
            elif t == 2:
                can_net.set_paused(True)
                self.phase_explanation = "VirtualBus paused — awaiting ESP32-2 3.0s stale timeout detection."

        elif sid == "low_battery_voltage":
            if t < 10:
                batt = 13.2
            else:
                batt = max(10.2, 13.2 - (t - 9) * 0.15)
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(84.0),
                oil_pressure_adc=oil_pressure_bar_to_adc(3.0),
                brake_pad_adc=brake_remaining_pct_to_adc(80.0),
                vehicle_speed_kmh=44.0,
                engine_rpm=3300,
                battery_voltage_v=batt,
            )

        elif sid == "invalid_can_frame":
            ecu.update_inputs(
                coolant_adc=coolant_c_to_adc(85.0),
                oil_pressure_adc=oil_pressure_bar_to_adc(3.0),
                brake_pad_adc=brake_remaining_pct_to_adc(80.0),
                vehicle_speed_kmh=50.0,
                engine_rpm=3600,
                battery_voltage_v=13.8,
            )
            if can_net.connected:
                self._inject_invalid_frames_on_bus(can_net.channel)
                self._invalid_injected_this_run = True

    def step_before_tick(self, *, ecu: VirtualMotorcycleECU, can_net: VirtualCANNetwork) -> None:
        """Advance active scenario/demo by one 1 Hz step prior to ECU/CAN broadcast."""
        with self._lock:
            if self.status != "RUNNING" or self.active_id is None:
                return
            self.tick_count += 1
            self.elapsed_sec = round(self.tick_count * 1.0, 1)
            self._apply_step_unlocked(ecu=ecu, can_net=can_net)

    def observe_pipeline_outputs(
        self,
        *,
        fault_snapshot: Dict[str, Any],
        predictive_snapshot: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Record actual detection, prediction, critical crossing, and lead-time metrics."""
        with self._lock:
            if self.active_id is not None and self.status in ("RUNNING", "COMPLETED"):
                overall = fault_snapshot.get("overall_status", "NORMAL")
                early_count = int(predictive_snapshot.get("early_warning_count", 0))

                if self.prediction_time_sec is None and early_count > 0:
                    self.prediction_time_sec = self.elapsed_sec

                if self.detection_time_sec is None and overall in ("WARNING", "CRITICAL", "DATA UNAVAILABLE"):
                    self.detection_time_sec = self.elapsed_sec

                if self.critical_crossing_time_sec is None and overall == "CRITICAL":
                    self.critical_crossing_time_sec = self.elapsed_sec
                    if self.prediction_time_sec is not None:
                        self.early_warning_lead_time_sec = round(
                            max(0.0, self.critical_crossing_time_sec - self.prediction_time_sec),
                            2,
                        )

            return self._build_snapshot_unlocked()

    def _build_snapshot_unlocked(self) -> Dict[str, Any]:
        return {
            "simulated": True,
            "stage": 9,
            "active_scenario_id": self.active_id,
            "status": self.status,
            "tick_count": self.tick_count,
            "elapsed_sec": self.elapsed_sec,
            "phase_title": self.phase_title,
            "phase_explanation": self.phase_explanation,
            "metrics": {
                "detection_time_sec": self.detection_time_sec,
                "prediction_time_sec": self.prediction_time_sec,
                "critical_crossing_time_sec": self.critical_crossing_time_sec,
                "early_warning_lead_time_sec": self.early_warning_lead_time_sec,
            },
            "scenarios": SCENARIO_CATALOG,
        }

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return self._build_snapshot_unlocked()
