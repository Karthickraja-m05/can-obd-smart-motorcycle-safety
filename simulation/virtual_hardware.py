"""
Stage 7 — Virtual Hardware Output State Module (OLED, Status LEDs, Buzzer).

Computes software-emulated ESP32 2 hardware output states strictly from:
- ESP32 2 CAN-decoded telematics (`telematics_snapshot`)
- Stage 5 safety risk classification (`fault_snapshot`)
- Stage 6 predictive early warnings (`predictive_snapshot`)

Note: Software hardware emulation only — not an electrical circuit solver.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class VirtualHardwareEmulator:
    """Computes live SSD1306 OLED lines, GPIO 25/26/27 LEDs, and GPIO 33 Buzzer state."""

    def compute_outputs(
        self,
        *,
        telematics_snapshot: Dict[str, Any],
        fault_snapshot: Dict[str, Any],
        predictive_snapshot: Optional[Dict[str, Any]] = None,
        can_snapshot: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        readings = telematics_snapshot.get("latest_readings") or {}
        overall_status = str(fault_snapshot.get("overall_status", "DATA UNAVAILABLE"))
        active_alerts = fault_snapshot.get("active_alerts") or []
        early_warnings = (predictive_snapshot or {}).get("early_warnings") or []
        data_unavailable = overall_status == "DATA UNAVAILABLE"

        def fmt(key: str, suffix: str, dec: int = 1) -> str:
            item = readings.get(key)
            if not item or item.get("stale", False):
                return "--"
            val = float(item["value"])
            return f"{int(round(val))}{suffix}" if dec == 0 else f"{val:.{dec}f}{suffix}"

        # GPIO 25 (Green), GPIO 26 (Yellow), GPIO 27 (Red), GPIO 33 (Buzzer)
        green_on = overall_status == "NORMAL"
        yellow_on = (overall_status == "WARNING") or data_unavailable or (
            overall_status == "NORMAL" and len(early_warnings) > 0
        )
        red_on = overall_status == "CRITICAL"
        buzzer_active = overall_status == "CRITICAL"

        if data_unavailable:
            line5 = "ALERT: CAN DATA UNAVAILABLE"
        elif active_alerts:
            top = active_alerts[0]
            line5 = f"{top['severity']}: {top['parameter'][:16]} {top['value']}"
        elif early_warnings:
            ew = early_warnings[0]
            line5 = f"EARLY: {ew['label'][:20]}"
        else:
            line5 = "STATUS: ALL SYSTEMS NORMAL"

        oled_lines: List[str] = [
            f"MOTO-TBOX [{overall_status}]",
            f"SPD:{fmt('vehicle_speed_kmh', 'km/h', 0)} RPM:{fmt('engine_rpm', '', 0)}",
            f"CLT:{fmt('coolant_temp_c', 'C', 1)} OIL:{fmt('oil_pressure_bar', 'b', 2)}",
            f"BRK:{fmt('brake_pad_remaining_pct', '%', 0)} BAT:{fmt('battery_voltage_v', 'V', 1)}",
            line5,
        ]

        can_counters = (can_snapshot or {}).get("counters") or {}

        return {
            "simulated": True,
            "emulation_disclaimer": "Software hardware emulation only — not an electrical circuit solver.",
            "stage": 7,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "overall_status": overall_status,
            "can_bus_active": bool((can_snapshot or {}).get("connected", False))
            and not bool((can_snapshot or {}).get("paused", False)),
            "can_tx_frames": int(can_counters.get("tx_frames", 0)),
            "oled": {
                "controller": "SSD1306 128x64 I2C (Emulated)",
                "sda_gpio": 21,
                "scl_gpio": 22,
                "lines": oled_lines,
                "data_valid": not data_unavailable,
            },
            "leds": {
                "green": {"gpio": 25, "on": green_on, "meaning": "Normal"},
                "yellow": {"gpio": 26, "on": yellow_on, "meaning": "Warning / Early Risk / Data Unavailable"},
                "red": {"gpio": 27, "on": red_on, "meaning": "Critical Fault"},
            },
            "buzzer": {
                "gpio": 33,
                "active": buzzer_active,
                "mode": "CRITICAL_PULSE" if buzzer_active else "OFF",
                "frequency_hz": 2400 if buzzer_active else 0,
            },
        }
