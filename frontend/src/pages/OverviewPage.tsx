import React from "react";
import { CheckCircle2, Clock, Cpu, Download, Radio, Server, ShieldCheck } from "lucide-react";
import { apiUrl } from "../config/api";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { STAGE_ROADMAP } from "../data/navigation";
import { WsConnectionState } from "../hooks/useBackendConnection";
import {
  HealthResponse,
  HeartbeatSample,
  Stage1HeartbeatPacket,
  SystemOverviewResponse,
  VirtualBusStatus,
} from "../types/telemetry";

interface OverviewPageProps {
  wsState: WsConnectionState;
  health: HealthResponse | null;
  overview: SystemOverviewResponse | null;
  latestPacket: Stage1HeartbeatPacket | null;
  samples: HeartbeatSample[];
  lastRttMs: number | null;
  lastPongAt: string | null;
  apiError: string | null;
  isTestingBus: boolean;
  onTestBus: () => Promise<VirtualBusStatus | null>;
  onPingWs: () => void;
}

export const OverviewPage: React.FC<OverviewPageProps> = ({
  wsState,
  health,
  overview,
  latestPacket,
  samples,
  lastRttMs,
  lastPongAt,
  apiError,
  isTestingBus,
  onTestBus,
  onPingWs,
}) => {
  const virtualBus = health?.can_virtual_bus ?? overview?.can_virtual_bus;

  return (
    <div className="page-grid">
      {apiError && (
        <div className="alert-banner error">
          <strong>Backend Communication Error:</strong> {apiError}
        </div>
      )}

      <section className="kpi-row">
        <div className="card kpi-card">
          <div className="kpi-header">
            <span>Backend Link (FastAPI)</span>
            <Server size={16} className="accent-cyan" />
          </div>
          <div className="kpi-value">{health?.status === "ok" ? "ONLINE" : "CHECKING"}</div>
          <div className="kpi-sub">
            Uptime: {latestPacket?.uptime_sec ?? health?.uptime_sec ?? "--"}s · API v{health?.version ?? "0.1.0"}
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span>WebSocket Telemetry</span>
            <Radio size={16} className="accent-emerald" />
          </div>
          <div className="kpi-value">{wsState.toUpperCase()}</div>
          <div className="kpi-sub">
            Packet #{latestPacket?.sequence ?? 0} · RTT {lastRttMs !== null ? `${lastRttMs} ms` : "--"}
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span>python-can VirtualBus</span>
            <Cpu size={16} className="accent-amber" />
          </div>
          <div className="kpi-value">{virtualBus?.ready ? "READY" : "UNVERIFIED"}</div>
          <div className="kpi-sub">
            {virtualBus ? `v${virtualBus.python_can_version} · Loopback ${virtualBus.latency_ms} ms` : "Checking VirtualBus..."}
          </div>
        </div>

        <div className="card kpi-card">
          <div className="kpi-header">
            <span>Active Development Stage</span>
            <ShieldCheck size={16} className="accent-cyan" />
          </div>
          <div className="kpi-value">STAGE 10 / 10</div>
          <div className="kpi-sub">All 10 Stages Complete &amp; Integrated</div>
        </div>
      </section>

      <section className="two-col-grid">
        <div className="card">
          <div className="card-header">
            <div>
              <h2>Live WebSocket Heartbeat Stream</h2>
              <p>Real-time Stage 1 packet cadence from FastAPI (`/ws/telemetry`)</p>
            </div>
            <button type="button" className="btn-primary" onClick={onPingWs} disabled={wsState !== "connected"}>
              Send Ping
            </button>
          </div>

          <div className="chart-container">
            <ResponsiveContainer width="100%" height={220}>
              <AreaChart data={samples}>
                <defs>
                  <linearGradient id="hbGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#06b6d4" stopOpacity={0.45} />
                    <stop offset="95%" stopColor="#06b6d4" stopOpacity={0.0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="timeLabel" stroke="#64748b" tick={{ fontSize: 11 }} />
                <YAxis stroke="#64748b" tick={{ fontSize: 11 }} domain={[0, 1500]} unit="ms" />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0f172a",
                    borderColor: "#334155",
                    borderRadius: "8px",
                    fontSize: "12px",
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="intervalMs"
                  name="Heartbeat Interval"
                  stroke="#06b6d4"
                  strokeWidth={2}
                  fill="url(#hbGradient)"
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>

          <div className="meta-strip">
            <span>Last Timestamp: {latestPacket?.timestamp ?? "--"}</span>
            <span>Last Pong: {lastPongAt ?? "--"}</span>
          </div>
        </div>

        <div className="card">
          <div className="card-header">
            <div>
              <h2>CAN VirtualBus Readiness Probe</h2>
              <p>Verifies `python-can` software bus loopback before Stage 3 CAN-OBD</p>
            </div>
            <button type="button" className="btn-primary" onClick={onTestBus} disabled={isTestingBus}>
              {isTestingBus ? "Testing..." : "Test VirtualBus"}
            </button>
          </div>

          <div className="spec-list">
            <div className="spec-row">
              <span>Interface</span>
              <code>{virtualBus?.interface ?? "virtual"}</code>
            </div>
            <div className="spec-row">
              <span>Channel</span>
              <code>{virtualBus?.channel ?? "motorcycle_sim_stage1"}</code>
            </div>
            <div className="spec-row">
              <span>python-can Version</span>
              <code>{virtualBus?.python_can_version ?? "--"}</code>
            </div>
            <div className="spec-row">
              <span>Loopback Frame (0x7DF)</span>
              <span className={`badge ${virtualBus?.loopback_verified ? "badge-ok" : "badge-pending"}`}>
                {virtualBus?.loopback_verified ? "VERIFIED" : "PENDING"}
              </span>
            </div>
            <div className="spec-row">
              <span>Probe Latency</span>
              <code>{virtualBus ? `${virtualBus.latency_ms} ms` : "--"}</code>
            </div>
            <div className="spec-row">
              <span>Connected WS Clients</span>
              <code>{latestPacket?.connected_clients ?? health?.websocket_clients ?? 0}</code>
            </div>
          </div>
        </div>
      </section>

      <section className="card">
        <div className="card-header">
          <div>
            <h2>Export Simulation Telemetry &amp; Logs (CSV)</h2>
            <p>Download live CAN-decoded sensor readings, VirtualBus frame logs, and fault history</p>
          </div>
          <div className="ecu-actions">
            <a className="btn-secondary" href={apiUrl("/api/export/sensors.csv")} download="sensor_readings.csv">
              <Download size={14} />
              <span>Sensor Readings CSV</span>
            </a>
            <a className="btn-secondary" href={apiUrl("/api/export/can-logs.csv")} download="can_logs.csv">
              <Download size={14} />
              <span>CAN Logs CSV</span>
            </a>
            <a className="btn-secondary" href={apiUrl("/api/export/fault-history.csv")} download="fault_history.csv">
              <Download size={14} />
              <span>Fault History CSV</span>
            </a>
          </div>
        </div>
      </section>

      <section className="card">
        <div className="card-header">
          <div>
            <h2>10-Stage Sequential Implementation Tracker</h2>
            <p>Theme: Protecting Two-Wheeler Riders and Pedestrians (100% Software Simulation)</p>
          </div>
        </div>

        <div className="roadmap-grid">
          {STAGE_ROADMAP.map((item) => (
            <div key={item.stage} className={`roadmap-item ${item.status}`}>
              <div className="roadmap-top">
                <span className="roadmap-stage">STAGE {item.stage}</span>
                {item.status === "completed" ? (
                  <CheckCircle2 size={16} className="accent-emerald" />
                ) : (
                  <Clock size={16} className="accent-muted" />
                )}
              </div>
              <div className="roadmap-name">{item.name}</div>
              <div className="roadmap-status">{item.status === "completed" ? "Completed & Verified" : "Pending"}</div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
