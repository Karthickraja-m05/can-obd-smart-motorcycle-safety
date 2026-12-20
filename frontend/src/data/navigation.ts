import { NavSectionId } from "../types/telemetry";

export interface NavItemConfig {
  id: NavSectionId;
  index: number;
  label: string;
  shortDesc: string;
  plannedStage: number;
  isActive: boolean;
  plannedSignals?: string[];
  safetyFocus?: string;
}

export const NAV_ITEMS: NavItemConfig[] = [
  {
    id: "overview",
    index: 1,
    label: "Overview",
    shortDesc: "System health, live WebSocket link & 10-stage progress",
    plannedStage: 1,
    isActive: true,
  },
  {
    id: "motorcycle-ecu",
    index: 2,
    label: "Motorcycle ECU",
    shortDesc: "ESP32 1 virtual ECU, 12-bit ADC rotary potentiometers & serial monitor",
    plannedStage: 2,
    isActive: true,
  },
  {
    id: "can-obd-monitor",
    index: 3,
    label: "CAN-OBD Monitor",
    shortDesc: "python-can VirtualBus frame monitor (0x101–0x106) & educational Mode 01 OBD-II demo",
    plannedStage: 3,
    isActive: true,
  },
  {
    id: "telematics-box",
    index: 4,
    label: "Telematics Box",
    shortDesc: "ESP32 2 CAN receiver, payload validator, rolling history & stale detection",
    plannedStage: 4,
    isActive: true,
  },
  {
    id: "predictive-analytics",
    index: 5,
    label: "Predictive Analytics",
    shortDesc: "Moving-average & linear-regression trend analysis, TTC & early warnings",
    plannedStage: 6,
    isActive: true,
  },
  {
    id: "virtual-hardware",
    index: 6,
    label: "Virtual Hardware",
    shortDesc: "Interactive ESP32 bench, SN65HVD230 CAN bus, OLED, LEDs & Web Audio buzzer",
    plannedStage: 7,
    isActive: true,
  },
  {
    id: "rider-dashboard",
    index: 7,
    label: "Rider Dashboard",
    shortDesc: "Dark automotive gauges, threshold time-series & smartphone companion preview",
    plannedStage: 8,
    isActive: true,
  },
  {
    id: "demo-mode",
    index: 8,
    label: "Demo Mode",
    shortDesc: "8 selectable fault scenarios & 70s full-screen live project demonstration",
    plannedStage: 9,
    isActive: true,
  },
  {
    id: "fault-history",
    index: 9,
    label: "Fault History",
    shortDesc: "CAN-decoded safety risk classifier, configurable thresholds, alerts & recovery log",
    plannedStage: 5,
    isActive: true,
  },
  {
    id: "system-architecture",
    index: 10,
    label: "System Architecture",
    shortDesc: "End-to-end software pipeline & module contracts",
    plannedStage: 1,
    isActive: true,
  },
];

export const STAGE_ROADMAP = [
  { stage: 1, name: "Foundation, Architecture & Live WebSocket Skeleton", status: "completed" as const },
  { stage: 2, name: "Virtual Sensors & Motorcycle ECU Engine (ESP32-1)", status: "completed" as const },
  { stage: 3, name: "CAN-OBD VirtualBus Communication Layer", status: "completed" as const },
  { stage: 4, name: "Telematics Box & Real-Time Streaming Pipeline (ESP32-2)", status: "completed" as const },
  { stage: 5, name: "Fault Detection & Safety Classification", status: "completed" as const },
  { stage: 6, name: "Predictive Safety Monitoring & Trend Analysis", status: "completed" as const },
  { stage: 7, name: "Interactive Virtual Hardware Simulation", status: "completed" as const },
  { stage: 8, name: "Professional Live Motorcycle Telematics Dashboard", status: "completed" as const },
  { stage: 9, name: "Automatic Fault Scenarios & Presentation Mode", status: "completed" as const },
  { stage: 10, name: "Final Integration, Testing, Documentation & Submission", status: "completed" as const },
];
