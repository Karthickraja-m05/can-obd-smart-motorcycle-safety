"""
FastAPI backend for the CAN-OBD Based Smart Motorcycle Telematics
and Predictive Safety Monitoring System (Stage 1 Foundation + Stage 2 ESP32-1 Virtual ECU).
"""

from __future__ import annotations

import asyncio
import csv
import io
import json
import sys
import time
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional, Set

from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from pydantic import BaseModel, Field

# Ensure project root is importable regardless of current working directory
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from simulation.can_obd import VirtualCANNetwork
from simulation.can_readiness import check_virtual_bus_readiness
from simulation.demo_scenarios import LIVE_DEMO_ID, ScenarioManager
from simulation.esp32_ecu import VirtualMotorcycleECU
from simulation.fault_detector import FaultDetector
from simulation.modules_registry import PLANNED_MODULES
from simulation.predictive_analytics import PredictiveAnalyzer
from simulation.telematics_box import VirtualTelematicsBox
from simulation.virtual_hardware import VirtualHardwareEmulator


APP_TITLE = "CAN-OBD Smart Motorcycle Telematics & Predictive Safety API"
APP_VERSION = "1.0.0"
CURRENT_STAGE = 10

START_TIME = time.monotonic()
VIRTUAL_BUS_STATUS: Dict[str, Any] = {}
esp32_ecu = VirtualMotorcycleECU()
can_network = VirtualCANNetwork()
telematics_box = VirtualTelematicsBox()
fault_detector = FaultDetector()
predictive_analyzer = PredictiveAnalyzer()
virtual_hardware = VirtualHardwareEmulator()
scenario_manager = ScenarioManager()


class ECUInputsPayload(BaseModel):
    coolant_adc: Optional[int] = Field(default=None, ge=0, le=4095)
    oil_pressure_adc: Optional[int] = Field(default=None, ge=0, le=4095)
    brake_pad_adc: Optional[int] = Field(default=None, ge=0, le=4095)
    vehicle_speed_kmh: Optional[float] = Field(default=None, ge=0.0, le=160.0)
    engine_rpm: Optional[int] = Field(default=None, ge=0, le=12000)
    battery_voltage_v: Optional[float] = Field(default=None, ge=9.0, le=15.0)


class ECUCommandPayload(BaseModel):
    command: Literal["start", "stop", "reset"]


class CANControlPayload(BaseModel):
    action: Literal["connect", "disconnect", "pause", "resume", "clear"]


class OBDRequestPayload(BaseModel):
    pid: Literal[5, 12, 13]


class TelematicsControlPayload(BaseModel):
    action: Literal["connect", "disconnect", "clear", "set_timeout"]
    timeout_sec: Optional[float] = Field(default=None, ge=0.5, le=60.0)


class FaultThresholdsPayload(BaseModel):
    reset: bool = False
    coolant_warning_c: Optional[float] = None
    coolant_critical_c: Optional[float] = None
    oil_warning_below_bar: Optional[float] = None
    oil_critical_below_bar: Optional[float] = None
    brake_warning_at_or_below_pct: Optional[float] = None
    brake_critical_at_or_below_pct: Optional[float] = None
    battery_warning_below_v: Optional[float] = None
    battery_critical_below_v: Optional[float] = None


class PredictiveConfigPayload(BaseModel):
    reset: bool = False
    prediction_horizon_sec: Optional[float] = None
    smoothing_window: Optional[int] = None
    moving_avg_window: Optional[int] = None
    regression_window: Optional[int] = None
    min_coolant_slope_c_per_sec: Optional[float] = None
    min_oil_slope_bar_per_sec: Optional[float] = None
    min_brake_slope_pct_per_sec: Optional[float] = None
    accelerated_brake_wear_pct_per_sec: Optional[float] = None
    min_battery_slope_v_per_sec: Optional[float] = None


class DemoControlPayload(BaseModel):
    action: Literal["start_scenario", "start_live_demo", "pause", "resume", "stop", "reset"]
    scenario_id: Optional[str] = None


