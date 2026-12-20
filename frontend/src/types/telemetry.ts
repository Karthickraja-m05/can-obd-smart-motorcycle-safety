export type NavSectionId =
  | "overview"
  | "motorcycle-ecu"
  | "can-obd-monitor"
  | "telematics-box"
  | "predictive-analytics"
  | "virtual-hardware"
  | "rider-dashboard"
  | "demo-mode"
  | "fault-history"
  | "system-architecture";

export interface VirtualBusStatus {
  ready: boolean;
  interface: string;
  channel: string;
  python_can_version: string;
  loopback_verified: boolean;
  latency_ms: number;
  error?: string;
}

export interface HealthResponse {
  status: string;
  project: string;
  theme: string;
  stage: number;
  version: string;
  uptime_sec: number;
  websocket_clients: number;
  can_virtual_bus: VirtualBusStatus;
  ecu_id?: string;
  engine_running?: boolean;
  timestamp: string;
}

export interface PlannedModuleInfo {
  stage: number;
  status: string;
  description: string;
}

export interface SystemOverviewResponse {
  project_name: string;
  title: string;
  theme: string;
  current_stage: number;
  total_stages: number;
  simulation_mode: string;
  can_virtual_bus: VirtualBusStatus;
  planned_modules: Record<string, PlannedModuleInfo>;
  architecture_pipeline: string[];
}

export interface PipelineNodeStatus {
  id: string;
  label: string;
  stage: number | string;
  state: string;
}

export interface Stage1HeartbeatPacket {
  type: "stage1_heartbeat";
  stage: number;
  timestamp: string;
  uptime_sec: number;
  sequence: number;
  backend_status: string;
  virtual_bus_ready: boolean;
  connected_clients: number;
  pipeline_nodes: PipelineNodeStatus[];
}

export interface HeartbeatSample {
  seq: number;
  timeLabel: string;
  intervalMs: number;
  uptimeSec: number;
}

export interface SerialLogEntry {
  timestamp: string;
  level: string;
  source: string;
  message: string;
}

export interface ECUStatusInfo {
  state: "STANDBY" | "NOMINAL" | "WARNING" | "CRITICAL" | string;
  engine_state: "RUNNING" | "STOPPED" | string;
  warnings: string[];
}

export interface ECUSnapshot {
  ecu_id: string;
  simulated: boolean;
  stage: number;
  sample_index: number;
  timestamp: string;
  engine_running: boolean;
  ecu_status: ECUStatusInfo;
  adc: {
    resolution_bits: number;
    max_value: number;
    coolant_adc: number;
    oil_pressure_adc: number;
    brake_pad_adc: number;
  };
  converted: {
    coolant_temp_c: number;
    oil_pressure_bar: number;
    brake_pad_remaining_pct: number;
  };
  secondary: {
    vehicle_speed_kmh: number;
    engine_rpm: number;
    battery_voltage_v: number;
  };
  serial_logs: SerialLogEntry[];
}

export interface ECUInputsUpdate {
  coolant_adc?: number;
  oil_pressure_adc?: number;
  brake_pad_adc?: number;
  vehicle_speed_kmh?: number;
  engine_rpm?: number;
  battery_voltage_v?: number;
}

export type ECUCommand = "start" | "stop" | "reset";

export type CANFrameKind = "CUSTOM_SIM" | "STANDARD_OBD_II";

export interface CANFrameLogEntry {
  id: string;
  timestamp: string;
  can_id: string;
  frame_kind: CANFrameKind;
  parameter: string;
  dlc: number;
  payload_hex: string;
  decoded_value: string;
  status: string;
}

export interface DecodedCustomSignal {
  can_id: number;
  can_id_hex: string;
  parameter: string;
  key: string;
  raw_uint16: number;
  value: number;
  unit: string;
  display: string;
}

export interface OBDExchangeRecord {
  timestamp: string;
  pid_hex: string;
  parameter: string;
  formula: string;
  request_id: string;
  request_hex: string;
  response_id: string;
  response_hex: string;
  decoded_value: string;
}

