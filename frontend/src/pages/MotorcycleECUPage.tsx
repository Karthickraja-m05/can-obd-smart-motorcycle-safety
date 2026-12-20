import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, Cpu, Play, RotateCcw, Square, Terminal } from "lucide-react";
import { RotaryPotentiometer } from "../components/RotaryPotentiometer";
import { WsConnectionState } from "../hooks/useBackendConnection";
import { ECUCommand, ECUInputsUpdate, ECUSnapshot } from "../types/telemetry";

interface MotorcycleECUPageProps {
  ecuState: ECUSnapshot | null;
  wsState: WsConnectionState;
  onUpdateInputs: (inputs: ECUInputsUpdate) => void;
  onSendCommand: (command: ECUCommand) => void;
}

export const MotorcycleECUPage: React.FC<MotorcycleECUPageProps> = ({
  ecuState,
  wsState,
  onUpdateInputs,
  onSendCommand,
}) => {
  const [autoScroll, setAutoScroll] = useState(true);
  const serialEndRef = useRef<HTMLDivElement | null>(null);

  const serialLogs = ecuState?.serial_logs ?? [];

  useEffect(() => {
    if (autoScroll && serialEndRef.current) {
      serialEndRef.current.scrollIntoView({ behavior: "smooth", block: "end" });
    }
  }, [serialLogs.length, autoScroll]);

  const coolantAdc = ecuState?.adc.coolant_adc ?? 1463;
  const oilAdc = ecuState?.adc.oil_pressure_adc ?? 2457;
  const brakeAdc = ecuState?.adc.brake_pad_adc ?? 3276;

  const coolantTemp = ecuState?.converted.coolant_temp_c ?? 85.0;
  const oilPressure = ecuState?.converted.oil_pressure_bar ?? 3.0;
  const brakePad = ecuState?.converted.brake_pad_remaining_pct ?? 80.0;

  const speedKmh = ecuState?.secondary.vehicle_speed_kmh ?? 0;
  const engineRpm = ecuState?.secondary.engine_rpm ?? 0;
  const batteryV = ecuState?.secondary.battery_voltage_v ?? 12.6;

  const engineRunning = ecuState?.engine_running ?? false;
  const statusState = ecuState?.ecu_status.state ?? "STANDBY";
  const warnings = ecuState?.ecu_status.warnings ?? [];

  const coolantColor = coolantTemp >= 115 ? "#ef4444" : coolantTemp >= 105 ? "#f59e0b" : "#06b6d4";
  const oilColor = engineRunning && oilPressure <= 0.8 ? "#ef4444" : engineRunning && oilPressure <= 1.5 ? "#f59e0b" : "#10b981";
  const brakeColor = brakePad <= 15 ? "#ef4444" : brakePad <= 30 ? "#f59e0b" : "#38bdf8";

  return (
    <div className="page-grid">
      {/* ECU Control & Status Header */}
      <section className="card">
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <Cpu size={20} className="accent-cyan" />
              <h2>ESP32 1 — Virtual Motorcycle ECU</h2>
              <span className="sim-tag">100% SIMULATED HARDWARE</span>
            </div>
            <p className="ecu-subtitle">
              12-bit ADC Sensor Simulation (0–4095) · 1 Hz Timestamped Telemetry · WebSocket Link:{" "}
              <strong>{wsState.toUpperCase()}</strong>
            </p>
          </div>

          <div className="ecu-actions">
            <button
              type="button"
              className="btn-start"
              onClick={() => onSendCommand("start")}
              disabled={engineRunning}
            >
              <Play size={15} />
              <span>Start Engine</span>
            </button>
            <button
              type="button"
              className="btn-stop"
              onClick={() => onSendCommand("stop")}
              disabled={!engineRunning}
            >
              <Square size={15} />
              <span>Stop Engine</span>
            </button>
            <button type="button" className="btn-secondary" onClick={() => onSendCommand("reset")}>
              <RotateCcw size={15} />
              <span>Reset</span>
            </button>
          </div>
        </div>

        <div className="ecu-status-strip">
          <div className="ecu-status-chip">
            <span className="label">ECU NODE</span>
            <code>{ecuState?.ecu_id ?? "ESP32-1"}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">ENGINE STATE</span>
            <span className={`badge ${engineRunning ? "badge-ok" : "badge-pending"}`}>
              {engineRunning ? "RUNNING (SIMULATED)" : "STOPPED (SIMULATED)"}
            </span>
          </div>
          <div className="ecu-status-chip">
            <span className="label">ECU STATUS</span>
            <span
              className={`badge ${
                statusState === "CRITICAL"
                  ? "badge-critical"
                  : statusState === "WARNING"
                  ? "badge-pending"
                  : "badge-ok"
              }`}
            >
              {statusState}
            </span>
          </div>
          <div className="ecu-status-chip">
            <span className="label">SAMPLE #</span>
            <code>{String(ecuState?.sample_index ?? 0).padStart(4, "0")}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">LAST TICK</span>
            <code>{ecuState?.timestamp ? new Date(ecuState.timestamp).toLocaleTimeString([], { hour12: false }) : "--"}</code>
          </div>
        </div>

        {warnings.length > 0 && (
          <div className="ecu-warnings-box">
            <AlertTriangle size={16} />
            <div>
              <strong>Active ECU Advisories (SIMULATED):</strong> {warnings.join(" · ")}
            </div>
          </div>
        )}
      </section>

      {/* Primary 3 Virtual Rotary Potentiometers & Synced Sliders */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Virtual Rotary Potentiometers &amp; 12-bit ESP32 ADC Inputs</h2>
            <p>
              Drag any rotary dial, scroll the mouse wheel, or move its synchronized slider. All sensor values are{" "}
              <strong>SIMULATED</strong>.
            </p>
          </div>
          <span className="badge badge-ok">12-BIT ADC (0–4095)</span>
        </div>

        <div className="pot-grid">
          <RotaryPotentiometer
            id="pot-coolant"
            label="Coolant Temperature"
            unit="°C"
            adcValue={coolantAdc}
            convertedValue={coolantTemp}
            minLabel="60°C"
            maxLabel="130°C"
            formulaText="Coolant = 60 + (ADC / 4095) × 70"
            accentColor={coolantColor}
            decimals={1}
            onChangeAdc={(val) => onUpdateInputs({ coolant_adc: val })}
          />

          <RotaryPotentiometer
            id="pot-oil"
            label="Engine Oil Pressure"
            unit="bar"
            adcValue={oilAdc}
            convertedValue={oilPressure}
            minLabel="0 bar"
            maxLabel="5 bar"
            formulaText="Oil pressure = (ADC / 4095) × 5"
            accentColor={oilColor}
            decimals={2}
            onChangeAdc={(val) => onUpdateInputs({ oil_pressure_adc: val })}
          />

          <RotaryPotentiometer
            id="pot-brake"
            label="Brake Pad Remaining"
            unit="%"
            adcValue={brakeAdc}
            convertedValue={brakePad}
            minLabel="0%"
            maxLabel="100%"
            formulaText="Brake remaining = (ADC / 4095) × 100"
            accentColor={brakeColor}
            decimals={1}
            onChangeAdc={(val) => onUpdateInputs({ brake_pad_adc: val })}
          />
        </div>
      </section>

      {/* Secondary Simulated Parameters + Raw ADC/Converted Table */}
      <section className="two-col-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h2>Secondary Simulated Parameters</h2>
              <p>
                Vehicle dynamics &amp; electrical rail fed into ESP32 1{" "}
                {!engineRunning && "(Start engine to adjust Speed & RPM)"}
              </p>
            </div>
            <span className="sim-tag">SIMULATED</span>
          </div>

          <div className="secondary-controls">
            <div className="sec-control-item">
              <div className="sec-control-top">
                <span>Vehicle Speed (0–160 km/h) · SIMULATED</span>
                <strong>{speedKmh.toFixed(1)} km/h</strong>
              </div>
              <input
                type="range"
                min={0}
                max={160}
                step={1}
                value={speedKmh}
                disabled={!engineRunning}
                onChange={(e) => onUpdateInputs({ vehicle_speed_kmh: Number(e.target.value) })}
                className="ecu-slider"
                aria-label="Simulated Vehicle Speed"
              />
            </div>

            <div className="sec-control-item">
              <div className="sec-control-top">
                <span>Engine RPM (0–12000 RPM) · SIMULATED</span>
                <strong>{engineRpm} RPM</strong>
              </div>
              <input
                type="range"
                min={0}
                max={12000}
                step={100}
                value={engineRpm}
                disabled={!engineRunning}
                onChange={(e) => onUpdateInputs({ engine_rpm: Number(e.target.value) })}
                className="ecu-slider"
                aria-label="Simulated Engine RPM"
              />
            </div>

            <div className="sec-control-item">
              <div className="sec-control-top">
                <span>Battery Voltage (9–15 V) · SIMULATED</span>
                <strong>{batteryV.toFixed(2)} V</strong>
              </div>
              <input
                type="range"
                min={9}
                max={15}
                step={0.1}
                value={batteryV}
                onChange={(e) => onUpdateInputs({ battery_voltage_v: Number(e.target.value) })}
                className="ecu-slider"
                aria-label="Simulated Battery Voltage"
              />
            </div>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2>ECU Raw ADC &amp; Converted Readings</h2>
              <p>Live ESP32 1 channel telemetry (all values SIMULATED)</p>
            </div>
            <span className="sim-tag">SIMULATED</span>
          </div>

          <div className="spec-list">
            <div className="spec-row">
              <span>Coolant Temp (ADC CH0 · SIMULATED)</span>
              <code>
                RAW {coolantAdc} → {coolantTemp.toFixed(2)} °C
              </code>
            </div>
            <div className="spec-row">
              <span>Oil Pressure (ADC CH1 · SIMULATED)</span>
              <code>
                RAW {oilAdc} → {oilPressure.toFixed(2)} bar
              </code>
            </div>
            <div className="spec-row">
              <span>Brake Pad Remaining (ADC CH2 · SIMULATED)</span>
              <code>
                RAW {brakeAdc} → {brakePad.toFixed(2)} %
              </code>
            </div>
            <div className="spec-row">
              <span>Vehicle Speed (SIMULATED)</span>
              <code>{speedKmh.toFixed(1)} km/h</code>
            </div>
            <div className="spec-row">
              <span>Engine RPM (SIMULATED)</span>
              <code>{engineRpm} RPM</code>
            </div>
            <div className="spec-row">
              <span>Battery Voltage (SIMULATED)</span>
              <code>{batteryV.toFixed(2)} V</code>
            </div>
          </div>
        </div>
      </section>

      {/* Live ESP32 1 Serial Monitor */}
      <section className="card">
        <div className="card-header">
          <div className="serial-title-wrap">
            <Terminal size={17} className="accent-emerald" />
            <div>
              <h2>ESP32 1 Live Serial Monitor (115200 baud · SIMULATED)</h2>
              <p>Timestamped 1-second sensor readings and ECU state events streamed via WebSocket</p>
            </div>
          </div>
          <label className="serial-autoscroll">
            <input
              type="checkbox"
              checked={autoScroll}
              onChange={(e) => setAutoScroll(e.target.checked)}
            />
            <span>Auto-scroll ({serialLogs.length} lines)</span>
          </label>
        </div>

        <div className="serial-console" role="log" aria-live="polite">
          {serialLogs.length === 0 ? (
            <div className="serial-line">Waiting for ESP32-1 serial stream...</div>
          ) : (
            serialLogs.map((entry, idx) => (
              <div key={`${entry.timestamp}-${idx}`} className={`serial-line level-${entry.level.toLowerCase()}`}>
                <span className="serial-ts">
                  [{new Date(entry.timestamp).toLocaleTimeString([], { hour12: false })}]
                </span>
                <span className="serial-lvl">[{entry.level}]</span>
                <span className="serial-src">{entry.source}:</span>
                <span className="serial-msg">{entry.message}</span>
              </div>
            ))
          )}
          <div ref={serialEndRef} />
        </div>
      </section>
    </div>
  );
};