class ConnectionManager:
    """Manages active WebSocket clients for Stage 1 heartbeat & Stage 2 ESP32-1 telemetry."""

    def __init__(self) -> None:
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active_connections.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active_connections.discard(websocket)

    async def send_personal_json(self, websocket: WebSocket, payload: Dict[str, Any]) -> None:
        await websocket.send_json(payload)

    async def broadcast_json(self, payload: Dict[str, Any]) -> None:
        stale: List[WebSocket] = []
        for connection in list(self.active_connections):
            try:
                await connection.send_json(payload)
            except Exception:
                stale.append(connection)
        for conn in stale:
            self.disconnect(conn)


manager = ConnectionManager()


def build_stage1_packet(sequence: int) -> Dict[str, Any]:
    """Construct a Stage 1/2 live telemetry heartbeat payload."""
    return {
        "type": "stage1_heartbeat",
        "stage": CURRENT_STAGE,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "uptime_sec": round(time.monotonic() - START_TIME, 1),
        "sequence": sequence,
        "backend_status": "online",
        "virtual_bus_ready": bool(VIRTUAL_BUS_STATUS.get("ready", False)),
        "connected_clients": len(manager.active_connections),
        "pipeline_nodes": [
            {"id": "sensors", "label": "Virtual Sensors", "stage": 2, "state": "active_stage_2"},
            {"id": "ecu", "label": "Virtual ECU (ESP32-1)", "stage": 2, "state": "active_stage_2"},
            {"id": "can_obd", "label": "CAN-OBD VirtualBus", "stage": 3, "state": "active_stage_3"},
            {"id": "telematics", "label": "Telematics Box (ESP32-2)", "stage": 4, "state": "active_stage_4"},
            {"id": "faults", "label": "Fault Detection", "stage": 5, "state": "active_stage_5"},
            {"id": "predictive", "label": "Predictive Analysis", "stage": 6, "state": "active_stage_6"},
            {"id": "hmi", "label": "OLED, LED, Buzzer & Dashboard", "stage": "7-8", "state": "active_stage_8"},
        ],
    }


