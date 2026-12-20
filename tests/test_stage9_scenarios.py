"""Stage 9 verification tests for all 8 automatic fault scenarios and full live demonstration."""

from __future__ import annotations

import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.can_obd import VirtualCANNetwork
from simulation.demo_scenarios import LIVE_DEMO_ID, SCENARIO_CATALOG, ScenarioManager
from simulation.esp32_ecu import VirtualMotorcycleECU
from simulation.fault_detector import FaultDetector
from simulation.predictive_analytics import PredictiveAnalyzer
from simulation.telematics_box import VirtualTelematicsBox


def run_pipeline_ticks(
    *,
    mgr: ScenarioManager,
    ecu: VirtualMotorcycleECU,
    can_net: VirtualCANNetwork,
    tbox: VirtualTelematicsBox,
    faults: FaultDetector,
    pred: PredictiveAnalyzer,
    num_ticks: int,
    fake_now: list[float],
    start_dt: datetime,
):
    last_fault = {}
    last_pred = {}
    last_demo = {}
    last_tbox = {}
    for step in range(num_ticks):
        fake_now[0] += 1.0
        mgr.step_before_tick(ecu=ecu, can_net=can_net)
        ecu_snap = ecu.tick()
        can_snap = can_net.transmit_ecu_cycle(ecu_snap)
        tbox_snap = tbox.poll(bus_link_active=can_snap["connected"])
        # Assign monotonic ISO timestamp per tick so PredictiveAnalyzer ingests distinct 1s samples cleanly
        ts = (start_dt + timedelta(seconds=int(fake_now[0]))).isoformat()
        for r in tbox_snap.get("latest_readings", {}).values():
            r["received_at"] = ts
        fault_snap = faults.evaluate(tbox_snap)
        pred_snap = pred.ingest_and_analyze(tbox_snap, faults.thresholds)
        demo_snap = mgr.observe_pipeline_outputs(fault_snapshot=fault_snap, predictive_snapshot=pred_snap)
        last_tbox = tbox_snap
        last_fault = fault_snap
        last_pred = pred_snap
        last_demo = demo_snap
    return last_tbox, last_fault, last_pred, last_demo


def test_complete_live_project_demonstration_within_70_seconds() -> None:
    channel = "test_stage9_live_demo"
    fake_now = [0.0]
    start_dt = datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)

    ecu = VirtualMotorcycleECU()
    can_net = VirtualCANNetwork(channel=channel)
    tbox = VirtualTelematicsBox(channel=channel, stale_timeout_sec=3.0, time_fn=lambda: fake_now[0])
    faults = FaultDetector()
    pred = PredictiveAnalyzer()
    mgr = ScenarioManager(time_fn=lambda: fake_now[0])

    try:
        tbox.connect()
        can_net.connect()

        mgr.start_scenario(
            LIVE_DEMO_ID,
            ecu=ecu,
            can_net=can_net,
            clear_predictive_fn=pred.clear_buffers,
            clear_faults_fn=faults.clear_history,
        )

        # Run 36 ticks (36s <= 70s limit) and capture phase transitions
        seen_statuses = set()
        saw_early_warning_before_critical = False
        final_demo = {}

        for _ in range(36):
            _, f_snap, p_snap, d_snap = run_pipeline_ticks(
                mgr=mgr,
                ecu=ecu,
                can_net=can_net,
                tbox=tbox,
                faults=faults,
                pred=pred,
                num_ticks=1,
                fake_now=fake_now,
                start_dt=start_dt,
            )
            seen_statuses.add(f_snap["overall_status"])
            if p_snap["early_warning_count"] > 0 and f_snap["overall_status"] != "CRITICAL":
                saw_early_warning_before_critical = True
            final_demo = d_snap

        assert {"NORMAL", "WARNING", "CRITICAL"} <= seen_statuses
        assert saw_early_warning_before_critical is True
        assert final_demo["elapsed_sec"] <= 70.0
        assert final_demo["status"] == "COMPLETED"
        metrics = final_demo["metrics"]
        assert metrics["prediction_time_sec"] is not None
        assert metrics["detection_time_sec"] is not None
        assert metrics["critical_crossing_time_sec"] is not None
        assert metrics["early_warning_lead_time_sec"] is not None and metrics["early_warning_lead_time_sec"] > 0
    finally:
        can_net.disconnect()
        tbox.disconnect()