export interface CANStateSnapshot {
  simulated: boolean;
  stage: number;
  interface: string;
  channel: string;
  python_can_version: string;
  connected: boolean;
  paused: boolean;
  counters: {
    tx_frames: number;
    rx_frames: number;
    custom_frames: number;
    obd_frames: number;
    errors: number;
  };
  last_transmission_at: string | null;
  last_error: string | null;
  latest_custom_decoded: Record<string, DecodedCustomSignal>;
  last_obd_exchange: OBDExchangeRecord | null;
  frames: CANFrameLogEntry[];
  disclaimer: string;
}

export type CANControlAction = "connect" | "disconnect" | "pause" | "resume" | "clear";
export type OBDPidCode = 5 | 12 | 13;

export interface TelematicsDecodedReading {
  key: string;
  can_id: string;
  parameter: string;
  value: number;
  unit: string;
  display: string;
  payload_hex: string;
  raw_uint16: number;
  received_at: string;
  age_sec: number;
  stale: boolean;
}

export interface TelematicsHistoryPoint {
  timestamp: string;
  time_label: string;
  coolant_temp_c: number | null;
  oil_pressure_bar: number | null;
  brake_pad_remaining_pct: number | null;
  vehicle_speed_kmh: number | null;
  engine_rpm: number | null;
  battery_voltage_v: number | null;
}

export interface TelematicsReceptionEntry {
  id: string;
  timestamp: string;
  can_id: string;
  parameter: string;
  dlc: number;
  payload_hex: string;
  status: "VALID" | "REJECTED";
  detail: string;
}

export interface TelematicsSnapshot {
  device_id: string;
  simulated: boolean;
  source_exclusively_can: boolean;
  stage: number;
  channel: string;
  connected: boolean;
  connection_status: "ONLINE" | "LISTENING" | "STALE_TIMEOUT" | "COMM_FAILURE" | "DISCONNECTED" | string;
  stale_data: boolean;
  can_comm_failure: boolean;
  stale_timeout_sec: number;
  last_received_at: string | null;
  last_received_age_sec: number | null;
  last_error: string | null;
  counters: {
    frames_received: number;
    valid_frames: number;
    rejected_frames: number;
  };
  latest_readings: Record<string, TelematicsDecodedReading>;
  history_buffer: TelematicsHistoryPoint[];
  reception_log: TelematicsReceptionEntry[];
}

export type TelematicsControlAction = "connect" | "disconnect" | "clear" | "set_timeout";

export type FaultSeverity = "NORMAL" | "WARNING" | "CRITICAL" | "DATA UNAVAILABLE";

export interface FaultThresholdsConfig {
  coolant_warning_c: number;
  coolant_critical_c: number;
  oil_warning_below_bar: number;
  oil_critical_below_bar: number;
  brake_warning_at_or_below_pct: number;
  brake_critical_at_or_below_pct: number;
  battery_warning_below_v: number;
  battery_critical_below_v: number;
}

export interface ParameterSafetyStatus {
  parameter: string;
  value?: number;
  value_display: string;
  severity: FaultSeverity;
  color: "green" | "yellow" | "red" | "gray" | string;
  suppressed: boolean;
  recommended_action: string;
}

export interface FaultAlertItem {
  id: string;
  timestamp: string;
  key: string;
  parameter: string;
  value: string;
  severity: FaultSeverity;
  color: string;
  recommended_action: string;
}

export interface FaultHistoryEntry {
  id: string;
  timestamp: string;
  event_type: "FAULT" | "RECOVERY" | "DATA_UNAVAILABLE" | string;
  key: string;
  parameter: string;
  value: string;
  severity: FaultSeverity;
  color: string;
  previous_severity?: string;
  recommended_action: string;
}