def build_ecu_packet(snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap ESP32 1 ECU snapshot into a WebSocket telemetry message."""
    return {
        "type": "ecu_telemetry",
        "stage": CURRENT_STAGE,
        "data": snapshot,
    }


def build_can_packet(can_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap VirtualCANNetwork snapshot into a WebSocket telemetry message."""
    return {
        "type": "can_telemetry",
        "stage": CURRENT_STAGE,
        "data": can_snapshot,
    }


def build_telematics_packet(tbox_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap VirtualTelematicsBox (ESP32-2) snapshot into a WebSocket telemetry message."""
    return {
        "type": "telematics_telemetry",
        "stage": CURRENT_STAGE,
        "data": tbox_snapshot,
    }


def build_fault_packet(fault_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap FaultDetector snapshot into a WebSocket telemetry message."""
    return {
        "type": "fault_telemetry",
        "stage": CURRENT_STAGE,
        "data": fault_snapshot,
    }


def build_predictive_packet(pred_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap PredictiveAnalyzer snapshot into a WebSocket telemetry message."""
    return {
        "type": "predictive_telemetry",
        "stage": CURRENT_STAGE,
        "data": pred_snapshot,
    }


def build_hardware_packet(hw_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap VirtualHardwareEmulator snapshot into a WebSocket telemetry message."""
    return {
        "type": "hardware_telemetry",
        "stage": CURRENT_STAGE,
        "data": hw_snapshot,
    }


def build_demo_packet(demo_snapshot: Dict[str, Any]) -> Dict[str, Any]:
    """Wrap ScenarioManager snapshot into a WebSocket telemetry message."""
    return {
        "type": "demo_telemetry",
        "stage": CURRENT_STAGE,
        "data": demo_snapshot,
    }


def execute_demo_control(action: str, scenario_id: Optional[str] = None) -> Dict[str, Any]:
    if action == "start_live_demo":
        return scenario_manager.start_scenario(
            LIVE_DEMO_ID,
            ecu=esp32_ecu,
            can_net=can_network,
            clear_predictive_fn=predictive_analyzer.clear_buffers,
            clear_faults_fn=fault_detector.clear_history,
        )
    if action == "start_scenario":
        if not scenario_id:
            raise ValueError("scenario_id is required for start_scenario")
        return scenario_manager.start_scenario(
            scenario_id,
            ecu=esp32_ecu,
            can_net=can_network,
            clear_predictive_fn=predictive_analyzer.clear_buffers,
            clear_faults_fn=fault_detector.clear_history,
        )
    if action == "pause":
        return scenario_manager.pause()
    if action == "resume":
        return scenario_manager.resume()
    if action == "stop":
        return scenario_manager.stop(can_net=can_network)
    if action == "reset":
        return scenario_manager.reset_all(
            ecu=esp32_ecu,
            can_net=can_network,
            clear_predictive_fn=predictive_analyzer.clear_buffers,
            clear_faults_fn=fault_detector.clear_history,
        )
    raise ValueError(f"Unsupported demo action: {action}")


def execute_telematics_control(action: str, timeout_sec: Optional[float] = None) -> Dict[str, Any]:
    if action == "connect":
        return telematics_box.connect()
    if action == "disconnect":
        return telematics_box.disconnect()
    if action == "clear":
        return telematics_box.clear_buffers()
    if action == "set_timeout":
        if timeout_sec is None:
            raise ValueError("timeout_sec is required for set_timeout")
        return telematics_box.set_stale_timeout(timeout_sec)
    raise ValueError(f"Unsupported telematics control action: {action}")


def execute_can_control(action: str) -> Dict[str, Any]:
    if action == "connect":
        return can_network.connect()
    if action == "disconnect":
        return can_network.disconnect()
    if action == "pause":
        return can_network.set_paused(True)
    if action == "resume":
        return can_network.set_paused(False)
    if action == "clear":
        return can_network.clear_log()
    raise ValueError(f"Unsupported CAN control action: {action}")


def execute_ecu_command(command: str) -> Dict[str, Any]:
    if command == "start":
        return esp32_ecu.start_engine()
    if command == "stop":
        return esp32_ecu.stop_engine()
    if command == "reset":
        return esp32_ecu.reset()
    raise ValueError(f"Unsupported ECU command: {command}")


async def telemetry_broadcaster() -> None:
    """Tick scenario, ESP32 1, VirtualBus CAN, ESP32 2, Faults, Predictive, Virtual HW, and broadcast."""
    sequence = 0
    while True:
        sequence += 1
        scenario_manager.step_before_tick(ecu=esp32_ecu, can_net=can_network)
        snapshot = esp32_ecu.tick()
        can_snapshot = can_network.transmit_ecu_cycle(snapshot)
        tbox_snapshot = telematics_box.poll(bus_link_active=can_snapshot["connected"])
        fault_snapshot = fault_detector.evaluate(tbox_snapshot)
        pred_snapshot = predictive_analyzer.ingest_and_analyze(tbox_snapshot, fault_detector.thresholds)
        hw_snapshot = virtual_hardware.compute_outputs(
            telematics_snapshot=tbox_snapshot,
            fault_snapshot=fault_snapshot,
            predictive_snapshot=pred_snapshot,
            can_snapshot=can_snapshot,
        )
        demo_snapshot = scenario_manager.observe_pipeline_outputs(
            fault_snapshot=fault_snapshot,
            predictive_snapshot=pred_snapshot,
        )
        if manager.active_connections:
            await manager.broadcast_json(build_stage1_packet(sequence))
            await manager.broadcast_json(build_ecu_packet(snapshot))
            await manager.broadcast_json(build_can_packet(can_snapshot))
            await manager.broadcast_json(build_telematics_packet(tbox_snapshot))
            await manager.broadcast_json(build_fault_packet(fault_snapshot))
            await manager.broadcast_json(build_predictive_packet(pred_snapshot))
            await manager.broadcast_json(build_hardware_packet(hw_snapshot))
            await manager.broadcast_json(build_demo_packet(demo_snapshot))
        await asyncio.sleep(1.0)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    global VIRTUAL_BUS_STATUS
    VIRTUAL_BUS_STATUS = check_virtual_bus_readiness()
    telematics_box.connect()
    can_network.connect()
    task = asyncio.create_task(telemetry_broadcaster())
    try:
        yield
    finally:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        can_network.disconnect()
        telematics_box.disconnect()


app = FastAPI(
    title=APP_TITLE,
    version=APP_VERSION,
    description=(
        "CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System "
        "(Stage 1 Foundation + Stage 2 ESP32-1 Virtual ECU)."
    ),
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def get_health() -> Dict[str, Any]:
    """Liveness and system readiness endpoint."""
    if not VIRTUAL_BUS_STATUS:
        VIRTUAL_BUS_STATUS.update(check_virtual_bus_readiness())
    return {
        "status": "ok",
        "project": "CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System",
        "theme": "Protecting Two-Wheeler Riders and Pedestrians",
        "stage": CURRENT_STAGE,
        "version": APP_VERSION,
        "uptime_sec": round(time.monotonic() - START_TIME, 1),
        "websocket_clients": len(manager.active_connections),
        "can_virtual_bus": VIRTUAL_BUS_STATUS,
        "ecu_id": esp32_ecu.ecu_id,
        "engine_running": esp32_ecu.engine_running,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/system/overview")
async def get_system_overview() -> Dict[str, Any]:
    """Return architecture overview and module roadmap status."""
    if not VIRTUAL_BUS_STATUS:
        VIRTUAL_BUS_STATUS.update(check_virtual_bus_readiness())
    return {
        "project_name": "Motorcycle_Telematics_Simulation",
        "title": "CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System",
        "theme": "Protecting Two-Wheeler Riders and Pedestrians",
        "current_stage": CURRENT_STAGE,
        "total_stages": 10,
        "simulation_mode": "100% Software Simulation (No Physical Hardware)",
        "can_virtual_bus": VIRTUAL_BUS_STATUS,
        "planned_modules": PLANNED_MODULES,
        "architecture_pipeline": [
            "Virtual Sensors",
            "Virtual ECU",
            "CAN-OBD Communication",
            "Telematics Box",
            "Fault Detection",
            "Predictive Analysis",
            "OLED, LED, Buzzer and Rider Dashboard",
        ],
    }


@app.post("/api/system/ping-bus")
async def ping_virtual_bus() -> Dict[str, Any]:
    """Run an on-demand python-can VirtualBus loopback readiness check."""
    result = check_virtual_bus_readiness()
    VIRTUAL_BUS_STATUS.clear()
    VIRTUAL_BUS_STATUS.update(result)
    return result


@app.get("/api/ecu/state")
async def get_ecu_state() -> Dict[str, Any]:
    """Return current ESP32 1 virtual motorcycle ECU state and sensor readings."""
    return esp32_ecu.get_snapshot()


@app.post("/api/ecu/inputs")
async def set_ecu_inputs(payload: ECUInputsPayload) -> Dict[str, Any]:
    """Update virtual potentiometer ADC or secondary parameters on ESP32 1."""
    snapshot = esp32_ecu.update_inputs(
        coolant_adc=payload.coolant_adc,
        oil_pressure_adc=payload.oil_pressure_adc,
        brake_pad_adc=payload.brake_pad_adc,
        vehicle_speed_kmh=payload.vehicle_speed_kmh,
        engine_rpm=payload.engine_rpm,
        battery_voltage_v=payload.battery_voltage_v,
    )
    if manager.active_connections:
        await manager.broadcast_json(build_ecu_packet(snapshot))
    return snapshot


@app.post("/api/ecu/command")
async def send_ecu_command(payload: ECUCommandPayload) -> Dict[str, Any]:
    """Execute start, stop, or reset command on ESP32 1."""
    snapshot = execute_ecu_command(payload.command)
    if manager.active_connections:
        await manager.broadcast_json(build_ecu_packet(snapshot))
    return snapshot


@app.get("/api/can/state")
async def get_can_state() -> Dict[str, Any]:
    """Return current VirtualBus CAN monitor state, counters, and frame log."""
    return can_network.get_snapshot()


@app.post("/api/can/control")
async def control_can_bus(payload: CANControlPayload) -> Dict[str, Any]:
    """Connect, disconnect, pause, resume, or clear logs on the VirtualBus CAN monitor."""
    snapshot = execute_can_control(payload.action)
    if manager.active_connections:
        await manager.broadcast_json(build_can_packet(snapshot))
    return snapshot


@app.post("/api/can/obd-request")
async def trigger_obd_request(payload: OBDRequestPayload) -> Dict[str, Any]:
    """Execute an educational OBD-II Mode 01 request-response cycle (0x7DF -> 0x7E8) over VirtualBus."""
    try:
        result = can_network.send_obd_diagnostic_request(payload.pid, esp32_ecu.get_snapshot())
    except RuntimeError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if manager.active_connections:
        await manager.broadcast_json(build_can_packet(result["can_state"]))
    return result


@app.get("/api/telematics/state")
async def get_telematics_state() -> Dict[str, Any]:
    """Return ESP32 2 Telematics Box state, decoded CAN readings, history, and reception log."""
    return telematics_box.get_snapshot(bus_link_active=can_network.connected)


@app.post("/api/telematics/control")
async def control_telematics_box(payload: TelematicsControlPayload) -> Dict[str, Any]:
    """Connect, disconnect, clear buffers, or update stale timeout on ESP32 2."""
    try:
        snapshot = execute_telematics_control(payload.action, payload.timeout_sec)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if manager.active_connections:
        await manager.broadcast_json(build_telematics_packet(snapshot))
    return snapshot


@app.get("/api/faults/state")
async def get_faults_state() -> Dict[str, Any]:
    """Return Stage 5 fault classification, active alerts, thresholds, and history."""
    return fault_detector.get_snapshot()


@app.post("/api/faults/thresholds")
async def update_fault_thresholds(payload: FaultThresholdsPayload) -> Dict[str, Any]:
    """Update or reset illustrative fault thresholds and re-evaluate from ESP32-2 readings."""
    try:
        if payload.reset:
            fault_detector.reset_thresholds()
        else:
            updates = {
                k: v
                for k, v in payload.model_dump(exclude={"reset"}).items()
                if v is not None
            }
            fault_detector.set_thresholds(updates)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    tbox_snap = telematics_box.get_snapshot(bus_link_active=can_network.connected)
    fault_snap = fault_detector.evaluate(tbox_snap)
    if manager.active_connections:
        await manager.broadcast_json(build_fault_packet(fault_snap))
    return fault_snap


@app.post("/api/faults/clear")
async def clear_fault_history() -> Dict[str, Any]:
    """Clear timestamped fault & recovery history log."""
    fault_snap = fault_detector.clear_history()
    if manager.active_connections:
        await manager.broadcast_json(build_fault_packet(fault_snap))
    return fault_snap


@app.get("/api/predictive/state")
async def get_predictive_state() -> Dict[str, Any]:
    """Return Stage 6 moving-average & linear-regression predictive trend snapshot."""
    return predictive_analyzer.get_snapshot()


@app.post("/api/predictive/config")
async def update_predictive_config(payload: PredictiveConfigPayload) -> Dict[str, Any]:
    """Update or reset predictive horizon / smoothing / minimum trend settings."""
    try:
        if payload.reset:
            predictive_analyzer.reset_config()
        else:
            updates = {
                k: v for k, v in payload.model_dump(exclude={"reset"}).items() if v is not None
            }
            predictive_analyzer.set_config(updates)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    tbox_snap = telematics_box.get_snapshot(bus_link_active=can_network.connected)
    pred_snap = predictive_analyzer.ingest_and_analyze(tbox_snap, fault_detector.thresholds)
    if manager.active_connections:
        await manager.broadcast_json(build_predictive_packet(pred_snap))
    return pred_snap


@app.post("/api/predictive/clear")
async def clear_predictive_buffers() -> Dict[str, Any]:
    """Clear rolling historical trend buffers."""
    predictive_analyzer.clear_buffers()
    tbox_snap = telematics_box.get_snapshot(bus_link_active=can_network.connected)
    pred_snap = predictive_analyzer.ingest_and_analyze(tbox_snap, fault_detector.thresholds)
    if manager.active_connections:
        await manager.broadcast_json(build_predictive_packet(pred_snap))
    return pred_snap


@app.get("/api/hardware/state")
async def get_hardware_state() -> Dict[str, Any]:
    """Return Stage 7 virtual hardware outputs (OLED, Green/Yellow/Red LEDs, Buzzer)."""
    tbox_snap = telematics_box.get_snapshot(bus_link_active=can_network.connected)
    return virtual_hardware.compute_outputs(
        telematics_snapshot=tbox_snap,
        fault_snapshot=fault_detector.get_snapshot(),
        predictive_snapshot=predictive_analyzer.get_snapshot(),
        can_snapshot=can_network.get_snapshot(),
    )


@app.get("/api/demo/state")
async def get_demo_state() -> Dict[str, Any]:
    """Return Stage 9 scenario catalog, active phase, and recorded demonstration metrics."""
    return scenario_manager.get_snapshot()


@app.post("/api/demo/control")
async def control_demo(payload: DemoControlPayload) -> Dict[str, Any]:
    """Start, pause, resume, stop, or reset automatic fault scenarios / live demonstration."""
    try:
        demo_snap = execute_demo_control(payload.action, payload.scenario_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if manager.active_connections:
        await manager.broadcast_json(build_demo_packet(demo_snap))
        await manager.broadcast_json(build_ecu_packet(esp32_ecu.get_snapshot()))
        await manager.broadcast_json(build_can_packet(can_network.get_snapshot()))
        await manager.broadcast_json(
            build_telematics_packet(telematics_box.get_snapshot(bus_link_active=can_network.connected))
        )
        await manager.broadcast_json(build_fault_packet(fault_detector.get_snapshot()))
        await manager.broadcast_json(build_predictive_packet(predictive_analyzer.get_snapshot()))
    return demo_snap


def _make_csv_response(headers: List[str], rows: List[List[Any]], filename: str) -> Response:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(headers)
    writer.writerows(rows)
    return Response(
        content=buf.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/api/export/sensors.csv")
async def export_sensors_csv() -> Response:
    """Export CAN-decoded historical sensor readings from ESP32-2 Telematics Box as CSV."""
    tbox = telematics_box.get_snapshot(bus_link_active=can_network.connected)
    rows = [
        [
            pt.get("timestamp"),
            pt.get("coolant_temp_c"),
            pt.get("oil_pressure_bar"),
            pt.get("brake_pad_remaining_pct"),
            pt.get("vehicle_speed_kmh"),
            pt.get("engine_rpm"),
            pt.get("battery_voltage_v"),
            "SIMULATED_CAN_DECODED",
        ]
        for pt in tbox.get("history_buffer", [])
    ]
    return _make_csv_response(
        [
            "timestamp",
            "coolant_temp_c",
            "oil_pressure_bar",
            "brake_pad_remaining_pct",
            "vehicle_speed_kmh",
            "engine_rpm",
            "battery_voltage_v",
            "data_origin",
        ],
        rows,
        "sensor_readings.csv",
    )


@app.get("/api/export/can-logs.csv")
async def export_can_logs_csv() -> Response:
    """Export captured VirtualBus CAN and educational OBD-II frame logs as CSV."""
    can_snap = can_network.get_snapshot()
    rows = [
        [
            f.get("timestamp"),
            f.get("can_id"),
            f.get("frame_kind"),
            f.get("parameter"),
            f.get("dlc"),
            f.get("payload_hex"),
            f.get("decoded_value"),
            f.get("status"),
        ]
        for f in can_snap.get("frames", [])
    ]
    return _make_csv_response(
        ["timestamp", "can_id", "frame_kind", "parameter", "dlc", "payload_hex", "decoded_value", "status"],
        rows,
        "can_logs.csv",
    )


@app.get("/api/export/fault-history.csv")
async def export_fault_history_csv() -> Response:
    """Export timestamped Stage 5 fault and recovery history as CSV."""
    fault_snap = fault_detector.get_snapshot()
    rows = [
        [
            h.get("id"),
            h.get("timestamp"),
            h.get("event_type"),
            h.get("parameter"),
            h.get("value"),
            h.get("severity"),
            h.get("recommended_action"),
        ]
        for h in fault_snap.get("fault_history", [])
    ]
    return _make_csv_response(
        ["id", "timestamp", "event_type", "parameter", "value", "severity", "recommended_action"],
        rows,
        "fault_history.csv",
    )


@app.websocket("/ws/telemetry")
async def telemetry_websocket(websocket: WebSocket) -> None:
    """Live WebSocket channel streaming Stages 1–9 telemetry."""
    await manager.connect(websocket)
    try:
        tbox_snap = telematics_box.get_snapshot(bus_link_active=can_network.connected)
        can_snap = can_network.get_snapshot()
        fault_snap = fault_detector.get_snapshot()
        pred_snap = predictive_analyzer.get_snapshot()
        hw_snap = virtual_hardware.compute_outputs(
            telematics_snapshot=tbox_snap,
            fault_snapshot=fault_snap,
            predictive_snapshot=pred_snap,
            can_snapshot=can_snap,
        )
        await manager.send_personal_json(websocket, build_stage1_packet(0))
        await manager.send_personal_json(websocket, build_ecu_packet(esp32_ecu.get_snapshot()))
        await manager.send_personal_json(websocket, build_can_packet(can_snap))
        await manager.send_personal_json(websocket, build_telematics_packet(tbox_snap))
        await manager.send_personal_json(websocket, build_fault_packet(fault_snap))
        await manager.send_personal_json(websocket, build_predictive_packet(pred_snap))
        await manager.send_personal_json(websocket, build_hardware_packet(hw_snap))
        await manager.send_personal_json(websocket, build_demo_packet(scenario_manager.get_snapshot()))
        while True:
            raw_message = await websocket.receive_text()
            try:
                data = json.loads(raw_message)
            except json.JSONDecodeError:
                data = {"type": "raw", "payload": raw_message}

            msg_type = data.get("type")
            if msg_type == "ping":
                await manager.send_personal_json(
                    websocket,
                    {
                        "type": "pong",
                        "client_sent_at": data.get("sent_at"),
                        "server_time": datetime.now(timezone.utc).isoformat(),
                        "stage": CURRENT_STAGE,
                    },
                )
            elif msg_type == "ecu_set_inputs":
                payload = data.get("payload") or {}
                snapshot = esp32_ecu.update_inputs(
                    coolant_adc=payload.get("coolant_adc"),
                    oil_pressure_adc=payload.get("oil_pressure_adc"),
                    brake_pad_adc=payload.get("brake_pad_adc"),
                    vehicle_speed_kmh=payload.get("vehicle_speed_kmh"),
                    engine_rpm=payload.get("engine_rpm"),
                    battery_voltage_v=payload.get("battery_voltage_v"),
                )
                await manager.broadcast_json(build_ecu_packet(snapshot))
            elif msg_type == "ecu_command":
                command = str(data.get("command", ""))
                if command in ("start", "stop", "reset"):
                    snapshot = execute_ecu_command(command)
                    await manager.broadcast_json(build_ecu_packet(snapshot))
            elif msg_type == "can_control":
                action = str(data.get("action", ""))
                if action in ("connect", "disconnect", "pause", "resume", "clear"):
                    can_snapshot = execute_can_control(action)
                    await manager.broadcast_json(build_can_packet(can_snapshot))
            elif msg_type == "can_obd_request":
                pid = data.get("pid")
                if pid in (5, 12, 13):
                    try:
                        result = can_network.send_obd_diagnostic_request(int(pid), esp32_ecu.get_snapshot())
                        await manager.broadcast_json(build_can_packet(result["can_state"]))
                    except RuntimeError as exc:
                        await manager.send_personal_json(
                            websocket,
                            {"type": "can_error", "message": str(exc)},
                        )
            elif msg_type == "telematics_control":
                action = str(data.get("action", ""))
                timeout_sec = data.get("timeout_sec")
                if action in ("connect", "disconnect", "clear", "set_timeout"):
                    try:
                        tbox_snapshot = execute_telematics_control(action, timeout_sec)
                        await manager.broadcast_json(build_telematics_packet(tbox_snapshot))
                    except ValueError as exc:
                        await manager.send_personal_json(
                            websocket,
                            {"type": "telematics_error", "message": str(exc)},
                        )
            elif msg_type == "fault_set_thresholds":
                updates = data.get("payload") or {}
                try:
                    fault_detector.set_thresholds(updates)
                    fault_snap = fault_detector.evaluate(
                        telematics_box.get_snapshot(bus_link_active=can_network.connected)
                    )
                    await manager.broadcast_json(build_fault_packet(fault_snap))
                except ValueError as exc:
                    await manager.send_personal_json(
                        websocket,
                        {"type": "fault_error", "message": str(exc)},
                    )
            elif msg_type == "fault_reset_thresholds":
                fault_detector.reset_thresholds()
                fault_snap = fault_detector.evaluate(
                    telematics_box.get_snapshot(bus_link_active=can_network.connected)
                )
                await manager.broadcast_json(build_fault_packet(fault_snap))
            elif msg_type == "fault_clear_history":
                fault_snap = fault_detector.clear_history()
                await manager.broadcast_json(build_fault_packet(fault_snap))
            elif msg_type == "predictive_set_config":
                updates = data.get("payload") or {}
                try:
                    predictive_analyzer.set_config(updates)
                    pred_snap = predictive_analyzer.ingest_and_analyze(
                        telematics_box.get_snapshot(bus_link_active=can_network.connected),
                        fault_detector.thresholds,
                    )
                    await manager.broadcast_json(build_predictive_packet(pred_snap))
                except ValueError as exc:
                    await manager.send_personal_json(
                        websocket,
                        {"type": "predictive_error", "message": str(exc)},
                    )
            elif msg_type == "predictive_reset_config":
                predictive_analyzer.reset_config()
                pred_snap = predictive_analyzer.ingest_and_analyze(
                    telematics_box.get_snapshot(bus_link_active=can_network.connected),
                    fault_detector.thresholds,
                )
                await manager.broadcast_json(build_predictive_packet(pred_snap))
            elif msg_type == "predictive_clear_buffers":
                predictive_analyzer.clear_buffers()
                pred_snap = predictive_analyzer.ingest_and_analyze(
                    telematics_box.get_snapshot(bus_link_active=can_network.connected),
                    fault_detector.thresholds,
                )
                await manager.broadcast_json(build_predictive_packet(pred_snap))
            elif msg_type == "demo_control":
                action = str(data.get("action", ""))
                scenario_id = data.get("scenario_id")
                try:
                    demo_snap = execute_demo_control(action, scenario_id)
                    await manager.broadcast_json(build_demo_packet(demo_snap))
                    await manager.broadcast_json(build_ecu_packet(esp32_ecu.get_snapshot()))
                    await manager.broadcast_json(build_can_packet(can_network.get_snapshot()))
                    await manager.broadcast_json(
                        build_telematics_packet(telematics_box.get_snapshot(bus_link_active=can_network.connected))
                    )
                    await manager.broadcast_json(build_fault_packet(fault_detector.get_snapshot()))
                    await manager.broadcast_json(build_predictive_packet(predictive_analyzer.get_snapshot()))
                except ValueError as exc:
                    await manager.send_personal_json(
                        websocket,
                        {"type": "demo_error", "message": str(exc)},
                    )
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception:
        manager.disconnect(websocket)
