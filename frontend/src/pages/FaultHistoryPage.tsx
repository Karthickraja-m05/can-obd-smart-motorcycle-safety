import React, { useEffect, useState } from "react";
import {
  AlertTriangle,
  CheckCircle2,
  Download,
  Info,
  RotateCcw,
  ShieldAlert,
  Sliders,
  Trash2,
} from "lucide-react";
import { WsConnectionState } from "../hooks/useBackendConnection";
import { apiUrl } from "../config/api";
import { FaultStateSnapshot, FaultThresholdsConfig } from "../types/telemetry";

interface FaultHistoryPageProps {
  faultState: FaultStateSnapshot | null;
  faultError: string | null;
  wsState: WsConnectionState;
  onUpdateThresholds: (updates: Partial<FaultThresholdsConfig>) => void;
  onResetThresholds: () => void;
  onClearHistory: () => void;
}

const PARAM_ORDER = [
  "coolant_temp_c",
  "oil_pressure_bar",
  "brake_pad_remaining_pct",
  "battery_voltage_v",
];

function severityBadgeClass(severity: string): string {
  if (severity === "NORMAL") return "badge-risk-green";
  if (severity === "WARNING") return "badge-risk-yellow";
  if (severity === "CRITICAL") return "badge-risk-red";
  return "badge-risk-gray";
}

