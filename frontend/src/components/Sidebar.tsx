import React from "react";
import {
  Activity,
  AlertTriangle,
  Cpu,
  Gauge,
  LayoutDashboard,
  Network,
  PlayCircle,
  Radio,
  ShieldAlert,
  TerminalSquare,
} from "lucide-react";
import { NAV_ITEMS } from "../data/navigation";
import { NavSectionId } from "../types/telemetry";

interface SidebarProps {
  activeSection: NavSectionId;
  onSelectSection: (section: NavSectionId) => void;
}

const ICONS: Record<NavSectionId, React.ReactNode> = {
  overview: <LayoutDashboard size={17} />,
  "motorcycle-ecu": <Cpu size={17} />,
  "can-obd-monitor": <TerminalSquare size={17} />,
  "telematics-box": <Radio size={17} />,
  "predictive-analytics": <ShieldAlert size={17} />,
  "virtual-hardware": <Activity size={17} />,
  "rider-dashboard": <Gauge size={17} />,
  "demo-mode": <PlayCircle size={17} />,
  "fault-history": <AlertTriangle size={17} />,
  "system-architecture": <Network size={17} />,
};

export const Sidebar: React.FC<SidebarProps> = ({ activeSection, onSelectSection }) => {
  return (
    <aside className="sidebar">
      <div className="sidebar-brand">
        <div className="brand-emblem">CAN</div>
        <div>
          <div className="brand-title">MOTO-TELEMATICS</div>
          <div className="brand-subtitle">Safety Simulation v0.1</div>
        </div>
      </div>

      <div className="sidebar-theme-pill">
        <span className="pulse-dot" />
        <span>Rider &amp; Pedestrian Protection</span>
      </div>

      <nav className="sidebar-nav" aria-label="Primary Navigation">
        {NAV_ITEMS.map((item) => {
          const active = activeSection === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => onSelectSection(item.id)}
              className={`nav-item ${active ? "active" : ""}`}
            >
              <span className="nav-index">{String(item.index).padStart(2, "0")}</span>
              <span className="nav-icon">{ICONS[item.id]}</span>
              <span className="nav-label">{item.label}</span>
              <span className={`nav-stage-badge ${item.isActive ? "live" : "pending"}`}>
                {`S${item.plannedStage}`}
              </span>
            </button>
          );
        })}
      </nav>

      <div className="sidebar-footer">
        <div className="footer-label">SIMULATION MODE</div>
        <div className="footer-value">100% Software (VirtualBus)</div>
      </div>
    </aside>
  );
};
