import { useCallback, useEffect, useRef, useState } from "react";
import { apiUrl, wsUrl } from "../config/api";
import {
  CANControlAction,
  CANStateSnapshot,
  DemoControlAction,
  DemoStateSnapshot,
  ECUCommand,
  ECUInputsUpdate,
  ECUSnapshot,
  FaultStateSnapshot,
  FaultThresholdsConfig,
  HardwareStateSnapshot,
  HealthResponse,
  HeartbeatSample,
  OBDPidCode,
  PredictiveConfig,
  PredictiveStateSnapshot,
  Stage1HeartbeatPacket,
  SystemOverviewResponse,
  TelematicsControlAction,
  TelematicsSnapshot,
  VirtualBusStatus,
} from "../types/telemetry";

export type WsConnectionState = "connecting" | "connected" | "disconnected";

export function useBackendConnection() {
  const [wsState, setWsState] = useState<WsConnectionState>("connecting");
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [overview, setOverview] = useState<SystemOverviewResponse | null>(null);
  const [latestPacket, setLatestPacket] = useState<Stage1HeartbeatPacket | null>(null);
  const [ecuState, setEcuState] = useState<ECUSnapshot | null>(null);
  const [canState, setCanState] = useState<CANStateSnapshot | null>(null);
  const [canError, setCanError] = useState<string | null>(null);
  const [telematicsState, setTelematicsState] = useState<TelematicsSnapshot | null>(null);
  const [faultState, setFaultState] = useState<FaultStateSnapshot | null>(null);
  const [faultError, setFaultError] = useState<string | null>(null);
  const [predictiveState, setPredictiveState] = useState<PredictiveStateSnapshot | null>(null);
  const [predictiveError, setPredictiveError] = useState<string | null>(null);
  const [hardwareState, setHardwareState] = useState<HardwareStateSnapshot | null>(null);
  const [demoState, setDemoState] = useState<DemoStateSnapshot | null>(null);
  const [samples, setSamples] = useState<HeartbeatSample[]>([]);
  const [lastRttMs, setLastRttMs] = useState<number | null>(null);
  const [lastPongAt, setLastPongAt] = useState<string | null>(null);
  const [apiError, setApiError] = useState<string | null>(null);
  const [isTestingBus, setIsTestingBus] = useState(false);

  const wsRef = useRef<WebSocket | null>(null);
  const lastPacketTsRef = useRef<number | null>(null);
  const pingSentPerfRef = useRef<number | null>(null);

  const fetchInitialData = useCallback(async () => {
    try {
      const [healthRes, overviewRes, ecuRes, canRes, tboxRes, faultRes, predRes, hwRes, demoRes] = await Promise.all([
        fetch(apiUrl("/api/health")),
        fetch(apiUrl("/api/system/overview")),
        fetch(apiUrl("/api/ecu/state")),
        fetch(apiUrl("/api/can/state")),
        fetch(apiUrl("/api/telematics/state")),
        fetch(apiUrl("/api/faults/state")),
        fetch(apiUrl("/api/predictive/state")),
        fetch(apiUrl("/api/hardware/state")),
        fetch(apiUrl("/api/demo/state")),
      ]);
      if (
        !healthRes.ok ||
        !overviewRes.ok ||
        !ecuRes.ok ||
        !canRes.ok ||
        !tboxRes.ok ||
        !faultRes.ok ||
        !predRes.ok ||
        !hwRes.ok ||
        !demoRes.ok
      ) {
        throw new Error(
          `Backend returned HTTP ${healthRes.status}/${overviewRes.status}/${ecuRes.status}/${canRes.status}/${tboxRes.status}/${faultRes.status}/${predRes.status}/${hwRes.status}/${demoRes.status}`
        );
      }
      const healthJson: HealthResponse = await healthRes.json();
      const overviewJson: SystemOverviewResponse = await overviewRes.json();
      const ecuJson: ECUSnapshot = await ecuRes.json();
      const canJson: CANStateSnapshot = await canRes.json();
      const tboxJson: TelematicsSnapshot = await tboxRes.json();
      const faultJson: FaultStateSnapshot = await faultRes.json();
      const predJson: PredictiveStateSnapshot = await predRes.json();
      const hwJson: HardwareStateSnapshot = await hwRes.json();
      const demoJson: DemoStateSnapshot = await demoRes.json();
      setHealth(healthJson);
      setOverview(overviewJson);
      setEcuState(ecuJson);
      setCanState(canJson);
      setTelematicsState(tboxJson);
      setFaultState(faultJson);
      setPredictiveState(predJson);
      setHardwareState(hwJson);
      setDemoState(demoJson);
      setApiError(null);
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "Failed to reach FastAPI backend");
    }
  }, []);

  const testVirtualBus = useCallback(async (): Promise<VirtualBusStatus | null> => {
    setIsTestingBus(true);
    try {
      const res = await fetch(apiUrl("/api/system/ping-bus"), { method: "POST" });
      if (!res.ok) {
        throw new Error(`VirtualBus test failed (HTTP ${res.status})`);
      }
      const data: VirtualBusStatus = await res.json();
      setHealth((prev) => (prev ? { ...prev, can_virtual_bus: data } : prev));
      setOverview((prev) => (prev ? { ...prev, can_virtual_bus: data } : prev));
      setApiError(null);
      return data;
    } catch (err) {
      setApiError(err instanceof Error ? err.message : "VirtualBus probe failed");
      return null;
    } finally {
      setIsTestingBus(false);
    }
  }, []);

  const sendWsPing = useCallback(() => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      pingSentPerfRef.current = performance.now();
      wsRef.current.send(
        JSON.stringify({
          type: "ping",
          sent_at: new Date().toISOString(),
        })
      );
    }
  }, []);

  const updateEcuInputs = useCallback(async (inputs: ECUInputsUpdate) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "ecu_set_inputs",
          payload: inputs,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/ecu/inputs"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(inputs),
      });
      if (res.ok) {
        const snapshot: ECUSnapshot = await res.json();
        setEcuState(snapshot);
      }
    } catch {
      // Handled by connection banner on reconnect
    }
  }, []);

  const sendEcuCommand = useCallback(async (command: ECUCommand) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "ecu_command",
          command,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/ecu/command"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ command }),
      });
      if (res.ok) {
        const snapshot: ECUSnapshot = await res.json();
        setEcuState(snapshot);
      }
    } catch {
      // Handled by connection banner on reconnect
    }
  }, []);

  const sendCanControl = useCallback(async (action: CANControlAction) => {
    setCanError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "can_control",
          action,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/can/control"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action }),
      });
      if (res.ok) {
        const snapshot: CANStateSnapshot = await res.json();
        setCanState(snapshot);
      }
    } catch {
      setCanError("Failed to send CAN control action");
    }
  }, []);

  const sendObdRequest = useCallback(async (pid: OBDPidCode) => {
    setCanError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "can_obd_request",
          pid,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/can/obd-request"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ pid }),
      });
      if (res.ok) {
        const body = await res.json();
        setCanState(body.can_state);
      } else {
        const errBody = await res.json().catch(() => ({}));
        setCanError(errBody.detail ?? `OBD-II request failed (HTTP ${res.status})`);
      }
    } catch {
      setCanError("Failed to reach OBD-II endpoint");
    }
  }, []);

  const sendTelematicsControl = useCallback(
    async (action: TelematicsControlAction, timeoutSec?: number) => {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: "telematics_control",
            action,
            timeout_sec: timeoutSec,
          })
        );
        return;
      }
      try {
        const res = await fetch(apiUrl("/api/telematics/control"), {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action, timeout_sec: timeoutSec }),
        });
        if (res.ok) {
          const snapshot: TelematicsSnapshot = await res.json();
          setTelematicsState(snapshot);
        }
      } catch {
        // Handled by connection banner on reconnect
      }
    },
    []
  );

  const updateFaultThresholds = useCallback(async (updates: Partial<FaultThresholdsConfig>) => {
    setFaultError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "fault_set_thresholds",
          payload: updates,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/faults/thresholds"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(updates),
      });
      if (res.ok) {
        setFaultState(await res.json());
      } else {
        const errBody = await res.json().catch(() => ({}));
        setFaultError(errBody.detail ?? "Invalid threshold configuration");
      }
    } catch {
      setFaultError("Failed to update thresholds");
    }
  }, []);

  const resetFaultThresholds = useCallback(async () => {
    setFaultError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "fault_reset_thresholds" }));
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/faults/thresholds"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset: true }),
      });
      if (res.ok) {
        setFaultState(await res.json());
      }
    } catch {
      setFaultError("Failed to reset thresholds");
    }
  }, []);

  const clearFaultHistory = useCallback(async () => {
    setFaultError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "fault_clear_history" }));
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/faults/clear"), { method: "POST" });
      if (res.ok) {
        setFaultState(await res.json());
      }
    } catch {
      setFaultError("Failed to clear fault history");
    }
  }, []);

  const updatePredictiveConfig = useCallback(async (updates: Partial<PredictiveConfig>) => {
    setPredictiveError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "predictive_set_config",
          payload: updates,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/predictive/config"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(updates),
      });
      if (res.ok) {
        setPredictiveState(await res.json());
      } else {
        const errBody = await res.json().catch(() => ({}));
        setPredictiveError(errBody.detail ?? "Invalid predictive config");
      }
    } catch {
      setPredictiveError("Failed to update predictive config");
    }
  }, []);

  const resetPredictiveConfig = useCallback(async () => {
    setPredictiveError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "predictive_reset_config" }));
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/predictive/config"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ reset: true }),
      });
      if (res.ok) {
        setPredictiveState(await res.json());
      }
    } catch {
      setPredictiveError("Failed to reset predictive config");
    }
  }, []);

  const clearPredictiveBuffers = useCallback(async () => {
    setPredictiveError(null);
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ type: "predictive_clear_buffers" }));
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/predictive/clear"), { method: "POST" });
      if (res.ok) {
        setPredictiveState(await res.json());
      }
    } catch {
      setPredictiveError("Failed to clear predictive buffers");
    }
  }, []);

  const sendDemoControl = useCallback(async (action: DemoControlAction, scenarioId?: string) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "demo_control",
          action,
          scenario_id: scenarioId,
        })
      );
      return;
    }
    try {
      const res = await fetch(apiUrl("/api/demo/control"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, scenario_id: scenarioId }),
      });
      if (res.ok) {
        setDemoState(await res.json());
      }
    } catch {
      // Handled on reconnect
    }
  }, []);

  useEffect(() => {
    fetchInitialData();
  }, [fetchInitialData]);

  useEffect(() => {
    let reconnectTimer: number | undefined;
    let disposed = false;

    const connect = () => {
      if (disposed) return;
      setWsState("connecting");
      const ws = new WebSocket(wsUrl("/ws/telemetry"));
      wsRef.current = ws;

      ws.onopen = () => {
        if (disposed) return;
        setWsState("connected");
        pingSentPerfRef.current = performance.now();
        ws.send(JSON.stringify({ type: "ping", sent_at: new Date().toISOString() }));
      };

      ws.onmessage = (event) => {
        if (disposed) return;
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === "stage1_heartbeat") {
            const packet = msg as Stage1HeartbeatPacket;
            setLatestPacket(packet);

            const now = performance.now();
            const intervalMs =
              lastPacketTsRef.current !== null ? Math.round(now - lastPacketTsRef.current) : 1000;
            lastPacketTsRef.current = now;

            const timeLabel = new Date().toLocaleTimeString([], {
              hour12: false,
              hour: "2-digit",
              minute: "2-digit",
              second: "2-digit",
            });

            setSamples((prev) => [
              ...prev.slice(-23),
              {
                seq: packet.sequence,
                timeLabel,
                intervalMs: Math.min(intervalMs, 2500),
                uptimeSec: packet.uptime_sec,
              },
            ]);
          } else if (msg.type === "ecu_telemetry" && msg.data) {
            setEcuState(msg.data as ECUSnapshot);
          } else if (msg.type === "can_telemetry" && msg.data) {
            setCanState(msg.data as CANStateSnapshot);
          } else if (msg.type === "telematics_telemetry" && msg.data) {
            setTelematicsState(msg.data as TelematicsSnapshot);
          } else if (msg.type === "fault_telemetry" && msg.data) {
            setFaultState(msg.data as FaultStateSnapshot);
          } else if (msg.type === "predictive_telemetry" && msg.data) {
            setPredictiveState(msg.data as PredictiveStateSnapshot);
          } else if (msg.type === "hardware_telemetry" && msg.data) {
            setHardwareState(msg.data as HardwareStateSnapshot);
          } else if (msg.type === "demo_telemetry" && msg.data) {
            setDemoState(msg.data as DemoStateSnapshot);
          } else if (msg.type === "predictive_error") {
            setPredictiveError(msg.message ?? "Predictive config error");
          } else if (msg.type === "fault_error") {
            setFaultError(msg.message ?? "Fault threshold error");
          } else if (msg.type === "can_error") {
            setCanError(msg.message ?? "Virtual CAN Bus error");
          } else if (msg.type === "pong") {
            if (pingSentPerfRef.current !== null) {
              setLastRttMs(Math.max(0.1, Number((performance.now() - pingSentPerfRef.current).toFixed(2))));
              pingSentPerfRef.current = null;
            }
            setLastPongAt(msg.server_time ?? new Date().toISOString());
          }
        } catch {
          // Ignore malformed frame
        }
      };

      ws.onclose = () => {
        if (disposed) return;
        setWsState("disconnected");
        wsRef.current = null;
        reconnectTimer = window.setTimeout(connect, 2000);
      };

      ws.onerror = () => {
        ws.close();
      };
    };

    connect();

    return () => {
      disposed = true;
      if (reconnectTimer !== undefined) {
        window.clearTimeout(reconnectTimer);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, []);

  return {
    wsState,
    health,
    overview,
    latestPacket,
    ecuState,
    canState,
    canError,
    telematicsState,
    faultState,
    faultError,
    predictiveState,
    predictiveError,
    hardwareState,
    demoState,
    samples,
    lastRttMs,
    lastPongAt,
    apiError,
    isTestingBus,
    fetchInitialData,
    testVirtualBus,
    sendWsPing,
    updateEcuInputs,
    sendEcuCommand,
    sendCanControl,
    sendObdRequest,
    sendTelematicsControl,
    updateFaultThresholds,
    resetFaultThresholds,
    clearFaultHistory,
    updatePredictiveConfig,
    resetPredictiveConfig,
    clearPredictiveBuffers,
    sendDemoControl,
  };
}
