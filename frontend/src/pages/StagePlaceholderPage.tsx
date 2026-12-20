import React from "react";
import { Layers, Shield } from "lucide-react";
import { NavItemConfig } from "../data/navigation";
import { WsConnectionState } from "../hooks/useBackendConnection";

interface StagePlaceholderPageProps {
  item: NavItemConfig;
  wsState: WsConnectionState;
  sequence: number | undefined;
}

export const StagePlaceholderPage: React.FC<StagePlaceholderPageProps> = ({
  item,
  wsState,
  sequence,
}) => {
  return (
    <div className="page-grid">
      <section className="card placeholder-hero">
        <div className="placeholder-top">
          <span className="badge badge-pending">SCHEDULED FOR STAGE {item.plannedStage}</span>
          <span className="badge badge-ok">
            BACKEND LINK: {wsState.toUpperCase()} (PKT #{sequence ?? 0})
          </span>
        </div>

        <h2>
          {String(item.index).padStart(2, "0")}. {item.label}
        </h2>
        <p className="placeholder-desc">{item.shortDesc}</p>

        {item.safetyFocus && (
          <div className="safety-callout">
            <Shield size={18} className="accent-cyan" />
            <div>
              <strong>Safety Theme Alignment (Rider &amp; Pedestrian Protection):</strong>{" "}
              {item.safetyFocus}
            </div>
          </div>
        )}
      </section>

      <section className="card">
        <div className="card-header">
          <div>
            <h3>Planned Stage {item.plannedStage} Signals &amp; Capabilities</h3>
            <p>This panel is intentionally scaffolded in Stage 1 and will be activated sequentially.</p>
          </div>
          <Layers size={18} className="accent-muted" />
        </div>

        <div className="planned-signals-grid">
          {(item.plannedSignals ?? []).map((signal) => (
            <div key={signal} className="signal-chip">
              <span className="signal-dot" />
              <span>{signal}</span>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
};
