import React from "react";
import { RefreshCw, Wifi, WifiOff } from "lucide-react";
import { WsConnectionState } from "../hooks/useBackendConnection";
import type { ThemeMode } from "../hooks/useTheme";
import { Stage1HeartbeatPacket } from "../types/telemetry";
import { ThemeToggle } from "./ThemeToggle";

interface TopBarProps {
  wsState: WsConnectionState;
  latestPacket: Stage1HeartbeatPacket | null;
  lastRttMs: number | null;
  onPingWs: () => void;
  theme: ThemeMode;
  onToggleTheme: () => void;
}

export const TopBar: React.FC<TopBarProps> = ({
  wsState,
  latestPacket,
  lastRttMs,
  onPingWs,
  theme,
  onToggleTheme,
}) => {
  const isConnected = wsState === "connected";

  return (
    <header className="topbar">
      <div className="topbar-title-group">
        <h1>CAN-OBD Smart Motorcycle Telematics &amp; Predictive Safety System</h1>
        <p>Stage 10 / 10 — Integrated Simulation, CSV Export &amp; Hackathon Release</p>
      </div>

      <div className="topbar-status-group">
        <div className={`status-pill ${isConnected ? "ok" : "warn"}`}>
          {isConnected ? <Wifi size={14} /> : <WifiOff size={14} />}
          <span>
            {wsState === "connected"
              ? "WS LIVE"
              : wsState === "connecting"
              ? "WS CONNECTING"
              : "WS OFFLINE"}
          </span>
        </div>

        <div className="metric-chip">
          <span className="metric-chip-label">SEQ</span>
          <span className="metric-chip-value">#{latestPacket?.sequence ?? "--"}</span>
        </div>

        <div className="metric-chip">
          <span className="metric-chip-label">RTT</span>
          <span className="metric-chip-value">{lastRttMs !== null ? `${lastRttMs} ms` : "--"}</span>
        </div>

        <button type="button" className="btn-secondary" onClick={onPingWs} disabled={!isConnected}>
          <RefreshCw size={14} />
          <span>Ping WS</span>
        </button>

        <ThemeToggle theme={theme} onToggle={onToggleTheme} />
      </div>
    </header>
  );
};
