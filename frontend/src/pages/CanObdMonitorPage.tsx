import React from "react";
import {
  Download,
  Info,
  Pause,
  Play,
  Plug,
  Send,
  TerminalSquare,
  Trash2,
  Unplug,
} from "lucide-react";
import { WsConnectionState } from "../hooks/useBackendConnection";
import { apiUrl } from "../config/api";
import { CANControlAction, CANStateSnapshot, OBDPidCode } from "../types/telemetry";

interface CanObdMonitorPageProps {
  canState: CANStateSnapshot | null;
  canError: string | null;
  wsState: WsConnectionState;
  onCanControl: (action: CANControlAction) => void;
  onSendObdRequest: (pid: OBDPidCode) => void;
}

const CUSTOM_ID_ORDER = ["0x101", "0x102", "0x103", "0x104", "0x105", "0x106"];

const OBD_DEMO_PIDS: Array<{
  pid: OBDPidCode;
  pidHex: string;
  label: string;
  reqHex: string;
  formula: string;
}> = [
  {
    pid: 5,
    pidHex: "0x05",
    label: "Coolant Temperature",
    reqHex: "02 01 05 00 00 00 00 00",
    formula: "A - 40 (°C)",
  },
  {
    pid: 12,
    pidHex: "0x0C",
    label: "Engine RPM",
    reqHex: "02 01 0C 00 00 00 00 00",
    formula: "((A × 256) + B) / 4",
  },
  {
    pid: 13,
    pidHex: "0x0D",
    label: "Vehicle Speed",
    reqHex: "02 01 0D 00 00 00 00 00",
    formula: "A (km/h)",
  },
];

