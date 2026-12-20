import React, { useEffect, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Maximize2,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  Square,
  Volume2,
  VolumeX,
} from "lucide-react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { InstrumentGauge } from "../components/InstrumentGauge";
import { WsConnectionState } from "../hooks/useBackendConnection";
import {
  CANStateSnapshot,
  DemoControlAction,
  DemoStateSnapshot,
  ECUCommand,
  ECUInputsUpdate,
  ECUSnapshot,
  FaultStateSnapshot,
  HardwareStateSnapshot,
  PredictiveStateSnapshot,
  TelematicsSnapshot,
} from "../types/telemetry";

interface DemoModePageProps {
  demoState: DemoStateSnapshot | null;
  ecuState: ECUSnapshot | null;
  canState: CANStateSnapshot | null;
  telematicsState: TelematicsSnapshot | null;
  faultState: FaultStateSnapshot | null;
  predictiveState: PredictiveStateSnapshot | null;
  hardwareState: HardwareStateSnapshot | null;
  wsState: WsConnectionState;
  onDemoControl: (action: DemoControlAction, scenarioId?: string) => void;
  onUpdateInputs: (inputs: ECUInputsUpdate) => void;
  onSendEcuCommand: (command: ECUCommand) => void;
}

export const DemoModePage: React.FC<DemoModePageProps> = ({
  demoState,
  ecuState,
  canState,
  telematicsState,
  faultState,
  predictiveState,
  hardwareState,
  wsState,
  onDemoControl,
  onUpdateInputs,
  onSendEcuCommand,
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const [isFullscreen, setIsFullscreen] = useState(false);
  const [soundEnabled, setSoundEnabled] = useState(false);
  const audioCtxRef = useRef<AudioContext | null>(null);

  useEffect(() => {
    const onFsChange = () => {
      setIsFullscreen(Boolean(document.fullscreenElement));
    };
    document.addEventListener("fullscreenchange", onFsChange);
    return () => document.removeEventListener("fullscreenchange", onFsChange);
  }, []);

  const buzzerActive = Boolean(hardwareState?.buzzer.active);
  useEffect(() => {
    if (!soundEnabled || !buzzerActive) return;
    const AudioCtx =
      window.AudioContext ||
      (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;
    if (!audioCtxRef.current) audioCtxRef.current = new AudioCtx();
    const ctx = audioCtxRef.current;
    if (ctx.state === "suspended") ctx.resume().catch(() => {});

    const chirp = () => {
      try {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "square";
        osc.frequency.setValueAtTime(2400, ctx.currentTime);
        gain.gain.setValueAtTime(0.05, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.16);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.17);
      } catch {
        // Ignore audio autoplay block
      }
    };
    chirp();
    const id = window.setInterval(chirp, 650);
    return () => window.clearInterval(id);
  }, [soundEnabled, buzzerActive]);

  const toggleFullscreen = async () => {
    if (document.fullscreenElement) {
      await document.exitFullscreen().catch(() => {});
      setIsFullscreen(false);
    } else if (containerRef.current?.requestFullscreen) {
      await containerRef.current.requestFullscreen().catch(() => setIsFullscreen((v) => !v));
    } else {
      setIsFullscreen((v) => !v);
    }
  };

  const status = demoState?.status ?? "IDLE";
  const isRunning = status === "RUNNING";
  const isPaused = status === "PAUSED";
  const scenarios = demoState?.scenarios ?? [];
  const metrics = demoState?.metrics ?? {
    detection_time_sec: null,
    prediction_time_sec: null,
    critical_crossing_time_sec: null,
    early_warning_lead_time_sec: null,
  };

  const readings = telematicsState?.latest_readings ?? {};
  const dataHealthy =
    Boolean(telematicsState?.connected) &&
    !telematicsState?.stale_data &&
    !telematicsState?.can_comm_failure;
  const valOf = (key: string) => (dataHealthy && readings[key] && !readings[key].stale ? readings[key].value : null);

  const coolantTrend = predictiveState?.sensors.coolant_temp_c;
  const activeAlerts = faultState?.active_alerts ?? [];
  const earlyWarnings = predictiveState?.early_warnings ?? [];
  const recentFrames = (canState?.frames ?? []).slice(0, 6);
  const oledLines = hardwareState?.oled.lines ?? ["MOTO-TBOX", "Awaiting CAN..."];
  const greenOn = Boolean(hardwareState?.leds.green.on);
  const yellowOn = Boolean(hardwareState?.leds.yellow.on);
  const redOn = Boolean(hardwareState?.leds.red.on);
  const canActive = Boolean(hardwareState?.can_bus_active);

  return (
    <div ref={containerRef} className={`page-grid presentation-root ${isFullscreen ? "presentation-fs" : ""}`}>
      {/* Hero Launch & Presentation Control Bar */}
      <section className="card demo-hero-card">
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <h2>Full-Screen Presentation &amp; Automated Fault Scenarios</h2>
              <span className={`badge ${isRunning ? "badge-ok" : isPaused ? "badge-pending" : "badge-custom-can"}`}>
                {status} ({demoState?.elapsed_sec ?? 0}s)
              </span>
            </div>
            <p className="ecu-subtitle">
              All scenarios inject inputs strictly at the Virtual Sensor / CAN layer and propagate through ESP32-1 →
              VirtualBus → ESP32-2 → Faults → Predictive → HMI · WS: <strong>{wsState.toUpperCase()}</strong>
            </p>
          </div>

          <div className="ecu-actions">
            <button
              type="button"
              className="btn-hero-demo"
              onClick={() => onDemoControl("start_live_demo")}
            >
              <Play size={16} />
              <span>START LIVE PROJECT DEMONSTRATION</span>
            </button>

            {isPaused ? (
              <button type="button" className="btn-primary" onClick={() => onDemoControl("resume")}>
                <Play size={14} />
                <span>Resume</span>
              </button>
            ) : (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => onDemoControl("pause")}
                disabled={!isRunning}
              >
                <Pause size={14} />
                <span>Pause</span>
              </button>
            )}

            <button
              type="button"
              className="btn-stop"
              onClick={() => onDemoControl("stop")}
              disabled={status === "IDLE"}
            >
              <Square size={14} />
              <span>Stop</span>
            </button>

            <button type="button" className="btn-secondary" onClick={() => onDemoControl("reset")}>
              <RotateCcw size={14} />
              <span>Reset</span>
            </button>

            <button
              type="button"
              className={soundEnabled ? "btn-start" : "btn-secondary"}
              onClick={() => setSoundEnabled((s) => !s)}
            >
              {soundEnabled ? <Volume2 size={14} /> : <VolumeX size={14} />}
              <span>{soundEnabled ? "Sound On" : "Sound Off"}</span>
            </button>

            <button type="button" className="btn-secondary" onClick={toggleFullscreen}>
              {isFullscreen ? <Minimize2 size={14} /> : <Maximize2 size={14} />}
              <span>{isFullscreen ? "Exit Fullscreen" : "Fullscreen"}</span>
            </button>
          </div>
        </div>

        {/* Phase Explanation + Recorded Lead-Time Metrics */}
        <div className="demo-phase-banner">
          <div>
            <div className="demo-phase-title">{demoState?.phase_title ?? "Standby"}</div>
            <div className="demo-phase-desc">{demoState?.phase_explanation}</div>
          </div>
          <div className="demo-metrics-strip">
            <div className="demo-metric-pill">
              <span>PREDICTION TIME</span>
              <code>{metrics.prediction_time_sec !== null ? `${metrics.prediction_time_sec}s` : "--"}</code>
            </div>
            <div className="demo-metric-pill">
              <span>DETECTION TIME</span>
              <code>{metrics.detection_time_sec !== null ? `${metrics.detection_time_sec}s` : "--"}</code>
            </div>
            <div className="demo-metric-pill">
              <span>CRITICAL CROSSING</span>
              <code>
                {metrics.critical_crossing_time_sec !== null ? `${metrics.critical_crossing_time_sec}s` : "--"}
              </code>
            </div>
            <div className="demo-metric-pill highlight">
              <span>EARLY-WARNING LEAD TIME</span>
              <code>
                {metrics.early_warning_lead_time_sec !== null ? `${metrics.early_warning_lead_time_sec}s` : "--"}
              </code>
            </div>
          </div>
        </div>
      </section>

      {/* 8 Selectable Simulation Scenarios */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Selectable Fault &amp; Safety Scenarios (8 Scenarios)</h2>
            <p>Clicking any scenario replaces any active timer cleanly and drives the real pipeline</p>
          </div>
        </div>
        <div className="scenario-grid">
          {scenarios.map((sc) => {
            const active = demoState?.active_scenario_id === sc.id;
            return (
              <button
                key={sc.id}
                type="button"
                onClick={() => onDemoControl("start_scenario", sc.id)}
                className={`scenario-card ${active ? "active" : ""}`}
              >
                <div className="scenario-name">{sc.name}</div>
                <div className="scenario-desc">{sc.description}</div>
              </button>
            );
          })}
        </div>
      </section>

      {/* Animated Architecture Strip */}
      <section className="card">
        <div className="demo-arch-strip">
          {[
            { label: "Virtual Sensors", val: `ADC ${ecuState?.adc.coolant_adc ?? "--"}` },
            { label: "ESP32-1 ECU", val: ecuState?.engine_running ? "RUNNING" : "STOPPED" },
            { label: "CAN VirtualBus", val: canActive ? `TX ${canState?.counters.tx_frames ?? 0}` : "PAUSED" },
            { label: "ESP32-2 T-Box", val: telematicsState?.connection_status ?? "--" },
            { label: "Fault Classifier", val: faultState?.overall_status ?? "--" },
            { label: "Predictive Trend", val: `${predictiveState?.early_warning_count ?? 0} Early` },
            { label: "OLED / LED / Buzzer", val: buzzerActive ? "ALERT PULSE" : "READY" },
          ].map((node, idx, arr) => (
            <React.Fragment key={node.label}>
              <div className={`demo-arch-node ${canActive ? "pulse-border" : ""}`}>
                <span>{node.label}</span>
                <code>{node.val}</code>
              </div>
              {idx < arr.length - 1 && <ArrowRight size={15} className="accent-cyan" />}
            </React.Fragment>
          ))}
        </div>
      </section>

      {/* Presentation Cockpit Grid: Sensor Controls + Gauges + OLED/LED/Buzzer + Alerts */}
      <section className="demo-cockpit-grid">
        {/* Interactive Motorcycle Sensor Controls */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3>Interactive Sensor Controls</h3>
              <p>Manual ESP32-1 virtual sensor overrides</p>
            </div>
            <div className="ecu-actions">
              <button
                type="button"
                className="btn-start"
                onClick={() => onSendEcuCommand("start")}
                disabled={ecuState?.engine_running}
              >
                Start
              </button>
              <button
                type="button"
                className="btn-stop"
                onClick={() => onSendEcuCommand("stop")}
                disabled={!ecuState?.engine_running}
              >
                Stop
              </button>
            </div>
          </div>

          <div className="secondary-controls">
            <div className="sec-control-item">
              <div className="sec-control-top">
                <span>Coolant Temp (ADC {ecuState?.adc.coolant_adc ?? 1463})</span>
                <strong>{ecuState?.converted.coolant_temp_c.toFixed(1) ?? "85.0"} °C</strong>
              </div>
              <input
                type="range"
                min={0}
                max={4095}
                value={ecuState?.adc.coolant_adc ?? 1463}
                onChange={(e) => onUpdateInputs({ coolant_adc: Number(e.target.value) })}
                className="ecu-slider"
              />
            </div>

            <div className="sec-control-item">
              <div className="sec-control-top">
                <span>Oil Pressure (ADC {ecuState?.adc.oil_pressure_adc ?? 2457})</span>
                <strong>{ecuState?.converted.oil_pressure_bar.toFixed(2) ?? "3.00"} bar</strong>
              </div>
              <input
                type="range"
                min={0}
                max={4095}
                value={ecuState?.adc.oil_pressure_adc ?? 2457}
                onChange={(e) => onUpdateInputs({ oil_pressure_adc: Number(e.target.value) })}
                className="ecu-slider"
              />
            </div>

            <div className="sec-control-item">
              <div className="sec-control-top">
                <span>Brake Pad (ADC {ecuState?.adc.brake_pad_adc ?? 3276})</span>
                <strong>{ecuState?.converted.brake_pad_remaining_pct.toFixed(1) ?? "80.0"} %</strong>
              </div>
              <input
                type="range"
                min={0}
                max={4095}
                value={ecuState?.adc.brake_pad_adc ?? 3276}
                onChange={(e) => onUpdateInputs({ brake_pad_adc: Number(e.target.value) })}
                className="ecu-slider"
              />
            </div>
          </div>
        </div>

        {/* Live Sensor Gauges */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3>Live CAN-Decoded Gauges</h3>
              <p>From ESP32-2 Telematics Receiver</p>
            </div>
          </div>
          <div className="demo-mini-gauges">
            <InstrumentGauge label="Speed" value={valOf("vehicle_speed_kmh")} min={0} max={160} unit="km/h" decimals={0} accentColor="#06b6d4" />
            <InstrumentGauge label="RPM" value={valOf("engine_rpm")} min={0} max={12000} unit="RPM" decimals={0} accentColor="#38bdf8" />
            <InstrumentGauge label="Coolant" value={valOf("coolant_temp_c")} min={60} max={130} unit="°C" decimals={1} accentColor="#f59e0b" />
            <InstrumentGauge label="Oil" value={valOf("oil_pressure_bar")} min={0} max={5} unit="bar" decimals={2} accentColor="#10b981" />
            <InstrumentGauge label="Brake" value={valOf("brake_pad_remaining_pct")} min={0} max={100} unit="%" decimals={0} accentColor="#38bdf8" />
            <InstrumentGauge label="Battery" value={valOf("battery_voltage_v")} min={9} max={15} unit="V" decimals={1} accentColor="#a78bfa" />
          </div>
        </div>

        {/* Virtual OLED + LEDs + Buzzer + Rider Alerts */}
        <div className="card">
          <div className="card-header">
            <div>
              <h3>Virtual OLED, LEDs, Buzzer &amp; Rider Alerts</h3>
              <p>Synchronized ESP32-2 HMI outputs</p>
            </div>
          </div>

          <div className="demo-oled-led-row">
            <div className="demo-oled-box">
              {oledLines.map((line, i) => (
                <div key={i} className="demo-oled-line">
                  {line}
                </div>
              ))}
            </div>
            <div className="demo-led-col">
              <div className={`led-pill ${greenOn ? "on-green" : ""}`}>GREEN (G25)</div>
              <div className={`led-pill ${yellowOn ? "on-yellow" : ""}`}>YELLOW (G26)</div>
              <div className={`led-pill ${redOn ? "on-red" : ""}`}>RED (G27)</div>
              <div className={`led-pill ${buzzerActive ? "on-red" : ""}`}>
                BUZZER (G33) {buzzerActive ? "ON" : "OFF"}
              </div>
            </div>
          </div>

          <div className="demo-alerts-stack">
            {activeAlerts.length === 0 && earlyWarnings.length === 0 ? (
              <div className="fault-empty-ok">
                <CheckCircle2 size={16} className="accent-emerald" />
                <span>All monitored systems normal.</span>
              </div>
            ) : (
              <>
                {activeAlerts.map((a) => (
                  <div key={a.id} className="demo-alert-chip">
                    <AlertTriangle size={14} />
                    <span>
                      <strong>[{a.severity}]</strong> {a.parameter} ({a.value}) — {a.recommended_action}
                    </span>
                  </div>
                ))}
                {earlyWarnings.map((ew) => (
                  <div key={ew.key} className="demo-alert-chip early">
                    <AlertTriangle size={14} />
                    <span>
                      <strong>[EARLY WARNING]</strong> {ew.label}: {ew.current_value} {ew.unit} → proj{" "}
                      {ew.predicted_value} {ew.unit} (ETA {ew.time_to_critical_sec ?? "--"}s)
                    </span>
                  </div>
                ))}
              </>
            )}
          </div>
        </div>
      </section>

      {/* Bottom Row: Predictive Trend Graph + Live CAN Frames & Telematics Receiver */}
      <section className="two-col-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h3>Predictive Trend Graph (Coolant Temperature)</h3>
              <p>
                Status: <code>{coolantTrend?.status ?? "WAITING"}</code> · ETA Critical:{" "}
                <code>
                  {coolantTrend?.time_to_critical_sec !== null && coolantTrend?.time_to_critical_sec !== undefined
                    ? `${coolantTrend.time_to_critical_sec}s`
                    : "N/A"}
                </code>
              </p>
            </div>
          </div>
          <div className="chart-container" style={{ height: 210 }}>
            <ResponsiveContainer width="100%" height={210}>
              <LineChart data={coolantTrend?.chart_series ?? []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="label" stroke="#64748b" tick={{ fontSize: 10 }} minTickGap={16} />
                <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={[60, 135]} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <ReferenceLine y={110} stroke="#ef4444" strokeDasharray="3 3" />
                <Line
                  type="monotone"
                  dataKey="historical"
                  name="Historical"
                  stroke="#06b6d4"
                  strokeWidth={2}
                  dot={false}
                  isAnimationActive={false}
                />
                <Line
                  type="monotone"
                  dataKey="predicted"
                  name="Predicted"
                  stroke="#f59e0b"
                  strokeWidth={2.2}
                  strokeDasharray="6 4"
                  dot={false}
                  isAnimationActive={false}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h3>Live CAN Transmission &amp; ESP32-2 Receiver</h3>
              <p>
                CAN TX: <code>{canState?.counters.tx_frames ?? 0}</code> · ESP32-2 Valid:{" "}
                <code>{telematicsState?.counters.valid_frames ?? 0}</code> · Rejected:{" "}
                <code>{telematicsState?.counters.rejected_frames ?? 0}</code> · Status:{" "}
                <code>{telematicsState?.connection_status ?? "--"}</code>
              </p>
            </div>
          </div>
          <div className="can-table-wrap" style={{ maxHeight: 210 }}>
            <table className="can-table">
              <thead>
                <tr>
                  <th>CAN ID</th>
                  <th>Parameter</th>
                  <th>Hex</th>
                  <th>Decoded</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recentFrames.map((f) => (
                  <tr key={f.id}>
                    <td className="mono can-id-cell">{f.can_id}</td>
                    <td>{f.parameter}</td>
                    <td className="mono">{f.payload_hex}</td>
                    <td className="mono">{f.decoded_value}</td>
                    <td>
                      <span className="badge badge-ok">{f.status}</span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </section>
    </div>
  );
};