export interface FaultStateSnapshot {
  simulated: boolean;
  stage: number;
  advisory_only: boolean;
  auto_control_note: string;
  threshold_disclaimer: string;
  overall_status: FaultSeverity;
  overall_color: "green" | "yellow" | "red" | "gray" | string;
  active_fault_count: number;
  last_evaluated_at: string | null;
  thresholds: FaultThresholdsConfig;
  parameter_statuses: Record<string, ParameterSafetyStatus>;
  active_alerts: FaultAlertItem[];
  fault_history: FaultHistoryEntry[];
}

export interface PredictiveChartPoint {
  label: string;
  historical: number | null;
  predicted: number | null;
  kind: "historical" | "predicted";
}

export interface PredictiveSensorResult {
  key: string;
  parameter: string;
  unit: string;
  sample_count: number;
  min_samples_required: number;
  buffer_capacity: number;
  current_value: number | null;
  recent_average: number | null;
  warning_threshold: number;
  critical_threshold: number;
  rate_per_sec: number | null;
  rate_per_min: number | null;
  predicted_value: number | null;
  time_to_critical_sec: number | null;
  trend_direction: string;
  early_warning: boolean;
  accelerated_brake_wear: boolean;
  warning_label: string | null;
  status: string;
  status_reason: string;
  chart_series: PredictiveChartPoint[];
}

export interface PredictiveEarlyWarning {
  key: string;
  parameter: string;
  label: string;
  current_value: number | null;
  predicted_value: number | null;
  time_to_critical_sec: number | null;
  rate_per_min: number | null;
  unit: string;
}

export interface PredictiveConfig {
  prediction_horizon_sec: number;
  smoothing_window: number;
  moving_avg_window: number;
  regression_window: number;
  min_coolant_slope_c_per_sec: number;
  min_oil_slope_bar_per_sec: number;
  min_brake_slope_pct_per_sec: number;
  accelerated_brake_wear_pct_per_sec: number;
  min_battery_slope_v_per_sec: number;
}

export interface PredictiveStateSnapshot {
  simulated: boolean;
  stage: number;
  algorithm_disclaimer: string;
  model_type: string;
  buffer_capacity: number;
  min_samples_required: number;
  data_healthy: boolean;
  engine_running: boolean;
  evaluated_at: string | null;
  config: PredictiveConfig;
  early_warning_count: number;
  early_warnings: PredictiveEarlyWarning[];
  sensors: Record<string, PredictiveSensorResult>;
}

export interface HardwareLedChannel {
  gpio: number;
  on: boolean;
  meaning: string;
}

export interface HardwareStateSnapshot {
  simulated: boolean;
  emulation_disclaimer: string;
  stage: number;
  timestamp: string;
  overall_status: FaultSeverity;
  can_bus_active: boolean;
  can_tx_frames: number;
  oled: {
    controller: string;
    sda_gpio: number;
    scl_gpio: number;
    lines: string[];
    data_valid: boolean;
  };
  leds: {
    green: HardwareLedChannel;
    yellow: HardwareLedChannel;
    red: HardwareLedChannel;
  };
  buzzer: {
    gpio: number;
    active: boolean;
    mode: string;
    frequency_hz: number;
  };
}

export interface ScenarioCatalogItem {
  id: string;
  name: string;
  description: string;
}

export interface DemoMetrics {
  detection_time_sec: number | null;
  prediction_time_sec: number | null;
  critical_crossing_time_sec: number | null;
  early_warning_lead_time_sec: number | null;
}

export interface DemoStateSnapshot {
  simulated: boolean;
  stage: number;
  active_scenario_id: string | null;
  status: "IDLE" | "RUNNING" | "PAUSED" | "COMPLETED" | string;
  tick_count: number;
  elapsed_sec: number;
  phase_title: string;
  phase_explanation: string;
  metrics: DemoMetrics;
  scenarios: ScenarioCatalogItem[];
}

export type DemoControlAction =
  | "start_scenario"
  | "start_live_demo"
  | "pause"
  | "resume"
  | "stop"
  | "reset";
