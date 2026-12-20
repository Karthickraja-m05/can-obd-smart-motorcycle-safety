import React, { useState } from "react";
import { ArrowRight, CheckCircle2 } from "lucide-react";
import {
  CANStateSnapshot,
  ECUSnapshot,
  FaultStateSnapshot,
  HardwareStateSnapshot,
  PredictiveStateSnapshot,
  TelematicsSnapshot,
} from "../types/telemetry";

interface SystemArchitecturePageProps {
  ecuState: ECUSnapshot | null;
  canState: CANStateSnapshot | null;
  telematicsState: TelematicsSnapshot | null;
  faultState: FaultStateSnapshot | null;
  predictiveState: PredictiveStateSnapshot | null;
  hardwareState: HardwareStateSnapshot | null;
}

type BlockId =
  | "sensors"
  | "ecu"
  | "can_obd"
  | "telematics"
  | "faults"
  | "predictive"
  | "alerts";

export const SystemArchitecturePage: React.FC<SystemArchitecturePageProps> = ({
  ecuState,
  canState,
  telematicsState,
  faultState,
  predictiveState,
  hardwareState,
}) => {
  const [selectedId, setSelectedId] = useState<BlockId>("sensors");

  const blocks: Array<{
    id: BlockId;
    title: string;
    stage: string;
    liveMetric: string;
    purpose: string;
    inputs: string;
    outputs: string;
    implementation: string;
  }> = [
    {
      id: "sensors",
      title: "Virtual Sensors",
      stage: "Stage 2",
      liveMetric: `CLT ADC ${ecuState?.adc.coolant_adc ?? "--"} · OIL ADC ${ecuState?.adc.oil_pressure_adc ?? "--"} · BRK ADC ${ecuState?.adc.brake_pad_adc ?? "--"}`,
      purpose:
        "Generates simulated 12-bit ESP32 ADC readings (0–4095) from three virtual potentiometers plus secondary motorcycle speed, RPM, and battery voltage inputs.",
      inputs: "Interactive rotary potentiometers & synchronized sliders (GPIO 34, 35, 32)",
      outputs: "Raw 12-bit ADC integers & physical sensor targets",
      implementation: "RotaryPotentiometer.tsx + simulation/esp32_ecu.py",
    },
    {
      id: "ecu",
      title: "Virtual ECU (ESP32-1)",
      stage: "Stage 2",
      liveMetric: `${ecuState?.ecu_id ?? "ESP32-1"} · ${ecuState?.engine_running ? "RUNNING" : "STOPPED"} · Sample #${ecuState?.sample_index ?? 0}`,
      purpose:
        "Converts 12-bit ADC readings using documented linear formulas, tracks engine state (Start/Stop/Reset), emits 1 Hz timestamped telemetry and live serial monitor logs.",
      inputs: "12-bit ADC channels & secondary parameters",
      outputs: "Timestamped ECU telemetry snapshot every 1.0s",
      implementation: "simulation/esp32_ecu.py (VirtualMotorcycleECU)",
    },
    {
      id: "can_obd",
      title: "CAN-OBD VirtualBus",
      stage: "Stage 3",
      liveMetric: `${canState?.connected ? "CONNECTED" : "DISCONNECTED"} · TX ${canState?.counters.tx_frames ?? 0} / RX ${canState?.counters.rx_frames ?? 0}`,
      purpose:
        "Encodes custom 11-bit frames (0x101–0x106, big-endian uint16, DLC=2) and educational Mode 01 OBD-II exchanges (0x7DF→0x7E8) across python-can VirtualBus.",
      inputs: "ESP32-1 ECU telemetry + on-demand OBD-II PID polls (0x05, 0x0C, 0x0D)",
      outputs: "CAN frames transmitted over virtual channel 'motorcycle_can_bus'",
      implementation: "simulation/can_obd.py (VirtualCANNetwork) + CAN_MESSAGE_SPEC.md",
    },
    {
      id: "telematics",
      title: "Telematics Box (ESP32-2)",
      stage: "Stage 4",
      liveMetric: `${telematicsState?.connection_status ?? "DISCONNECTED"} · Valid ${telematicsState?.counters.valid_frames ?? 0} / Rejected ${telematicsState?.counters.rejected_frames ?? 0}`,
      purpose:
        "Receives frames exclusively from VirtualBus, validates DLC=2 and physical sensor ranges, rejects malformed/unknown frames, maintains rolling history, and detects 3s stale timeouts.",
      inputs: "Raw CAN frames from python-can VirtualBus",
      outputs: "Validated CAN-decoded telemetry & rolling 60-sample history",
      implementation: "simulation/telematics_box.py (VirtualTelematicsBox)",
    },
    {
      id: "faults",
      title: "Fault Detection",
      stage: "Stage 5",
      liveMetric: `${faultState?.overall_status ?? "DATA UNAVAILABLE"} · Active ${faultState?.active_fault_count ?? 0}`,
      purpose:
        "Classifies CAN-decoded readings against configurable illustrative thresholds (Green/Yellow/Red/Data Unavailable), suppresses engine-off oil/battery alerts, deduplicates alerts, and records recoveries.",
      inputs: "ESP32-2 decoded readings & communication health flags",
      outputs: "Overall risk state, active alerts & recovery history",
      implementation: "simulation/fault_detector.py (FaultDetector)",
    },
    {
      id: "predictive",
      title: "Predictive Analysis",
      stage: "Stage 6",
      liveMetric: `${predictiveState?.early_warning_count ?? 0} Early Warnings · Horizon +${predictiveState?.config.prediction_horizon_sec ?? 30}s`,
      purpose:
        "Applies moving-average smoothing and OLS linear regression over >=60-sample rolling buffers (min 10 samples) to project future values, time-to-critical, and early warnings.",
      inputs: "Timestamped CAN historical samples from ESP32-2",
      outputs: "Rate of change, predicted value, TTC & early warnings (non-ML)",
      implementation: "simulation/predictive_analytics.py (PredictiveAnalyzer)",
    },
    {
      id: "alerts",
      title: "Rider Alerts (HW & Dashboard)",
      stage: "Stages 7–8",
      liveMetric: `OLED ${hardwareState?.oled.data_valid ? "ACTIVE" : "NO DATA"} · Buzzer ${hardwareState?.buzzer.active ? "ON" : "OFF"}`,
      purpose:
        "Drives software-emulated SSD1306 OLED, Green/Yellow/Red LEDs, Web Audio buzzer, Rider Instrument Cluster Dashboard, and conceptual smartphone companion preview.",
      inputs: "ESP32-2 telemetry, Stage 5 risk classification & Stage 6 early warnings",
      outputs: "Real-time visual/audible rider warnings & time-series HMI",
      implementation: "VirtualHardwarePage.tsx + RiderDashboardPage.tsx",
    },
  ];

  const selectedBlock = blocks.find((b) => b.id === selectedId) ?? blocks[0];

  return (
    <div className="page-grid">
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Live End-to-End Simulation Architecture</h2>
            <p>
              Virtual sensors → ECU → CAN-OBD → Telematics box → Fault detection → Predictive analysis → Rider alerts
              (click any block below to inspect its live state and purpose)
            </p>
          </div>
          <span className="badge badge-ok">LIVE SHARED STATE</span>
        </div>

        <div className="pipeline-flow">
          {blocks.map((block, idx) => {
            const selected = block.id === selectedId;
            return (
              <React.Fragment key={block.id}>
                <button
                  type="button"
                  onClick={() => setSelectedId(block.id)}
                  className={`pipeline-node pipeline-btn ${selected ? "selected" : ""}`}
                >
                  <div className="pipeline-node-stage">{block.stage}</div>
                  <div className="pipeline-node-title">{block.title}</div>
                  <p className="pipeline-node-live">{block.liveMetric}</p>
                </button>
                {idx < blocks.length - 1 && (
                  <div className="pipeline-arrow" aria-hidden="true">
                    <ArrowRight size={18} />
                  </div>
                )}
              </React.Fragment>
            );
          })}
        </div>
      </section>

      {/* Selected Block Inspector */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>
              Block Inspector: {selectedBlock.title} ({selectedBlock.stage})
            </h2>
            <p>{selectedBlock.purpose}</p>
          </div>
          <CheckCircle2 size={20} className="accent-emerald" />
        </div>

        <div className="spec-list">
          <div className="spec-row">
            <span>Live Telemetry Snapshot</span>
            <code>{selectedBlock.liveMetric}</code>
          </div>
          <div className="spec-row">
            <span>Inputs</span>
            <span>{selectedBlock.inputs}</span>
          </div>
          <div className="spec-row">
            <span>Outputs</span>
            <span>{selectedBlock.outputs}</span>
          </div>
          <div className="spec-row">
            <span>Implementation Module</span>
            <code>{selectedBlock.implementation}</code>
          </div>
        </div>
      </section>
    </div>
  );
};
