"""
Stage 5 — Fault Detection and Safety Classification Module.

Evaluates CAN-decoded sensor readings produced exclusively by the ESP32-2
Virtual Telematics Box (`simulation/telematics_box.py`).

Safety & Scope Notes:
- All thresholds are illustrative simulation values only, NOT manufacturer-certified
  safety limits.
- Purely advisory monitoring: does NOT implement automatic engine shutdown or
  automatic brake control.
"""

from __future__ import annotations

import threading
from collections import deque
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional


RISK_COLORS = {
    "NORMAL": "green",
    "WARNING": "yellow",
    "CRITICAL": "red",
    "DATA UNAVAILABLE": "gray",
}

SEVERITY_RANK = {
    "NORMAL": 0,
    "WARNING": 1,
    "CRITICAL": 2,
    "DATA UNAVAILABLE": 3,
}


@dataclass
class FaultThresholds:
    """Configurable illustrative demonstration thresholds (not OEM-certified limits)."""

    coolant_warning_c: float = 100.0
    coolant_critical_c: float = 110.0

    oil_warning_below_bar: float = 1.8
    oil_critical_below_bar: float = 1.0

    brake_warning_at_or_below_pct: float = 30.0
    brake_critical_at_or_below_pct: float = 15.0

    battery_warning_below_v: float = 12.0
    battery_critical_below_v: float = 11.0

    def validate(self) -> None:
        if self.coolant_warning_c >= self.coolant_critical_c:
            raise ValueError("Coolant warning threshold must be lower than critical threshold.")
        if self.oil_critical_below_bar >= self.oil_warning_below_bar:
            raise ValueError("Oil critical threshold must be lower than warning threshold.")
        if self.brake_critical_at_or_below_pct >= self.brake_warning_at_or_below_pct:
            raise ValueError("Brake critical threshold must be lower than warning threshold.")
        if self.battery_critical_below_v >= self.battery_warning_below_v:
            raise ValueError("Battery critical threshold must be lower than warning threshold.")


