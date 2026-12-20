"""
Stage 1 readiness probe for python-can VirtualBus.
Verifies that the python-can library and its virtual bus interface
can be initialized, pass a loopback frame, and shut down cleanly.
"""

from __future__ import annotations

import time
from typing import Any, Dict

import can


def check_virtual_bus_readiness(channel: str = "motorcycle_sim_stage1") -> Dict[str, Any]:
    """Probe python-can VirtualBus initialization and single-frame loopback."""
    start = time.perf_counter()
    bus_tx = None
    bus_rx = None
    try:
        bus_tx = can.interface.Bus(channel=channel, interface="virtual")
        bus_rx = can.interface.Bus(channel=channel, interface="virtual")

        test_msg = can.Message(
            arbitration_id=0x7DF,
            data=[0x02, 0x01, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00],
            is_extended_id=False,
        )
        bus_tx.send(test_msg)
        received = bus_rx.recv(timeout=0.5)
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)

        loopback_ok = (
            received is not None
            and received.arbitration_id == test_msg.arbitration_id
            and list(received.data) == list(test_msg.data)
        )
        return {
            "ready": loopback_ok,
            "interface": "virtual",
            "channel": channel,
            "python_can_version": getattr(can, "__version__", "unknown"),
            "loopback_verified": loopback_ok,
            "latency_ms": elapsed_ms,
        }
    except Exception as exc:
        elapsed_ms = round((time.perf_counter() - start) * 1000.0, 2)
        return {
            "ready": False,
            "interface": "virtual",
            "channel": channel,
            "python_can_version": getattr(can, "__version__", "unknown"),
            "loopback_verified": False,
            "latency_ms": elapsed_ms,
            "error": str(exc),
        }
    finally:
        if bus_rx is not None:
            bus_rx.shutdown()
        if bus_tx is not None:
            bus_tx.shutdown()