export const FaultHistoryPage: React.FC<FaultHistoryPageProps> = ({
  faultState,
  faultError,
  wsState,
  onUpdateThresholds,
  onResetThresholds,
  onClearHistory,
}) => {
  const overall = faultState?.overall_status ?? "DATA UNAVAILABLE";
  const activeAlerts = faultState?.active_alerts ?? [];
  const history = faultState?.fault_history ?? [];
  const paramStatuses = faultState?.parameter_statuses ?? {};
  const thresholds = faultState?.thresholds;

  const [draft, setDraft] = useState<FaultThresholdsConfig>({
    coolant_warning_c: 100,
    coolant_critical_c: 110,
    oil_warning_below_bar: 1.8,
    oil_critical_below_bar: 1.0,
    brake_warning_at_or_below_pct: 30,
    brake_critical_at_or_below_pct: 15,
    battery_warning_below_v: 12.0,
    battery_critical_below_v: 11.0,
  });

  useEffect(() => {
    if (thresholds) {
      setDraft(thresholds);
    }
  }, [thresholds]);

  return (
    <div className="page-grid">
      {/* Illustrative Thresholds & Advisory-Only Notice */}
      <section className="card can-disclaimer-card">
        <div className="can-disclaimer-row">
          <Info size={18} className="accent-cyan" />
          <div>
            <strong>Advisory Fault Detection &amp; Safety Classification (Stage 5):</strong>{" "}
            Evaluated strictly from decoded CAN readings received by <code>ESP32-2</code> Telematics Box.{" "}
            <strong>
              All thresholds are illustrative simulation values only, not manufacturer-certified safety limits.
            </strong>{" "}
            System is monitoring-only (no automatic engine shutdown or brake control).
          </div>
        </div>
      </section>

      {faultError && (
        <div className="alert-banner error">
          <strong>Threshold Configuration Error:</strong> {faultError}
        </div>
      )}

      {/* Overall Risk Classifier Banner */}
      <section className={`card risk-banner risk-${faultState?.overall_color ?? "gray"}`}>
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <ShieldAlert size={22} />
              <h2>Overall Safety Risk Classification: {overall}</h2>
              <span className={`badge ${severityBadgeClass(overall)}`}>{overall}</span>
            </div>
            <p className="ecu-subtitle">
              Active Faults: <strong>{faultState?.active_fault_count ?? 0}</strong> · Color Code:{" "}
              <strong>{(faultState?.overall_color ?? "gray").toUpperCase()}</strong> · WebSocket:{" "}
              <strong>{wsState.toUpperCase()}</strong> · Last Evaluated:{" "}
              <code>
                {faultState?.last_evaluated_at
                  ? new Date(faultState.last_evaluated_at).toLocaleTimeString([], { hour12: false })
                  : "--"}
              </code>
            </p>
          </div>

          <div className="ecu-actions">
            <a className="btn-secondary" href={apiUrl("/api/export/fault-history.csv")} download="fault_history.csv">
              <Download size={15} />
              <span>Export CSV</span>
            </a>
            <button type="button" className="btn-secondary" onClick={onClearHistory}>
              <Trash2 size={15} />
              <span>Clear Fault History</span>
            </button>
          </div>
        </div>
      </section>

      {/* Per-Parameter Safety Classification Cards */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Parameter Fault Classification (CAN-Decoded Telemetry)</h2>
            <p>Green = Normal · Yellow = Warning · Red = Critical · Gray = Data Unavailable</p>
          </div>
          <span className="sim-tag">ILLUSTRATIVE LIMITS</span>
        </div>

        <div className="fault-param-grid">
          {PARAM_ORDER.map((key) => {
            const p = paramStatuses[key];
            const sev = p?.severity ?? "DATA UNAVAILABLE";
            return (
              <div key={key} className={`fault-param-card border-${p?.color ?? "gray"}`}>
                <div className="custom-can-top">
                  <strong>{p?.parameter ?? key}</strong>
                  <span className={`badge ${severityBadgeClass(sev)}`}>{sev}</span>
                </div>
                <div className="custom-can-val">{p?.value_display ?? "DATA UNAVAILABLE"}</div>
                {p?.suppressed && <span className="suppressed-pill">SUPPRESSED (ENGINE STOPPED)</span>}
                <div className="fault-param-action">{p?.recommended_action ?? "Awaiting CAN telemetry..."}</div>
              </div>
            );
          })}
        </div>
      </section>

      {/* Active Alerts + Configurable Thresholds */}
      <section className="two-col-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h2>Active Fault Alerts ({activeAlerts.length})</h2>
              <p>Deduplicated live alerts with recommended rider actions</p>
            </div>
          </div>

          {activeAlerts.length === 0 ? (
            <div className="fault-empty-ok">
              <CheckCircle2 size={18} className="accent-emerald" />
              <span>No active fault alerts. All monitored CAN parameters are normal.</span>
            </div>
          ) : (
            <div className="active-alerts-list">
              {activeAlerts.map((alert) => (
                <div key={alert.id} className={`active-alert-item border-${alert.color}`}>
                  <div className="custom-can-top">
                    <div className="alert-title-line">
                      <AlertTriangle size={15} />
                      <strong>{alert.parameter}</strong>
                      <code>{alert.value}</code>
                    </div>
                    <span className={`badge ${severityBadgeClass(alert.severity)}`}>{alert.severity}</span>
                  </div>
                  <p className="alert-action-text">{alert.recommended_action}</p>
                  <div className="alert-ts">
                    Detected: {new Date(alert.timestamp).toLocaleTimeString([], { hour12: false })}
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2>Configurable Illustrative Thresholds</h2>
              <p>Simulation demonstration thresholds (not OEM-certified safety limits)</p>
            </div>
            <Sliders size={17} className="accent-cyan" />
          </div>

          <div className="threshold-grid">
            <label className="threshold-field">
              <span>Coolant Warning (°C ≥)</span>
              <input
                type="number"
                step="1"
                value={draft.coolant_warning_c}
                onChange={(e) => setDraft({ ...draft, coolant_warning_c: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Coolant Critical (°C ≥)</span>
              <input
                type="number"
                step="1"
                value={draft.coolant_critical_c}
                onChange={(e) => setDraft({ ...draft, coolant_critical_c: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Oil Warning (bar &lt;)</span>
              <input
                type="number"
                step="0.1"
                value={draft.oil_warning_below_bar}
                onChange={(e) => setDraft({ ...draft, oil_warning_below_bar: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Oil Critical (bar &lt;)</span>
              <input
                type="number"
                step="0.1"
                value={draft.oil_critical_below_bar}
                onChange={(e) => setDraft({ ...draft, oil_critical_below_bar: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Brake Warning (% ≤)</span>
              <input
                type="number"
                step="1"
                value={draft.brake_warning_at_or_below_pct}
                onChange={(e) => setDraft({ ...draft, brake_warning_at_or_below_pct: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Brake Critical (% ≤)</span>
              <input
                type="number"
                step="1"
                value={draft.brake_critical_at_or_below_pct}
                onChange={(e) => setDraft({ ...draft, brake_critical_at_or_below_pct: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Battery Warning (V &lt;)</span>
              <input
                type="number"
                step="0.1"
                value={draft.battery_warning_below_v}
                onChange={(e) => setDraft({ ...draft, battery_warning_below_v: Number(e.target.value) })}
              />
            </label>
            <label className="threshold-field">
              <span>Battery Critical (V &lt;)</span>
              <input
                type="number"
                step="0.1"
                value={draft.battery_critical_below_v}
                onChange={(e) => setDraft({ ...draft, battery_critical_below_v: Number(e.target.value) })}
              />
            </label>
          </div>

          <div className="threshold-actions">
            <button type="button" className="btn-primary" onClick={() => onUpdateThresholds(draft)}>
              Apply Thresholds
            </button>
            <button type="button" className="btn-secondary" onClick={onResetThresholds}>
              <RotateCcw size={14} />
              <span>Reset Defaults</span>
            </button>
          </div>
        </div>
      </section>

      {/* Timestamped Fault & Recovery History Table */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Timestamped Fault &amp; Recovery History ({history.length} events)</h2>
            <p>Records state transitions only (duplicate repeated alerts suppressed; recoveries logged)</p>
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
                <th>Recommended Rider Action / Detail</th>
              </tr>
            </thead>
            <tbody>
              {history.length === 0 ? (
                <tr>
                  <td colSpan={6} className="can-table-empty">
                    No fault or recovery transitions recorded yet.
                  </td>
                </tr>
              ) : (
                history.map((item) => (
                  <tr key={item.id}>
                    <td className="mono">
                      {new Date(item.timestamp).toLocaleTimeString([], { hour12: false })}
                    </td>
                    <td>
                      <span
                        className={`badge ${
                          item.event_type === "RECOVERY"
                            ? "badge-risk-green"
                            : item.event_type === "DATA_UNAVAILABLE"
                            ? "badge-risk-gray"
                            : "badge-risk-yellow"
                        }`}
                      >
                        {item.event_type}
                      </span>
                    </td>
                    <td>{item.parameter}</td>
                    <td className="mono">{item.value}</td>
                    <td>
                      <span className={`badge ${severityBadgeClass(item.severity)}`}>{item.severity}</span>
                    </td>
                    <td className="history-action-cell">{item.recommended_action}</td>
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
