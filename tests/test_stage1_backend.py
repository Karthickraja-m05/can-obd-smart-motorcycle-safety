"""Stage 1 verification tests for backend REST endpoints, WebSocket stream, and python-can VirtualBus."""

from __future__ import annotations

import sys
from pathlib import Path

from fastapi.testclient import TestClient

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.main import app
from simulation.can_readiness import check_virtual_bus_readiness


def test_virtual_bus_readiness() -> None:
    result = check_virtual_bus_readiness("test_stage1_channel")
    assert result["ready"] is True
    assert result["interface"] == "virtual"
    assert result["loopback_verified"] is True


def test_health_and_overview_endpoints() -> None:
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        health_data = health.json()
        assert health_data["status"] == "ok"
        assert health_data["stage"] >= 1
        assert health_data["can_virtual_bus"]["ready"] is True

        overview = client.get("/api/system/overview")
        assert overview.status_code == 200
        overview_data = overview.json()
        assert overview_data["project_name"] == "Motorcycle_Telematics_Simulation"
        assert overview_data["current_stage"] >= 1
        assert overview_data["total_stages"] == 10
        assert len(overview_data["architecture_pipeline"]) == 7


def test_ping_bus_endpoint() -> None:
    with TestClient(app) as client:
        resp = client.post("/api/system/ping-bus")
        assert resp.status_code == 200
        data = resp.json()
        assert data["ready"] is True
        assert data["loopback_verified"] is True


def test_telemetry_websocket_handshake_and_ping() -> None:
    with TestClient(app) as client:
        with client.websocket_connect("/ws/telemetry") as ws:
            handshake = ws.receive_json()
            assert handshake["type"] == "stage1_heartbeat"
            assert handshake["stage"] >= 1
            assert handshake["backend_status"] == "online"
            assert handshake["virtual_bus_ready"] is True

            ws.send_json({"type": "ping", "sent_at": "2026-12-18T12:00:00Z"})
            pong = ws.receive_json()
            while pong.get("type") != "pong":
                pong = ws.receive_json()
            assert pong["type"] == "pong"
            assert pong["stage"] >= 1