def test_all_eight_scenarios_and_pause_resume_reset() -> None:
    channel = "test_stage9_all_8"
    fake_now = [100.0]
    start_dt = datetime(2026, 12, 20, 12, 0, 0, tzinfo=timezone.utc)

    ecu = VirtualMotorcycleECU()
    can_net = VirtualCANNetwork(channel=channel)
    tbox = VirtualTelematicsBox(channel=channel, stale_timeout_sec=3.0, time_fn=lambda: fake_now[0])
    faults = FaultDetector()
    pred = PredictiveAnalyzer()
    mgr = ScenarioManager(time_fn=lambda: fake_now[0])

    try:
        tbox.connect()
        can_net.connect()
        assert len(SCENARIO_CATALOG) == 8

        # 1. Normal riding
        mgr.start_scenario("normal_riding", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        _, f1, _, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=5, fake_now=fake_now, start_dt=start_dt,
        )
        assert f1["overall_status"] == "NORMAL"

        # 2. Gradual engine overheating
        mgr.start_scenario("gradual_overheating", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        _, f2, p2, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=32, fake_now=fake_now, start_dt=start_dt,
        )
        assert f2["overall_status"] == "CRITICAL"
        assert p2["sensors"]["coolant_temp_c"]["rate_per_sec"] > 0

        # 3. Gradual oil pressure reduction
        mgr.start_scenario("gradual_oil_drop", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        _, f3, _, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=30, fake_now=fake_now, start_dt=start_dt,
        )
        assert f3["overall_status"] == "CRITICAL"
        assert f3["parameter_statuses"]["oil_pressure_bar"]["severity"] == "CRITICAL"

        # 4. Accelerated brake pad wear
        mgr.start_scenario("accelerated_brake_wear", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        _, f4, p4, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=28, fake_now=fake_now, start_dt=start_dt,
        )
        assert f4["parameter_statuses"]["brake_pad_remaining_pct"]["severity"] == "CRITICAL"
        assert p4["sensors"]["brake_pad_remaining_pct"]["accelerated_brake_wear"] is True

        # 5. Multiple simultaneous mechanical faults
        mgr.start_scenario("simultaneous_faults", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        _, f5, _, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=24, fake_now=fake_now, start_dt=start_dt,
        )
        assert f5["active_fault_count"] >= 3

        # 6. CAN communication interruption -> DATA UNAVAILABLE after 3s timeout
        mgr.start_scenario("can_interruption", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        t6, f6, _, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=7, fake_now=fake_now, start_dt=start_dt,
        )
        assert t6["stale_data"] is True
        assert f6["overall_status"] == "DATA UNAVAILABLE"

        # 7. Low battery voltage (switching atomically restores CAN link)
        mgr.start_scenario("low_battery_voltage", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        _, f7, _, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=28, fake_now=fake_now, start_dt=start_dt,
        )
        assert f7["parameter_statuses"]["battery_voltage_v"]["severity"] == "CRITICAL"

        # 8. Invalid sensor or CAN frame
        mgr.start_scenario("invalid_can_frame", ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        t8, _, _, _ = run_pipeline_ticks(
            mgr=mgr, ecu=ecu, can_net=can_net, tbox=tbox, faults=faults, pred=pred,
            num_ticks=2, fake_now=fake_now, start_dt=start_dt,
        )
        assert t8["counters"]["rejected_frames"] >= 3

        # Pause, Resume, Stop, Reset
        p_snap = mgr.pause()
        assert p_snap["status"] == "PAUSED"
        r_snap = mgr.resume()
        assert r_snap["status"] == "RUNNING"
        s_snap = mgr.stop(can_net=can_net)
        assert s_snap["status"] == "IDLE"
        rst_snap = mgr.reset_all(ecu=ecu, can_net=can_net, clear_predictive_fn=pred.clear_buffers)
        assert rst_snap["status"] == "IDLE"
        assert ecu.engine_running is False
    finally:
        can_net.disconnect()
        tbox.disconnect()


def test_stage9_api_and_websocket() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/demo/state")
        assert resp.status_code == 200
        assert len(resp.json()["scenarios"]) == 8

        with client.websocket_connect("/ws/telemetry") as ws:
            seen = {ws.receive_json()["type"] for _ in range(8)}
            assert "demo_telemetry" in seen

            ws.send_json({"type": "demo_control", "action": "start_live_demo"})
            d_msg = ws.receive_json()
            while d_msg.get("type") != "demo_telemetry" or d_msg["data"]["active_scenario_id"] != LIVE_DEMO_ID:
                d_msg = ws.receive_json()
            assert d_msg["data"]["status"] == "RUNNING"

            ws.send_json({"type": "demo_control", "action": "reset"})
            d_rst = ws.receive_json()
            while d_rst.get("type") != "demo_telemetry" or d_rst["data"]["status"] != "IDLE":
                d_rst = ws.receive_json()
            assert d_rst["data"]["active_scenario_id"] is None
