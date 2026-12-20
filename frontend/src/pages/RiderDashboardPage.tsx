import React, { useState } from "react";
import {
  AlertTriangle,
  Bluetooth,
  CheckCircle2,
  ShieldAlert,
  Smartphone,
  TrendingUp,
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
  FaultStateSnapshot,
  PredictiveStateSnapshot,
  TelematicsSnapshot,
} from "../types/telemetry";

interface RiderDashboardPageProps {
  telematicsState: TelematicsSnapshot | null;
  canState: CANStateSnapshot | null;
  faultState: FaultStateSnapshot | null;
  predictiveState: PredictiveStateSnapshot | null;
  wsState: WsConnectionState;
}

function riskBadgeClass(status: string): string {
  if (status === "NORMAL") return "badge-risk-green";
  if (status === "WARNING") return "badge-risk-yellow";
  if (status === "CRITICAL") return "badge-risk-red";
  return "badge-risk-gray";
}

export const RiderDashboardPage: React.FC<RiderDashboardPageProps> = ({
  telematicsState,
  canState,
  faultState,
  predictiveState,
  wsState,
}) => {
  const [showPhonePreview, setShowPhonePreview] = useState(true);

  const readings = telematicsState?.latest_readings ?? {};
  const stale = Boolean(telematicsState?.stale_data) || Boolean(telematicsState?.can_comm_failure);
  const dataAvailable = Boolean(telematicsState?.connected) && !stale;

  const getVal = (key: string): number | null => {
    if (!dataAvailable) return null;
    const item = readings[key];
    if (!item || item.stale) return null;
    return item.value;
  };

  const speed = getVal("vehicle_speed_kmh");
  const rpm = getVal("engine_rpm");
  const coolant = getVal("coolant_temp_c");
  const oil = getVal("oil_pressure_bar");
  const brake = getVal("brake_pad_remaining_pct");
  const battery = getVal("battery_voltage_v");

  const engineStatus = !dataAvailable || rpm === null ? "DATA UNAVAILABLE" : rpm > 0 ? "RUNNING" : "STOPPED";
  const canConnStatus = canState?.connected
    ? canState.paused
      ? "PAUSED"
      : "CONNECTED"
    : "DISCONNECTED";
  const tboxStatus = telematicsState?.connection_status ?? "DISCONNECTED";
  const overallRisk = faultState?.overall_status ?? "DATA UNAVAILABLE";
  const overallColor = faultState?.overall_color ?? "gray";
  const activeAlerts = faultState?.active_alerts ?? [];
  const earlyWarnings = predictiveState?.early_warnings ?? [];
  const history = telematicsState?.history_buffer ?? [];
  const eventHistory = (faultState?.fault_history ?? []).slice(0, 12);
  const thresh = faultState?.thresholds;

  const coolantColor =
    coolant === null
      ? "#64748b"
      : coolant >= (thresh?.coolant_critical_c ?? 110)
      ? "#ef4444"
      : coolant >= (thresh?.coolant_warning_c ?? 100)
      ? "#eab308"
      : "#06b6d4";
  const oilColor =
    oil === null
      ? "#64748b"
      : engineStatus === "RUNNING" && oil < (thresh?.oil_critical_below_bar ?? 1.0)
      ? "#ef4444"
      : engineStatus === "RUNNING" && oil < (thresh?.oil_warning_below_bar ?? 1.8)
      ? "#eab308"
      : "#10b981";
  const brakeColor =
    brake === null
      ? "#64748b"
      : brake <= (thresh?.brake_critical_at_or_below_pct ?? 15)
      ? "#ef4444"
      : brake <= (thresh?.brake_warning_at_or_below_pct ?? 30)
      ? "#eab308"
      : "#38bdf8";

  const chartSpecs = [
    {
      key: "coolant_temp_c",
      title: "Coolant Temperature (°C)",
      color: "#06b6d4",
      domain: [55, 135] as [number, number],
      warn: thresh?.coolant_warning_c ?? 100,
      crit: thresh?.coolant_critical_c ?? 110,
    },
    {
      key: "oil_pressure_bar",
      title: "Engine Oil Pressure (bar)",
      color: "#10b981",
      domain: [0, 5.2] as [number, number],
      warn: thresh?.oil_warning_below_bar ?? 1.8,
      crit: thresh?.oil_critical_below_bar ?? 1.0,
    },
    {
      key: "brake_pad_remaining_pct",
      title: "Brake Pad Remaining (%)",
      color: "#38bdf8",
      domain: [0, 105] as [number, number],
      warn: thresh?.brake_warning_at_or_below_pct ?? 30,
      crit: thresh?.brake_critical_at_or_below_pct ?? 15,
    },
    {
      key: "battery_voltage_v",
      title: "Battery Voltage (V)",
      color: "#a78bfa",
      domain: [8.5, 15.5] as [number, number],
      warn: thresh?.battery_warning_below_v ?? 12.0,
      crit: thresh?.battery_critical_below_v ?? 11.0,
    },
  ];

  return (
    <div className="page-grid">
      {/* Top Status & Risk Banner */}
      <section className={`card risk-banner risk-${overallColor}`}>
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <ShieldAlert size={22} />
              <h2>Rider Telematics &amp; Safety Instrument Cluster</h2>
              <span className={`badge ${riskBadgeClass(overallRisk)}`}>{overallRisk}</span>
              <span className="sim-tag">CAN-DECODED TELEMATICS ONLY</span>
            </div>
            <p className="ecu-subtitle">
              All values come exclusively from ESP32-2 decoded CAN frames · WebSocket:{" "}
              <strong>{wsState.toUpperCase()}</strong>
            </p>
          </div>

          <div className="ecu-actions">
            <button
              type="button"
              className="btn-secondary"
              onClick={() => setShowPhonePreview((prev) => !prev)}
            >
              <Smartphone size={15} />
              <span>{showPhonePreview ? "Hide Smartphone Preview" : "Show Smartphone Preview"}</span>
            </button>
          </div>
        </div>

        <div className="can-counters-grid">
          <div className="ecu-status-chip">
            <span className="label">ENGINE STATUS</span>
            <code>{engineStatus}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">CAN CONNECTION</span>
            <code>{canConnStatus}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">TELEMATICS BOX</span>
            <code>{tboxStatus}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">VEHICLE RISK</span>
            <code>{overallRisk}</code>
          </div>
          <div className="ecu-status-chip">
            <span className="label">ACTIVE FAULTS</span>
            <code>{faultState?.active_fault_count ?? 0}</code>
          </div>
        </div>
      </section>

      {/* Main Layout: Cockpit Gauges + Optional Smartphone Companion Preview */}
      <section className={showPhonePreview ? "dashboard-split" : "page-grid"}>
        <div className="page-grid">
          {/* 6 Digital Instrument Gauges */}
          <div className="card">
            <div className="card-header">
              <div>
                <h2>Live Digital Instrument Cluster</h2>
                <p>Speedometer, Tachometer, Coolant, Oil Pressure, Brake Health &amp; Battery Rail</p>
              </div>
            </div>

            <div className="gauges-grid">
              <InstrumentGauge
                label="Digital Speedometer"
                value={speed}
                min={0}
                max={160}
                unit="km/h"
                decimals={1}
                accentColor="#06b6d4"
                subLabel="CAN 0x104"
              />
              <InstrumentGauge
                label="Engine RPM"
                value={rpm}
                min={0}
                max={12000}
                unit="RPM"
                decimals={0}
                accentColor="#38bdf8"
                subLabel="CAN 0x105"
              />
              <InstrumentGauge
                label="Coolant Temp"
                value={coolant}
                min={60}
                max={130}
                unit="°C"
                decimals={1}
                accentColor={coolantColor}
                subLabel="CAN 0x101"
              />
              <InstrumentGauge
                label="Oil Pressure"
                value={oil}
                min={0}
                max={5}
                unit="bar"
                decimals={2}
                accentColor={oilColor}
                subLabel="CAN 0x102"
              />
              <InstrumentGauge
                label="Brake Pad Health"
                value={brake}
                min={0}
                max={100}
                unit="%"
                decimals={1}
                accentColor={brakeColor}
                subLabel="CAN 0x103"
              />
              <InstrumentGauge
                label="Battery Voltage"
                value={battery}
                min={9}
                max={15}
                unit="V"
                decimals={2}
                accentColor="#a78bfa"
                subLabel="CAN 0x106"
              />
            </div>
          </div>

          {/* Predictive Early Warnings & Recommended Rider Actions */}
          <div className="two-col-grid">
            <div className="card">
              <div className="card-header">
                <div>
                  <h2>Recommended Rider Actions</h2>
                  <p>Synced with active Stage 5 fault classification</p>
                </div>
              </div>

              {activeAlerts.length === 0 ? (
                <div className="fault-empty-ok">
                  <CheckCircle2 size={18} className="accent-emerald" />
                  <span>All monitored vehicle systems nominal. Maintain safe speed for pedestrians.</span>
                </div>
              ) : (
                <div className="active-alerts-list">
                  {activeAlerts.map((a) => (
                    <div key={a.id} className={`active-alert-item border-${a.color}`}>
                      <div className="custom-can-top">
                        <strong>{a.parameter} ({a.value})</strong>
                        <span className={`badge ${riskBadgeClass(a.severity)}`}>{a.severity}</span>
                      </div>
                      <p className="alert-action-text">{a.recommended_action}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="card">
              <div className="card-header">
                <div>
                  <h2>Predictive Early Warnings ({earlyWarnings.length})</h2>
                  <p>Linear-regression trend alerts before reaching critical thresholds</p>
                </div>
                <TrendingUp size={17} className="accent-amber" />
              </div>

              {earlyWarnings.length === 0 ? (
                <div className="fault-empty-ok">
                  <CheckCircle2 size={18} className="accent-emerald" />
                  <span>No adverse sensor trends detected across rolling CAN buffers.</span>
                </div>
              ) : (
                <div className="active-alerts-list">
                  {earlyWarnings.map((ew) => (
                    <div key={ew.key} className="active-alert-item border-yellow">
                      <div className="custom-can-top">
                        <strong>{ew.label}</strong>
                        <span className="badge badge-risk-yellow">
                          ETA {ew.time_to_critical_sec !== null ? `${ew.time_to_critical_sec}s` : "--"}
                        </span>
                      </div>
                      <p className="alert-action-text">
                        {ew.parameter}: {ew.current_value} {ew.unit} → projected {ew.predicted_value} {ew.unit} (
                        {ew.rate_per_min !== null && ew.rate_per_min >= 0 ? "+" : ""}
                        {ew.rate_per_min} {ew.unit}/min)
                      </p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Mobile Smartphone Companion Preview */}
        {showPhonePreview && (
          <aside className="phone-preview-shell" aria-label="Smartphone Companion App Preview">
            <div className="phone-notch" />
            <div className="phone-header">
              <div className="phone-title">MOTO-SAFE RIDER APP</div>
              <div className="phone-ble-pill">
                <Bluetooth size={12} />
                <span>BLE (CONCEPTUAL · WS EMULATED)</span>
              </div>
            </div>

            <div className={`phone-risk-card risk-${overallColor}`}>
              <div className="phone-risk-label">VEHICLE SAFETY STATUS</div>
              <div className="phone-risk-value">{overallRisk}</div>
              <div className="phone-risk-sub">
                Engine: {engineStatus} · Faults: {faultState?.active_fault_count ?? 0}
              </div>
            </div>

            <div className="phone-metrics-grid">
              <div className="phone-metric">
                <span>SPEED</span>
                <strong>{speed !== null ? `${speed.toFixed(0)} km/h` : "--"}</strong>
              </div>
              <div className="phone-metric">
                <span>RPM</span>
                <strong>{rpm !== null ? `${rpm}` : "--"}</strong>
              </div>
              <div className="phone-metric">
                <span>COOLANT</span>
                <strong>{coolant !== null ? `${coolant.toFixed(1)} °C` : "--"}</strong>
              </div>
              <div className="phone-metric">
                <span>OIL</span>
                <strong>{oil !== null ? `${oil.toFixed(2)} bar` : "--"}</strong>
              </div>
              <div className="phone-metric">
                <span>BRAKE PAD</span>
                <strong>{brake !== null ? `${brake.toFixed(0)}%` : "--"}</strong>
              </div>
              <div className="phone-metric">
                <span>BATTERY</span>
                <strong>{battery !== null ? `${battery.toFixed(1)} V` : "--"}</strong>
              </div>
            </div>

            <div className="phone-alerts-box">
              <div className="phone-alerts-title">
                <AlertTriangle size={13} />
                <span>LIVE RIDER ALERTS</span>
              </div>
              {activeAlerts.length === 0 && earlyWarnings.length === 0 ? (
                <div className="phone-alert-ok">No active warnings. Ride safely.</div>
              ) : (
                <>
                  {activeAlerts.map((a) => (
                    <div key={a.id} className="phone-alert-line">
                      <strong>[{a.severity}]</strong> {a.parameter}: {a.recommended_action}
                    </div>
                  ))}
                  {earlyWarnings.map((ew) => (
                    <div key={ew.key} className="phone-alert-line">
                      <strong>[TREND]</strong> {ew.label} (ETA {ew.time_to_critical_sec ?? "--"}s)
                    </div>
                  ))}
                </>
              )}
            </div>

            <div className="phone-footer-note">
              Proposed Bluetooth BLE companion link is represented conceptually; current telemetry is software-emulated via WebSockets.
            </div>
          </aside>
        )}
      </section>

      {/* 4 Live Time-Series Graphs with Warning & Critical Reference Lines */}
      <section className="pred-grid">
        {chartSpecs.map((spec) => (
          <div key={spec.key} className="card">
            <div className="card-header">
              <div>
                <h2>{spec.title}</h2>
                <p>
                  Warning: <code>{spec.warn}</code> · Critical: <code>{spec.crit}</code>
                </p>
              </div>
            </div>

            <div className="chart-container" style={{ height: 200 }}>
              <ResponsiveContainer width="100%" height={200}>
                <LineChart data={history}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                  <XAxis dataKey="time_label" stroke="#64748b" tick={{ fontSize: 10 }} minTickGap={18} />
                  <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={spec.domain} />
                  <Tooltip
                    contentStyle={{
                      backgroundColor: "#0f172a",
                      borderColor: "#334155",
                      borderRadius: "8px",
                      fontSize: "12px",
                    }}
                  />
                  <ReferenceLine
                    y={spec.warn}
                    stroke="#eab308"
                    strokeDasharray="4 4"
                    label={{ value: "Warn", fill: "#fde047", fontSize: 10, position: "insideTopLeft" }}
                  />
                  <ReferenceLine
                    y={spec.crit}
                    stroke="#ef4444"
                    strokeDasharray="3 3"
                    label={{ value: "Crit", fill: "#fca5a5", fontSize: 10, position: "insideBottomLeft" }}
                  />
                  <Line
                    type="monotone"
                    dataKey={spec.key}
                    stroke={spec.color}
                    strokeWidth={2.2}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        ))}
      </section>

      {/* Live Event History */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Live Event History (Recent {eventHistory.length} Transitions)</h2>
            <p>Synchronized fault and recovery timeline from Stage 5 classifier</p>
          </div>
        </div>

        <div className="can-table-wrap">
          <table className="can-table">
            <thead>
              <tr>
                <th>Timestamp</th>
                <th>Event</th>
                <th>Parameter</th>
                <th>Value</th>
                <th>Severity</th>
                <th>Recommended Action</th>
              </tr>
            </thead>
            <tbody>
              {eventHistory.length === 0 ? (
                <tr>
                  <td colSpan={6} className="can-table-empty">
                    No fault or recovery transitions logged yet.
                  </td>
                </tr>
              ) : (
                eventHistory.map((ev) => (
                  <tr key={ev.id}>
                    <td className="mono">
                      {new Date(ev.timestamp).toLocaleTimeString([], { hour12: false })}
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          ev.event_type === "RECOVERY" ? "badge-risk-green" : "badge-risk-yellow"
                        }`}
                      >
                        {ev.event_type}
                      </span>
                    </td>
                    <td>{ev.parameter}</td>
                    <td className="mono">{ev.value}</td>
                    <td>
                      <span className={`badge ${riskBadgeClass(ev.severity)}`}>{ev.severity}</span>
                    </td>
                    <td className="history-action-cell">{ev.recommended_action}</td>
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