export const CanObdMonitorPage: React.FC<CanObdMonitorPageProps> = ({
  canState,
  canError,
  wsState,
  onCanControl,
  onSendObdRequest,
}) => {
  const connected = canState?.connected ?? false;
  const paused = canState?.paused ?? false;
  const counters = canState?.counters ?? {
    tx_frames: 0,
    rx_frames: 0,
    custom_frames: 0,
    obd_frames: 0,
    errors: 0,
  };
  const frames = canState?.frames ?? [];
  const latestCustom = canState?.latest_custom_decoded ?? {};
  const lastObd = canState?.last_obd_exchange ?? null;

  return (
    <div className="page-grid">
      {/* Scope & Disclaimer Banner */}
      <section className="card can-disclaimer-card">
        <div className="can-disclaimer-row">
          <Info size={18} className="accent-cyan" />
          <div>
            <strong>Software-Emulated CAN Network (`python-can` VirtualBus):</strong>{" "}
            Transmitting ECU node and receiving Monitor/Diagnostic node share in-process virtual channel{" "}
            <code>{canState?.channel ?? "motorcycle_can_bus"}</code>. Custom 11-bit demonstration IDs (
            <code>0x101–0x106</code>, big-endian <code>uint16</code>, <code>DLC=2</code>) are strictly separated
            from educational SAE J1979 Mode 01 OBD-II requests (<code>0x7DF → 0x7E8</code>, <code>DLC=8</code>).{" "}
            <em>
              Does not claim universal motorcycle OBD compatibility or simulate electrical CAN bus signaling.
            </em>
          </div>
        </div>
      </section>

      {canError && (
        <div className="alert-banner error">
          <strong>CAN Bus Notice:</strong> {canError}
        </div>
      )}

      {/* CAN Connection, Stream Controls & Frame Counters */}
      <section className="card">
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <TerminalSquare size={20} className="accent-cyan" />
              <h2>Virtual CAN-OBD Bus Monitor</h2>
              <span className={`badge ${connected ? "badge-ok" : "badge-critical"}`}>
                {connected ? "VIRTUALBUS CONNECTED" : "VIRTUALBUS DISCONNECTED"}
              </span>
              <span className={`badge ${paused ? "badge-pending" : "badge-ok"}`}>
                {paused ? "PAUSED" : "LIVE 1 Hz"}
              </span>
            </div>
            <p className="ecu-subtitle">
              Interface: <code>{canState?.interface ?? "virtual"}</code> · Channel:{" "}
              <code>{canState?.channel ?? "motorcycle_can_bus"}</code> · python-can{" "}
              <code>v{canState?.python_can_version ?? "--"}</code> · WebSocket: <strong>{wsState.toUpperCase()}</strong>
            </p>
          </div>

          <div className="ecu-actions">
            {connected ? (
              <button type="button" className="btn-stop" onClick={() => onCanControl("disconnect")}>
                <Unplug size={15} />
                <span>Disconnect CAN</span>
              </button>
            ) : (
              <button type="button" className="btn-start" onClick={() => onCanControl("connect")}>
                <Plug size={15} />
                <span>Connect CAN</span>
              </button>
            )}

            {paused ? (
              <button
                type="button"
                className="btn-primary"
                onClick={() => onCanControl("resume")}
                disabled={!connected}
              >
                <Play size={15} />
                <span>Resume</span>
              </button>
            ) : (
              <button
                type="button"
                className="btn-secondary"
                onClick={() => onCanControl("pause")}
                disabled={!connected}
              >
                <Pause size={15} />
                <span>Pause</span>
              </button>
            )}

            <button type="button" className="btn-secondary" onClick={() => onCanControl("clear")}>
              <Trash2 size={15} />
              <span>Clear Log</span>
            </button>

            <a className="btn-secondary" href={apiUrl("/api/export/can-logs.csv")} download="can_logs.csv">
              <Download size={15} />
              <span>Export CSV</span>
            </a>
          </div>
        </div>

        <div className="can-counters-grid">
          <div className="ecu-status-chip">
            <span className="label">TOTAL TX FRAMES</span>
            <code>{counters.tx_frames}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">TOTAL RX FRAMES</span>
            <code>{counters.rx_frames}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">CUSTOM SIM (0x101–0x106)</span>
            <code>{counters.custom_frames}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">STD OBD-II (0x7DF / 0x7E8)</span>
            <code>{counters.obd_frames}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">BUS ERRORS / DROPS</span>
            <code>{counters.errors}</code>
          </div>
        </div>
      </section>

      {/* Custom 11-bit Simulation Frames Summary (0x101-0x106) */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Custom Demonstration CAN Broadcasts (0x101 – 0x106)</h2>
            <p>
              2-byte unsigned 16-bit big-endian fixed-point payloads (×100 scaled; RPM encoded directly as integer)
            </p>
          </div>
          <span className="badge badge-custom-can">CUSTOM SIM · DLC 2</span>
        </div>

        <div className="custom-can-grid">
          {CUSTOM_ID_ORDER.map((idHex) => {
            const sig = latestCustom[idHex];
            return (
              <div key={idHex} className="custom-can-tile">
                <div className="custom-can-top">
                  <code className="can-id-code">{idHex}</code>
                  <span className="sim-tag">CUSTOM SIM</span>
                </div>
                <div className="custom-can-name">{sig?.parameter ?? "Awaiting frame..."}</div>
                <div className="custom-can-val">{sig?.display ?? "--"}</div>
                <div className="custom-can-raw">
                  Raw uint16: <code>{sig?.raw_uint16 ?? "--"}</code>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Separate Educational Standard OBD-II Mode 01 Request-Response Panel */}
      <section className="card obd-demo-card">
        <div className="card-header">
          <div>
            <h2>Educational Standard OBD-II Mode 01 Request-Response Demo</h2>
            <p>
              Separate from custom IDs above: sends functional <code>0x7DF</code> poll and receives ECU{" "}
              <code>0x7E8</code> response on VirtualBus
            </p>
          </div>
          <span className="badge badge-obd-std">STD OBD-II · 0x7DF → 0x7E8</span>
        </div>

        <div className="obd-buttons-row">
          {OBD_DEMO_PIDS.map((item) => (
            <button
              key={item.pid}
              type="button"
              className="obd-pid-btn"
              disabled={!connected}
              onClick={() => onSendObdRequest(item.pid)}
            >
              <div className="obd-pid-btn-top">
                <span className="obd-pid-code">Mode 01 · PID {item.pidHex}</span>
                <Send size={14} className="accent-amber" />
              </div>
              <div className="obd-pid-label">{item.label}</div>
              <div className="obd-pid-meta">
                Req <code>{item.reqHex}</code> · Formula: <code>{item.formula}</code>
              </div>
            </button>
          ))}
        </div>

        {lastObd ? (
          <div className="obd-exchange-box">
            <div className="obd-exchange-col">
              <span className="label">REQUEST ({lastObd.request_id})</span>
              <code>{lastObd.request_hex}</code>
            </div>
            <div className="obd-exchange-col">
              <span className="label">RESPONSE ({lastObd.response_id})</span>
              <code>{lastObd.response_hex}</code>
            </div>
            <div className="obd-exchange-col">
              <span className="label">DECODED ({lastObd.pid_hex})</span>
              <strong>{lastObd.decoded_value}</strong>
            </div>
            <div className="obd-exchange-col">
              <span className="label">SAE J1979 FORMULA</span>
              <code>{lastObd.formula}</code>
            </div>
          </div>
        ) : (
          <div className="obd-empty-hint">
            Click any Mode 01 PID above to transmit a standard <code>0x7DF</code> OBD-II request and observe the{" "}
            <code>0x7E8</code> ECU response on VirtualBus.
          </div>
        )}
      </section>

      {/* Live CAN Frame Log Table */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Live Virtual CAN Bus Frame Monitor</h2>
            <p>
              Showing most recent {frames.length} captured frames · Clearly distinguishing{" "}
              <code>CUSTOM SIM</code> vs <code>STD OBD-II</code>
            </p>
          </div>
        </div>

        <div className="can-table-wrap">
          <table className="can-table">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>CAN ID</th>
                <th>Type</th>
                <th>Parameter</th>
                <th>DLC</th>
                <th>Hex Payload</th>
                <th>Decoded Value (Simulated)</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {frames.length === 0 ? (
                <tr>
                  <td colSpan={8} className="can-table-empty">
                    No CAN frames in log. Ensure VirtualBus is connected and not paused.
                  </td>
                </tr>
              ) : (
                frames.map((frame) => (
                  <tr key={frame.id}>
                    <td className="mono">
                      {new Date(frame.timestamp).toLocaleTimeString([], { hour12: false })}
                    </td>
                    <td className="mono can-id-cell">{frame.can_id}</td>
                    <td>
                      <span
                        className={`badge ${
                          frame.frame_kind === "STANDARD_OBD_II" ? "badge-obd-std" : "badge-custom-can"
                        }`}
                      >
                        {frame.frame_kind === "STANDARD_OBD_II" ? "STD OBD-II" : "CUSTOM SIM"}
                      </span>
                    </td>
                    <td>{frame.parameter}</td>
                    <td className="mono">{frame.dlc}</td>
                    <td className="mono payload-cell">{frame.payload_hex}</td>
                    <td className="mono">{frame.decoded_value}</td>
                    <td>
                      <span
                        className={`badge ${
                          frame.status.includes("TIMEOUT") ? "badge-critical" : "badge-ok"
                        }`}
                      >
                        {frame.status}
                      </span>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
};
