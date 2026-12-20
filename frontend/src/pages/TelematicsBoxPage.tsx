import React from "react";
import {
  AlertOctagon,
  Clock,
  Download,
  Plug,
  Radio,
  ShieldCheck,
  Trash2,
  Unplug,
} from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { WsConnectionState } from "../hooks/useBackendConnection";
import { apiUrl } from "../config/api";
import { TelematicsControlAction, TelematicsSnapshot } from "../types/telemetry";

interface TelematicsBoxPageProps {
  telematicsState: TelematicsSnapshot | null;
  wsState: WsConnectionState;
  onTelematicsControl: (action: TelematicsControlAction, timeoutSec?: number) => void;
}

const READING_ORDER = [
  { key: "coolant_temp_c", fallbackName: "Coolant Temperature", canId: "0x101" },
  { key: "oil_pressure_bar", fallbackName: "Engine Oil Pressure", canId: "0x102" },
  { key: "brake_pad_remaining_pct", fallbackName: "Brake Pad Remaining", canId: "0x103" },
  { key: "vehicle_speed_kmh", fallbackName: "Vehicle Speed", canId: "0x104" },
  { key: "engine_rpm", fallbackName: "Engine RPM", canId: "0x105" },
  { key: "battery_voltage_v", fallbackName: "Battery Voltage", canId: "0x106" },
];