class FaultDetector:
    """
    Classifies rider & vehicle safety risk from ESP32-2 CAN-decoded telematics,
    maintains deduplicated fault history, and logs recovery events.
    """

    def __init__(self, max_history: int = 150) -> None:
        self._lock = threading.Lock()
        self.thresholds = FaultThresholds()
        self._event_counter: int = 0
        self._prev_states: Dict[str, str] = {}
        self._prev_values: Dict[str, str] = {}
        self._active_alerts: List[Dict[str, Any]] = []
        self._parameter_statuses: Dict[str, Dict[str, Any]] = {}
        self._fault_history: Deque[Dict[str, Any]] = deque(maxlen=max_history)
        self._overall_status: str = "DATA UNAVAILABLE"
        self._last_evaluated_at: Optional[str] = None

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(timezone.utc).isoformat()

    def set_thresholds(self, updates: Dict[str, float]) -> FaultThresholds:
        with self._lock:
            candidate = FaultThresholds(
                coolant_warning_c=float(updates.get("coolant_warning_c", self.thresholds.coolant_warning_c)),
                coolant_critical_c=float(updates.get("coolant_critical_c", self.thresholds.coolant_critical_c)),
                oil_warning_below_bar=float(updates.get("oil_warning_below_bar", self.thresholds.oil_warning_below_bar)),
                oil_critical_below_bar=float(updates.get("oil_critical_below_bar", self.thresholds.oil_critical_below_bar)),
                brake_warning_at_or_below_pct=float(
                    updates.get("brake_warning_at_or_below_pct", self.thresholds.brake_warning_at_or_below_pct)
                ),
                brake_critical_at_or_below_pct=float(
                    updates.get("brake_critical_at_or_below_pct", self.thresholds.brake_critical_at_or_below_pct)
                ),
                battery_warning_below_v=float(
                    updates.get("battery_warning_below_v", self.thresholds.battery_warning_below_v)
                ),
                battery_critical_below_v=float(
                    updates.get("battery_critical_below_v", self.thresholds.battery_critical_below_v)
                ),
            )
            candidate.validate()
            self.thresholds = candidate
            return self.thresholds

    def reset_thresholds(self) -> FaultThresholds:
        with self._lock:
            self.thresholds = FaultThresholds()
            return self.thresholds

    def clear_history(self) -> Dict[str, Any]:
        with self._lock:
            self._fault_history.clear()
            return self._build_snapshot_unlocked()

    def _next_event_id(self) -> str:
        self._event_counter += 1
        return f"flt-{self._event_counter:05d}"

    def _record_transition(
        self,
        *,
        key: str,
        parameter: str,
        new_state: str,
        value_display: str,
        recommended_action: str,
        ts: str,
    ) -> None:
        prev_state = self._prev_states.get(key)
        self._prev_states[key] = new_state
        self._prev_values[key] = value_display

        if prev_state is None:
            # Initial state: log only if starting in an abnormal state
            if new_state in ("WARNING", "CRITICAL", "DATA UNAVAILABLE"):
                self._fault_history.append(
                    {
                        "id": self._next_event_id(),
                        "timestamp": ts,
                        "event_type": "DATA_UNAVAILABLE" if new_state == "DATA UNAVAILABLE" else "FAULT",
                        "key": key,
                        "parameter": parameter,
                        "value": value_display,
                        "severity": new_state,
                        "color": RISK_COLORS[new_state],
                        "recommended_action": recommended_action,
                    }
                )
            return

        if prev_state == new_state:
            # Deduplicate: avoid repeating identical active fault alerts
            return

        if new_state == "NORMAL":
            self._fault_history.append(
                {
                    "id": self._next_event_id(),
                    "timestamp": ts,
                    "event_type": "RECOVERY",
                    "key": key,
                    "parameter": parameter,
                    "value": value_display,
                    "severity": "NORMAL",
                    "color": RISK_COLORS["NORMAL"],
                    "previous_severity": prev_state,
                    "recommended_action": f"Recovered from {prev_state} to Normal ({value_display}).",
                }
            )
        else:
            self._fault_history.append(
                {
                    "id": self._next_event_id(),
                    "timestamp": ts,
                    "event_type": "DATA_UNAVAILABLE" if new_state == "DATA UNAVAILABLE" else "FAULT",
                    "key": key,
                    "parameter": parameter,
                    "value": value_display,
                    "severity": new_state,
                    "color": RISK_COLORS[new_state],
                    "previous_severity": prev_state,
                    "recommended_action": recommended_action,
                }
            )

    def evaluate(
        self,
        telematics_snapshot: Dict[str, Any],
        *,
        engine_running: Optional[bool] = None,
    ) -> Dict[str, Any]:
        """
        Evaluate fault rules against decoded CAN sensor readings from ESP32-2.
        """
        with self._lock:
            ts = self._now_iso()
            self._last_evaluated_at = ts
            t = self.thresholds

            readings: Dict[str, Any] = telematics_snapshot.get("latest_readings") or {}
            comm_failure = bool(telematics_snapshot.get("can_comm_failure", False))
            stale_data = bool(telematics_snapshot.get("stale_data", False))
            connected = bool(telematics_snapshot.get("connected", False))

            required_keys = (
                "coolant_temp_c",
                "oil_pressure_bar",
                "brake_pad_remaining_pct",
                "battery_voltage_v",
                "engine_rpm",
            )
            missing_keys = [
                k for k in required_keys if k not in readings or readings[k].get("stale", False)
            ]
            data_unavailable = (not connected) or comm_failure or stale_data or bool(missing_keys)

            if data_unavailable:
                reason = (
                    "Telematics receiver disconnected"
                    if not connected
                    else "CAN telemetry stale or communication interrupted"
                )
                self._record_transition(
                    key="can_link",
                    parameter="CAN Telemetry Link",
                    new_state="DATA UNAVAILABLE",
                    value_display=telematics_snapshot.get("connection_status", "UNAVAILABLE"),
                    recommended_action=f"{reason}. Verify CAN link and ride with heightened visual vigilance.",
                    ts=ts,
                )

                self._parameter_statuses = {
                    "coolant_temp_c": {
                        "parameter": "Coolant Temperature",
                        "value_display": "DATA UNAVAILABLE",
                        "severity": "DATA UNAVAILABLE",
                        "color": RISK_COLORS["DATA UNAVAILABLE"],
                        "suppressed": False,
                        "recommended_action": "Awaiting valid CAN frame 0x101.",
                    },
                    "oil_pressure_bar": {
                        "parameter": "Engine Oil Pressure",
                        "value_display": "DATA UNAVAILABLE",
                        "severity": "DATA UNAVAILABLE",
                        "color": RISK_COLORS["DATA UNAVAILABLE"],
                        "suppressed": False,
                        "recommended_action": "Awaiting valid CAN frame 0x102.",
                    },
                    "brake_pad_remaining_pct": {
                        "parameter": "Brake Pad Remaining",
                        "value_display": "DATA UNAVAILABLE",
                        "severity": "DATA UNAVAILABLE",
                        "color": RISK_COLORS["DATA UNAVAILABLE"],
                        "suppressed": False,
                        "recommended_action": "Awaiting valid CAN frame 0x103.",
                    },
                    "battery_voltage_v": {
                        "parameter": "Battery Voltage",
                        "value_display": "DATA UNAVAILABLE",
                        "severity": "DATA UNAVAILABLE",
                        "color": RISK_COLORS["DATA UNAVAILABLE"],
                        "suppressed": False,
                        "recommended_action": "Awaiting valid CAN frame 0x106.",
                    },
                }
                self._active_alerts = [
                    {
                        "id": "active-can_link",
                        "timestamp": ts,
                        "key": "can_link",
                        "parameter": "CAN Telemetry Link",
                        "value": telematics_snapshot.get("connection_status", "UNAVAILABLE"),
                        "severity": "DATA UNAVAILABLE",
                        "color": RISK_COLORS["DATA UNAVAILABLE"],
                        "recommended_action": f"{reason}. Verify CAN link and ride with heightened visual vigilance.",
                    }
                ]
                self._overall_status = "DATA UNAVAILABLE"
                return self._build_snapshot_unlocked()

            # Valid fresh CAN telemetry is available -> recover can_link if previously unavailable
            self._record_transition(
                key="can_link",
                parameter="CAN Telemetry Link",
                new_state="NORMAL",
                value_display="ONLINE",
                recommended_action="CAN telemetry restored.",
                ts=ts,
            )

            coolant = float(readings["coolant_temp_c"]["value"])
            oil = float(readings["oil_pressure_bar"]["value"])
            brake = float(readings["brake_pad_remaining_pct"]["value"])
            battery = float(readings["battery_voltage_v"]["value"])
            decoded_rpm = float(readings["engine_rpm"]["value"])

            is_engine_running = (decoded_rpm > 0) if engine_running is None else bool(engine_running)

            active_alerts: List[Dict[str, Any]] = []
            param_statuses: Dict[str, Dict[str, Any]] = {}

            # 1. Coolant Temperature
            if coolant >= t.coolant_critical_c:
                c_sev = "CRITICAL"
                c_act = "Pull over safely, stop riding to prevent overheating, and inspect coolant level."
            elif coolant >= t.coolant_warning_c:
                c_sev = "WARNING"
                c_act = "Reduce high-RPM load, avoid heavy traffic idling, and monitor temperature."
            else:
                c_sev = "NORMAL"
                c_act = "Coolant temperature within illustrative normal range."
            c_disp = f"{coolant:.2f} °C"
            self._record_transition(
                key="coolant_temp_c",
                parameter="Coolant Temperature",
                new_state=c_sev,
                value_display=c_disp,
                recommended_action=c_act,
                ts=ts,
            )
            param_statuses["coolant_temp_c"] = {
                "parameter": "Coolant Temperature",
                "value": coolant,
                "value_display": c_disp,
                "severity": c_sev,
                "color": RISK_COLORS[c_sev],
                "suppressed": False,
                "recommended_action": c_act,
            }
            if c_sev != "NORMAL":
                active_alerts.append(
                    {
                        "id": "active-coolant_temp_c",
                        "timestamp": ts,
                        "key": "coolant_temp_c",
                        "parameter": "Coolant Temperature",
                        "value": c_disp,
                        "severity": c_sev,
                        "color": RISK_COLORS[c_sev],
                        "recommended_action": c_act,
                    }
                )

            # 2. Engine Oil Pressure (only evaluated when engine is running)
            if not is_engine_running:
                o_sev = "NORMAL"
                o_act = "Low oil pressure check suppressed while engine is intentionally stopped."
                o_suppressed = True
            elif oil < t.oil_critical_below_bar:
                o_sev = "CRITICAL"
                o_act = "Stop riding safely immediately and check engine oil level/pump before restarting."
                o_suppressed = False
            elif oil < t.oil_warning_below_bar:
                o_sev = "WARNING"
                o_act = "Low oil pressure advisory: reduce speed and inspect oil level at next safe stop."
                o_suppressed = False
            else:
                o_sev = "NORMAL"
                o_act = "Oil pressure within illustrative normal range."
                o_suppressed = False
            o_disp = f"{oil:.2f} bar"
            self._record_transition(
                key="oil_pressure_bar",
                parameter="Engine Oil Pressure",
                new_state=o_sev,
                value_display=o_disp,
                recommended_action=o_act,
                ts=ts,
            )
            param_statuses["oil_pressure_bar"] = {
                "parameter": "Engine Oil Pressure",
                "value": oil,
                "value_display": o_disp,
                "severity": o_sev,
                "color": RISK_COLORS[o_sev],
                "suppressed": o_suppressed,
                "recommended_action": o_act,
            }
            if o_sev != "NORMAL":
                active_alerts.append(
                    {
                        "id": "active-oil_pressure_bar",
                        "timestamp": ts,
                        "key": "oil_pressure_bar",
                        "parameter": "Engine Oil Pressure",
                        "value": o_disp,
                        "severity": o_sev,
                        "color": RISK_COLORS[o_sev],
                        "recommended_action": o_act,
                    }
                )

            # 3. Brake Pad Remaining
            if brake <= t.brake_critical_at_or_below_pct:
                b_sev = "CRITICAL"
                b_act = "Critical brake pad wear: reduce speed immediately, avoid urban/pedestrian risk zones, and service brakes."
            elif brake <= t.brake_warning_at_or_below_pct:
                b_sev = "WARNING"
                b_act = "Brake pad wear advisory: increase stopping distance for pedestrians and schedule pad replacement."
            else:
                b_sev = "NORMAL"
                b_act = "Brake pad remaining within illustrative normal range."
            b_disp = f"{brake:.2f} %"
            self._record_transition(
                key="brake_pad_remaining_pct",
                parameter="Brake Pad Remaining",
                new_state=b_sev,
                value_display=b_disp,
                recommended_action=b_act,
                ts=ts,
            )
            param_statuses["brake_pad_remaining_pct"] = {
                "parameter": "Brake Pad Remaining",
                "value": brake,
                "value_display": b_disp,
                "severity": b_sev,
                "color": RISK_COLORS[b_sev],
                "suppressed": False,
                "recommended_action": b_act,
            }
            if b_sev != "NORMAL":
                active_alerts.append(
                    {
                        "id": "active-brake_pad_remaining_pct",
                        "timestamp": ts,
                        "key": "brake_pad_remaining_pct",
                        "parameter": "Brake Pad Remaining",
                        "value": b_disp,
                        "severity": b_sev,
                        "color": RISK_COLORS[b_sev],
                        "recommended_action": b_act,
                    }
                )

            # 4. Battery Voltage (evaluated while engine is running)
            if not is_engine_running:
                v_sev = "NORMAL"
                v_act = "Running-alternator voltage check suppressed while engine is stopped."
                v_suppressed = True
            elif battery < t.battery_critical_below_v:
                v_sev = "CRITICAL"
                v_act = "Critical low charging voltage: risk of ignition/lighting loss; stop safely and inspect battery/stator."
                v_suppressed = False
            elif battery < t.battery_warning_below_v:
                v_sev = "WARNING"
                v_act = "Low charging voltage advisory: inspect battery terminals and charging system soon."
                v_suppressed = False
            else:
                v_sev = "NORMAL"
                v_act = "Battery voltage within illustrative normal range."
                v_suppressed = False
            v_disp = f"{battery:.2f} V"
            self._record_transition(
                key="battery_voltage_v",
                parameter="Battery Voltage",
                new_state=v_sev,
                value_display=v_disp,
                recommended_action=v_act,
                ts=ts,
            )
            param_statuses["battery_voltage_v"] = {
                "parameter": "Battery Voltage",
                "value": battery,
                "value_display": v_disp,
                "severity": v_sev,
                "color": RISK_COLORS[v_sev],
                "suppressed": v_suppressed,
                "recommended_action": v_act,
            }
            if v_sev != "NORMAL":
                active_alerts.append(
                    {
                        "id": "active-battery_voltage_v",
                        "timestamp": ts,
                        "key": "battery_voltage_v",
                        "parameter": "Battery Voltage",
                        "value": v_disp,
                        "severity": v_sev,
                        "color": RISK_COLORS[v_sev],
                        "recommended_action": v_act,
                    }
                )

            # Overall risk classifier = most severe active fault
            highest = "NORMAL"
            for alert in active_alerts:
                if SEVERITY_RANK[alert["severity"]] > SEVERITY_RANK[highest]:
                    highest = alert["severity"]

            self._parameter_statuses = param_statuses
            self._active_alerts = sorted(
                active_alerts,
                key=lambda item: SEVERITY_RANK.get(item["severity"], 0),
                reverse=True,
            )
            self._overall_status = highest
            return self._build_snapshot_unlocked()

    def _build_snapshot_unlocked(self) -> Dict[str, Any]:
        return {
            "simulated": True,
            "stage": 5,
            "advisory_only": True,
            "auto_control_note": "Monitoring & advisory only — no automatic engine shutdown or brake control.",
            "threshold_disclaimer": "Illustrative simulation thresholds only — not manufacturer-certified safety limits.",
            "overall_status": self._overall_status,
            "overall_color": RISK_COLORS.get(self._overall_status, "gray"),
            "active_fault_count": len(self._active_alerts),
            "last_evaluated_at": self._last_evaluated_at,
            "thresholds": asdict(self.thresholds),
            "parameter_statuses": self._parameter_statuses,
            "active_alerts": self._active_alerts,
            "fault_history": list(reversed(self._fault_history)),
        }

    def get_snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return self._build_snapshot_unlocked()
