import React from "react";
import {
  Activity,
  AlertTriangle,
  Clock,
  Info,
  RotateCcw,
  Trash2,
  TrendingUp,
} from "lucide-react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { WsConnectionState } from "../hooks/useBackendConnection";
import { PredictiveConfig, PredictiveStateSnapshot } from "../types/telemetry";

interface PredictiveAnalyticsPageProps {
  predictiveState: PredictiveStateSnapshot | null;
  predictiveError: string | null;
  wsState: WsConnectionState;
  onUpdateConfig: (updates: Partial<PredictiveConfig>) => void;
  onResetConfig: () => void;
  onClearBuffers: () => void;
}

const SENSOR_KEYS = [
  "coolant_temp_c",
  "oil_pressure_bar",
  "brake_pad_remaining_pct",
  "battery_voltage_v",
];

function statusBadgeClass(status: string): string {
  if (status === "CRITICAL") return "badge-risk-red";
  if (status === "EARLY WARNING") return "badge-risk-yellow";
  if (status === "NORMAL" || status === "SUPPRESSED (ENGINE OFF)") return "badge-risk-green";
  if (status.includes("MONITORING")) return "badge-custom-can";
  return "badge-risk-gray";
}

export const PredictiveAnalyticsPage: React.FC<PredictiveAnalyticsPageProps> = ({
  predictiveState,
  predictiveError,
  wsState,
  onUpdateConfig,
  onResetConfig,
  onClearBuffers,
}) => {
  const horizon = predictiveState?.config.prediction_horizon_sec ?? 30;
  const smoothing = predictiveState?.config.smoothing_window ?? 5;
  const earlyWarnings = predictiveState?.early_warnings ?? [];
  const sensors = predictiveState?.sensors ?? {};

  return (
    <div className="page-grid">
      {/* Non-ML Trend Estimator Disclaimer */}
      <section className="card can-disclaimer-card">
        <div className="can-disclaimer-row">
          <Info size={18} className="accent-cyan" />
          <div>
            <strong>Predictive Trend Analysis (Stage 6):</strong>{" "}
            {predictiveState?.algorithm_disclaimer ??
              "Deterministic moving-average and linear-regression trend estimator for simulation only — NOT a trained machine learning model or validated real-world failure predictor."}{" "}
            Requires at least <strong>{predictiveState?.min_samples_required ?? 10}</strong> valid CAN samples per
            sensor (rolling buffer capacity: <strong>{predictiveState?.buffer_capacity ?? 90}</strong> samples).
          </div>
        </div>
      </section>

      {predictiveError && (
        <div className="alert-banner error">
          <strong>Predictive Config Error:</strong> {predictiveError}
        </div>
      )}

      {/* Controls & Horizon Header */}
      <section className="card">
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <TrendingUp size={20} className="accent-cyan" />
              <h2>Moving-Average &amp; Linear-Regression Trend Monitor</h2>
              <span className={`badge ${earlyWarnings.length > 0 ? "badge-risk-yellow" : "badge-risk-green"}`}>
                {earlyWarnings.length > 0
                  ? `${earlyWarnings.length} EARLY WARNING${earlyWarnings.length > 1 ? "S" : ""}`
                  : "NO EARLY WARNINGS"}
              </span>
            </div>
            <p className="ecu-subtitle">
              Method: <code>{predictiveState?.model_type ?? "Moving Average + Linear Regression (Non-ML)"}</code> ·
              Horizon: <code>+{horizon}s</code> · Smoothing: <code>{smoothing} samples</code> · WebSocket:{" "}
              <strong>{wsState.toUpperCase()}</strong>
            </p>
          </div>

          <div className="ecu-actions">
            <label className="timeout-control">
              <Clock size={14} className="accent-muted" />
              <span>Horizon:</span>
              <select
                value={horizon}
                onChange={(e) => onUpdateConfig({ prediction_horizon_sec: Number(e.target.value) })}
                aria-label="Prediction horizon seconds"
              >
                <option value={10}>10s</option>
                <option value={20}>20s</option>
                <option value={30}>30s (default)</option>
                <option value={45}>45s</option>
                <option value={60}>60s</option>
              </select>
            </label>

            <label className="timeout-control">
              <Activity size={14} className="accent-muted" />
              <span>Smoothing:</span>
              <select
                value={smoothing}
                onChange={(e) => onUpdateConfig({ smoothing_window: Number(e.target.value) })}
                aria-label="Smoothing window samples"
              >
                <option value={1}>1 (raw)</option>
                <option value={3}>3 samples</option>
                <option value={5}>5 samples</option>
                <option value={8}>8 samples</option>
              </select>
            </label>

            <button type="button" className="btn-secondary" onClick={onResetConfig}>
              <RotateCcw size={14} />
              <span>Reset Config</span>
            </button>

            <button type="button" className="btn-secondary" onClick={onClearBuffers}>
              <Trash2 size={14} />
              <span>Clear Buffers</span>
            </button>
          </div>
        </div>

        {earlyWarnings.length > 0 && (
          <div className="ecu-warnings-box" style={{ marginTop: 14 }}>
            <AlertTriangle size={17} />
            <div>
              <strong>Active Early Warnings:</strong>{" "}
              {earlyWarnings
                .map(
                  (w) =>
                    `${w.label} (${w.parameter}: ${w.current_value} ${w.unit} → proj ${w.predicted_value} ${w.unit}, ETA ${
                      w.time_to_critical_sec !== null ? `${w.time_to_critical_sec}s` : "--"
                    })`
                )
                .join(" · ")}
            </div>
          </div>
        )}
      </section>

      {/* Per-Sensor Metrics + Historical vs Predicted Trend Graphs */}
      <section className="pred-grid">
        {SENSOR_KEYS.map((key) => {
          const s = sensors[key];
          if (!s) {
            return (
              <div key={key} className="card">
                <p className="ecu-subtitle">Waiting for CAN telemetry for {key}...</p>
              </div>
            );
          }

          const isWarn = s.early_warning || s.status === "CRITICAL";

          return (
            <div key={key} className={`card pred-card ${isWarn ? "pred-card-warn" : ""}`}>
              <div className="card-header">
                <div>
                  <div className="ecu-title-row">
                    <h2>{s.parameter}</h2>
                    {s.accelerated_brake_wear && (
                      <span className="badge badge-risk-red">ACCELERATED BRAKE WEAR</span>
                    )}
                  </div>
                  <p>
                    Buffer: <code>{s.sample_count}</code> / {s.buffer_capacity} samples (min {s.min_samples_required}) ·
                    Trend: <code>{s.trend_direction}</code>
                  </p>
                </div>
                <span className={`badge ${statusBadgeClass(s.status)}`}>{s.status}</span>
              </div>

              {/* 5 Key Predictive KPIs */}
              <div className="pred-metrics-row">
                <div className="pred-metric">
                  <span>Current Reading</span>
                  <strong>{s.current_value !== null ? `${s.current_value} ${s.unit}` : "--"}</strong>
                </div>
                <div className="pred-metric">
                  <span>Recent Average</span>
                  <strong>{s.recent_average !== null ? `${s.recent_average} ${s.unit}` : "--"}</strong>
                </div>
                <div className="pred-metric">
                  <span>Rate of Change</span>
                  <strong>
                    {s.rate_per_min !== null
                      ? `${s.rate_per_min >= 0 ? "+" : ""}${s.rate_per_min} ${s.unit}/min`
                      : "--"}
                  </strong>
                </div>
                <div className="pred-metric">
                  <span>Predicted (+{horizon}s)</span>
                  <strong>{s.predicted_value !== null ? `${s.predicted_value} ${s.unit}` : "--"}</strong>
                </div>
                <div className="pred-metric">
                  <span>Est. Time to Critical</span>
                  <strong>
                    {s.time_to_critical_sec !== null ? `${s.time_to_critical_sec} s` : "N/A"}
                  </strong>
                </div>
              </div>

              <div className="pred-reason">{s.status_reason}</div>

              {/* Visually Distinguishable Historical (Solid) vs Predicted (Dashed) Trend Graph */}
              <div className="chart-container" style={{ height: 210, marginTop: 10 }}>
                <ResponsiveContainer width="100%" height={210}>
                  <LineChart data={s.chart_series}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                    <XAxis dataKey="label" stroke="#64748b" tick={{ fontSize: 10 }} minTickGap={16} />
                    <YAxis stroke="#64748b" tick={{ fontSize: 10 }} domain={["auto", "auto"]} />
                    <Tooltip
                      contentStyle={{
                        backgroundColor: "#0f172a",
                        borderColor: "#334155",
                        borderRadius: "8px",
                        fontSize: "12px",
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: "11.5px" }} />
                    <ReferenceLine
                      y={s.critical_threshold}
                      stroke="#ef4444"
                      strokeDasharray="3 3"
                      label={{
                        value: `Critical (${s.critical_threshold}${s.unit})`,
                        fill: "#fca5a5",
                        fontSize: 10,
                        position: "insideTopLeft",
                      }}
                    />
                    <Line
                      type="monotone"
                      dataKey="historical"
                      name="Historical (CAN)"
                      stroke="#06b6d4"
                      strokeWidth={2.2}
                      dot={false}
                      connectNulls={false}
                      isAnimationActive={false}
                    />
                    <Line
                      type="monotone"
                      dataKey="predicted"
                      name={`Predicted (+${horizon}s Linear Trend)`}
                      stroke="#f59e0b"
                      strokeWidth={2.4}
                      strokeDasharray="6 4"
                      dot={{ r: 2.5 }}
                      connectNulls={false}
                      isAnimationActive={false}
                    />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>
          );
        })}
      </section>
    </div>
  );
};