export const TelematicsBoxPage: React.FC<TelematicsBoxPageProps> = ({
  telematicsState,
  wsState,
  onTelematicsControl,
}) => {
  const connected = telematicsState?.connected ?? false;
  const connStatus = telematicsState?.connection_status ?? "DISCONNECTED";
  const staleData = telematicsState?.stale_data ?? false;
  const commFailure = telematicsState?.can_comm_failure ?? false;
  const staleTimeout = telematicsState?.stale_timeout_sec ?? 3.0;
  const counters = telematicsState?.counters ?? {
    frames_received: 0,
    valid_frames: 0,
    rejected_frames: 0,
  };
  const readings = telematicsState?.latest_readings ?? {};
  const history = telematicsState?.history_buffer ?? [];
  const log = telematicsState?.reception_log ?? [];

  const statusBadgeClass =
    connStatus === "ONLINE"
      ? "badge-ok"
      : connStatus === "LISTENING"
      ? "badge-custom-can"
      : connStatus === "STALE_TIMEOUT"
      ? "badge-pending"
      : "badge-critical";

  return (
    <div className="page-grid">
      {/* Architecture Origin Banner */}
      <section className="card can-disclaimer-card">
        <div className="can-disclaimer-row">
          <ShieldCheck size={18} className="accent-emerald" />
          <div>
            <strong>ESP32 2 — Virtual Motorcycle Telematics Box (CAN Receiver Only):</strong>{" "}
            All readings below are decoded <strong>exclusively</strong> from CAN frames received over{" "}
            <code>python-can</code> <code>VirtualBus</code> (<code>{telematicsState?.channel ?? "motorcycle_can_bus"}</code>).
            Unknown CAN IDs, malformed DLC lengths, and out-of-range payloads are rejected automatically.
          </div>
        </div>
      </section>

      {/* Stale Data / CAN Comm Failure Alert */}
      {(commFailure || staleData) && (
        <div className="alert-banner error">
          <AlertOctagon size={16} style={{ verticalAlign: "middle", marginRight: 8 }} />
          <strong>
            {connStatus === "DISCONNECTED"
              ? "ESP32-2 Receiver Disconnected:"
              : staleData
              ? `Missing / Stale CAN Data Detected (>${staleTimeout}s timeout):`
              : "CAN Communication Failure Detected:"}
          </strong>{" "}
          {telematicsState?.last_error ??
            "No valid CAN telemetry frames received within the configured timeout window. Check VirtualBus connection or pause state in CAN-OBD Monitor."}
        </div>
      )}

      {/* Receiver Control & Status Header */}
      <section className="card">
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <Radio size={20} className="accent-cyan" />
              <h2>ESP32 2 — Telematics Box Receiver</h2>
              <span className={`badge ${statusBadgeClass}`}>{connStatus}</span>
              <span className="sim-tag">CAN-DECODED ONLY</span>
            </div>
            <p className="ecu-subtitle">
              Device: <code>{telematicsState?.device_id ?? "ESP32-2"}</code> · Channel:{" "}
              <code>{telematicsState?.channel ?? "motorcycle_can_bus"}</code> · WebSocket:{" "}
              <strong>{wsState.toUpperCase()}</strong> · Timeout:{" "}
              <code>{staleTimeout.toFixed(1)}s</code>
            </p>
          </div>

          <div className="ecu-actions">
            <label className="timeout-control">
              <Clock size={14} className="accent-muted" />
              <span>Timeout:</span>
              <select
                value={staleTimeout}
                onChange={(e) => onTelematicsControl("set_timeout", Number(e.target.value))}
                aria-label="Stale data timeout seconds"
              >
                <option value={1}>1.0s</option>
                <option value={2}>2.0s</option>
                <option value={3}>3.0s (default)</option>
                <option value={5}>5.0s</option>
                <option value={10}>10.0s</option>
              </select>
            </label>

            {connected ? (
              <button type="button" className="btn-stop" onClick={() => onTelematicsControl("disconnect")}>
                <Unplug size={15} />
                <span>Disconnect RX</span>
              </button>
            ) : (
              <button type="button" className="btn-start" onClick={() => onTelematicsControl("connect")}>
                <Plug size={15} />
                <span>Connect RX</span>
              </button>
            )}

            <button type="button" className="btn-secondary" onClick={() => onTelematicsControl("clear")}>
              <Trash2 size={15} />
              <span>Clear Buffers</span>
            </button>

            <a className="btn-secondary" href={apiUrl("/api/export/sensors.csv")} download="sensor_readings.csv">
              <Download size={15} />
              <span>Export CSV</span>
            </a>
          </div>
        </div>

        <div className="can-counters-grid">
          <div className="ecu-status-chip">
            <span className="label">RECEIVER STATUS</span>
            <code>{connStatus}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">FRAMES RECEIVED</span>
            <code>{counters.frames_received}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">VALID FRAMES</span>
            <code className="accent-emerald">{counters.valid_frames}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">REJECTED FRAMES</span>
            <code className={counters.rejected_frames > 0 ? "accent-amber" : ""}>{counters.rejected_frames}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">LAST RECEIVED</span>
            <code>
              {telematicsState?.last_received_at
                ? `${new Date(telematicsState.last_received_at).toLocaleTimeString([], { hour12: false })} (${
                    telematicsState.last_received_age_sec ?? 0
                  }s ago)`
                : "Never"}
            </code>
          </div>
        </div>
      </section>

      {/* Latest Decoded Sensor Readings */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Latest Decoded CAN Sensor Readings (SIMULATED)</h2>
            <p>Decoded exclusively from validated 11-bit CAN frames (`0x101`–`0x106`)</p>
          </div>
          <span className={`badge ${staleData ? "badge-pending" : "badge-ok"}`}>
            {staleData ? "STALE / TIMED OUT" : "FRESH TELEMETRY"}
          </span>
        </div>

        <div className="custom-can-grid">
          {READING_ORDER.map((item) => {
            const r = readings[item.key];
            const isStale = r?.stale ?? staleData;
            return (
              <div key={item.key} className={`custom-can-tile ${isStale ? "tile-stale" : ""}`}>
                <div className="custom-can-top">
                  <code className="can-id-code">{r?.can_id ?? item.canId}</code>
                  <span className={`badge ${r ? (isStale ? "badge-pending" : "badge-ok") : "badge-pending"}`}>
                    {r ? (isStale ? "STALE" : "VALID") : "WAITING"}
                  </span>
                </div>
                <div className="custom-can-name">{r?.parameter ?? item.fallbackName}</div>
                <div className="custom-can-val">{r?.display ?? "--"}</div>
                <div className="custom-can-raw">
                  Hex: <code>{r?.payload_hex ?? "--"}</code> · Age:{" "}
                  <code>{r ? `${r.age_sec}s` : "--"}</code>
                </div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Rolling Historical Buffer Chart */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Rolling Historical Telemetry Buffer ({history.length} / 60 samples)</h2>
            <p>Live Recharts time-series decoded from VirtualBus CAN frames</p>
          </div>
        </div>

        <div className="chart-container" style={{ height: 240 }}>
          <ResponsiveContainer width="100%" height={240}>
            <LineChart data={history}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
              <XAxis dataKey="time_label" stroke="#64748b" tick={{ fontSize: 11 }} />
              <YAxis stroke="#64748b" tick={{ fontSize: 11 }} domain={[0, 160]} />
              <Tooltip
                contentStyle={{
                  backgroundColor: "#0f172a",
                  borderColor: "#334155",
                  borderRadius: "8px",
                  fontSize: "12px",
                }}
              />
              <Legend wrapperStyle={{ fontSize: "12px" }} />
              <Line
                type="monotone"
                dataKey="coolant_temp_c"
                name="Coolant (°C)"
                stroke="#06b6d4"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="vehicle_speed_kmh"
                name="Speed (km/h)"
                stroke="#10b981"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="brake_pad_remaining_pct"
                name="Brake Pad (%)"
                stroke="#f59e0b"
                strokeWidth={2}
                dot={false}
                isAnimationActive={false}
              />
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>

      {/* Live Reception Log */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>ESP32 2 Live CAN Reception &amp; Validation Log</h2>
            <p>Shows latest {log.length} accepted (`VALID`) and rejected (`REJECTED`) frames</p>
          </div>
        </div>

        <div className="can-table-wrap">
          <table className="can-table">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>CAN ID</th>
                <th>Parameter</th>
                <th>DLC</th>
                <th>Hex Payload</th>
                <th>Validation</th>
                <th>Decoded Value / Rejection Reason</th>
              </tr>
            </thead>
            <tbody>
              {log.length === 0 ? (
                <tr>
                  <td colSpan={7} className="can-table-empty">
                    No frames logged yet by ESP32-2 Telematics Box.
                  </td>
                </tr>
              ) : (
                log.map((entry) => (
                  <tr key={entry.id}>
                    <td className="mono">
                      {new Date(entry.timestamp).toLocaleTimeString([], { hour12: false })}
                    </td>
                    <td className="mono can-id-cell">{entry.can_id}</td>
                    <td>{entry.parameter}</td>
                    <td className="mono">{entry.dlc}</td>
                    <td className="mono payload-cell">{entry.payload_hex}</td>
                    <td>
                      <span className={`badge ${entry.status === "VALID" ? "badge-ok" : "badge-critical"}`}>
                        {entry.status}
                      </span>
                    </td>
                    <td className={entry.status === "REJECTED" ? "rejected-detail" : "mono"}>
                      {entry.detail}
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
