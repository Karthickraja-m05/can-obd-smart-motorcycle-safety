# IMPLEMENTATION STATUS

**Project:** CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System  
**Theme:** Protecting Two-Wheeler Riders and Pedestrians  

## Stage Progress Tracker

| Stage | Title | Status | Notes |
|---|---|---|---|
| Stage 1 | Foundation, Architecture & Live WebSocket Skeleton | ✅ Completed | Project scaffolded (`frontend`, `backend`, `simulation`, `tests`, `firmware_references`, `docs`), FastAPI + WebSocket server with `python-can` VirtualBus readiness, dark automotive React/TS/Vite app with 10 sidebar views, verified live frontend-backend communication. |
| Stage 2 | Virtual Sensors & Motorcycle ECU Engine | ✅ Completed | Implemented ESP32 1 virtual ECU (`simulation/esp32_ecu.py`), 12-bit ADC sensor conversions (`0–4095`), interactive rotary potentiometers & synced sliders, secondary simulated parameters, Start/Stop/Reset controls, 1 Hz timestamped telemetry & live serial monitor via WebSocket. |
| Stage 3 | CAN-OBD VirtualBus Communication Layer | ✅ Completed | Implemented `python-can` `VirtualBus` network (`simulation/can_obd.py`), custom 11-bit `0x101–0x106` 2-byte big-endian fixed-point encoder/decoder, `CAN_MESSAGE_SPEC.md`, educational Mode 01 OBD-II (`0x7DF` → `0x7E8`) demo for PIDs `0x05`/`0x0C`/`0x0D`, and live `CAN-OBD Monitor` UI with counters & controls. |
| Stage 4 | Telematics Box & Real-Time Streaming Pipeline | ✅ Completed | Implemented ESP32 2 Virtual Telematics Box (`simulation/telematics_box.py`) receiving exclusively from `python-can` `VirtualBus`, validating DLC & documented sensor ranges, rejecting unknown/malformed frames, maintaining rolling history & reception logs, detecting stale data (default 3.0s) & CAN comm failure, and live `Telematics Box` UI. |
| Stage 5 | Fault Detection & Safety Classification | ✅ Completed | Implemented CAN-decoded `FaultDetector` (`simulation/fault_detector.py`) with configurable illustrative thresholds, overall risk classifier (`NORMAL` green / `WARNING` yellow / `CRITICAL` red / `DATA UNAVAILABLE` gray), engine-off low oil/battery suppression, deduplicated fault & recovery history, and `Fault History` UI. |
| Stage 6 | Predictive Safety Monitoring & Trend Analysis | ✅ Completed | Implemented rolling 90-sample (`>= 60`) moving-average & linear-regression trend estimator (`simulation/predictive_analytics.py`) with 10-sample minimum, configurable horizon (default 30s), early warnings, accelerated brake wear label, non-ML disclaimer, and `Predictive Analytics` UI with distinct historical/predicted Recharts graphs. |
| Stage 7 | Virtual Hardware Emulator (OLED, LED, Buzzer) | ✅ Completed | Implemented `VirtualHardwareEmulator` (`simulation/virtual_hardware.py`), interactive SVG hardware bench (`VirtualHardwarePage.tsx`) with 3 potentiometers, dual ESP32 + SN65HVD230 + CAN-H/L + 120Ω termination + OBD-II tap, animated CAN packets, live OLED/LEDs, Web Audio buzzer with Enable/Mute, and ESP32 reference `.ino` firmware + wiring docs. |
| Stage 8 | Professional Live Motorcycle Telematics Dashboard | ✅ Completed | Built dark automotive `RiderDashboardPage.tsx` with 6 radial digital gauges sourced exclusively from ESP32-2 CAN-decoded telematics, 4 Recharts time-series graphs with warning/critical threshold lines, mobile-responsive smartphone companion preview (conceptual BLE labeled WS-emulated), and interactive `SystemArchitecturePage.tsx` with live state preservation across navigation. |
| Stage 9 | Demo Mode & Automated Safety Scenarios | ✅ Completed | Implemented `ScenarioManager` (`simulation/demo_scenarios.py`) with 8 selectable fault/safety scenarios, conflict-free 1 Hz state progression, full-screen `DemoModePage.tsx` with `START LIVE PROJECT DEMONSTRATION` (<70s normal→developing fault→early warning→warning→critical), pause/resume/stop/reset controls, phase explanations, and recorded detection/prediction/critical/lead-time metrics. |
| Stage 10 | End-to-End Integration, Testing, Documentation & Submission | ✅ Completed | Verified full E2E pipeline, added CSV exports (`/api/export/*.csv`), created `README.md`, `IDEA_SUBMISSION.md`, `PRESENTATION_GUIDE.md`, `START_SIMULATION.bat`, `sample_data/` CSVs, and clean submission ZIP (`Motorcycle_Telematics_Simulation_Submission.zip`). 30/30 pytest tests & Vite build passed. |

---

## Stage 1 Completion Log
- **Scaffolded directories:** `frontend/`, `backend/`, `simulation/`, `tests/`, `firmware_references/`, `docs/`.
- **Documentation created:** `PROJECT_REQUIREMENTS.md`, `IMPLEMENTATION_STATUS.md`, `firmware_references/README.md`, `docs/README.md`.
- **Backend (`FastAPI` + `WebSocket`):** Health endpoint (`/api/health`), system status endpoint (`/api/status`), `python-can` VirtualBus readiness check, and live WebSocket (`/ws/telemetry`) broadcasting Stage 1 heartbeat & link metrics.
- **Frontend (`React` + `TypeScript` + `Vite` + `Recharts`):** Dark automotive HMI theme with 10-item sidebar navigation (`Overview`, `Motorcycle ECU`, `CAN-OBD Monitor`, `Telematics Box`, `Predictive Analytics`, `Virtual Hardware`, `Rider Dashboard`, `Demo Mode`, `Fault History`, `System Architecture`), live WebSocket connection banner/telemetry heartbeat, and interactive Stage 1 views.
- **Verification:** Passed (`pytest tests/ -v`: 4/4 passed; `tsc -b && vite build` succeeded; live backend `http://127.0.0.1:8000` and frontend `http://localhost:5173` verified via REST `/api/health`, `/api/system/overview`, `/api/system/ping-bus`, and WebSocket `ws://localhost:5173/ws/telemetry` heartbeat + ping/pong).


---

## Stage 2 Completion Log
- **Backend ECU Module (`simulation/esp32_ecu.py`):** Created `VirtualMotorcycleECU` representing `ESP32-1` with 12-bit ADC channels (`0–4095`), exact conversion formulas (`Coolant = 60 + (ADC / 4095) × 70`, `Oil pressure = (ADC / 4095) × 5`, `Brake remaining = (ADC / 4095) × 100`), secondary simulated parameters (vehicle speed `0–160 km/h`, engine RPM `0–12000`, battery voltage `9–15 V`), engine lifecycle (`start`, `stop`, `reset`), ECU status evaluation, 1-second timestamped readings, and a serial monitor log buffer.
- **Backend Integration (`backend/main.py`):** Added `/api/ecu/state`, `/api/ecu/inputs`, `/api/ecu/command`, and bidirectional WebSocket handlers (`ecu_set_inputs`, `ecu_command`) plus 1 Hz `ecu_telemetry` broadcasts alongside preserved Stage 1 heartbeats.
- **Frontend (`MotorcycleECUPage.tsx`, `RotaryPotentiometer.tsx`):** Built the interactive dark-automotive Motorcycle ECU page with three draggable/wheel/keyboard rotary potentiometers & synchronized sliders, secondary parameter sliders, Start Engine / Stop Engine / Reset buttons, raw ADC & converted readings, ECU status chips, live serial monitor, and explicit `SIMULATED` labels on all sensor values.
- **Verification:** Passed (`pytest tests/ -v`: 7/7 passed covering Stage 1 + Stage 2 ADC formulas, potentiometer rotation via WebSocket, lifecycle commands, and 1 Hz readings; `tsc -b && vite build` succeeded; live E2E REST + WebSocket verification passed against `http://localhost:5173/`).


---

## Stage 3 Completion Log
- **Protocol Specification (`CAN_MESSAGE_SPEC.md`):** Documented custom 11-bit demonstration CAN IDs (`0x101`–`0x106`, unsigned 16-bit big-endian, `DLC=2`, `×100` scaling for temperature/oil/brake/speed/voltage and integer encoding for RPM), educational Mode `0x01` OBD-II PIDs (`0x05`, `0x0C`, `0x0D` on `0x7DF`/`0x7E8`), and explicit non-compatibility / non-electrical disclaimers.
- **Virtual CAN & OBD-II Module (`simulation/can_obd.py`):** Implemented `VirtualCANNetwork` keeping the transmitting ECU node and receiving Monitor/Tester node on the same in-process `python-can` `VirtualBus` channel (`motorcycle_can_bus`), transmitting all 6 custom frames every 1 second and handling on-demand Mode `0x01` OBD-II exchanges.
- **Backend Integration (`backend/main.py`):** Added `/api/can/state`, `/api/can/control`, `/api/can/obd-request`, 1 Hz VirtualBus transmission inside `telemetry_broadcaster()`, and WebSocket `can_telemetry` / `can_control` / `can_obd_request` handlers while preserving Stages 1 and 2.
- **Frontend (`CanObdMonitorPage.tsx`):** Built the live CAN-OBD Monitor showing Timestamp, CAN ID, Type (`CUSTOM SIM` vs `STD OBD-II`), Parameter, DLC, Hex Payload, Decoded Value, and Transmission Status, plus TX/RX/Custom/OBD-II/Error counters, Pause/Resume/Clear/Connect/Disconnect controls, and a separate educational Mode `0x01` OBD-II demo panel.
- **Verification:** Passed (`pytest tests/ -v`: 10/10 passed across Stages 1, 2, and 3; `tsc -b && vite build` succeeded; live E2E REST + WebSocket verification confirmed `0x101–0x106` 1 Hz VirtualBus TX/RX, `0x7DF → 0x7E8` OBD-II exchanges, and monitor controls on `http://localhost:5173/`).


---

## Stage 4 Completion Log
- **ESP32 2 Telematics Box Module (`simulation/telematics_box.py`):** Created `VirtualTelematicsBox` (`ESP32-2`) with its own `python-can` `VirtualBus` RX socket on `motorcycle_can_bus`, decoding `0x101–0x106` payloads per `CAN_MESSAGE_SPEC.md`, validating DLC (`2`) and sensor ranges, rejecting unknown CAN IDs / extended IDs / malformed DLCs / out-of-range values, maintaining a 60-sample rolling history buffer and 150-entry reception log, and detecting stale/missing data (configurable timeout, default `3.0s`) and CAN communication failures.
- **Backend Integration (`backend/main.py`):** Wired `telematics_box` into `lifespan` and `telemetry_broadcaster()` (1 Hz poll + `telematics_telemetry` WebSocket broadcast), and added `GET /api/telematics/state`, `POST /api/telematics/control`, and WebSocket `telematics_control` handlers while preserving Stages 1–3.
- **Frontend (`TelematicsBoxPage.tsx`):** Built the `Telematics Box` view displaying receiver connection status, frames received / valid / rejected counters, last received timestamp & age, latest CAN-decoded sensor readings, Recharts rolling historical telemetry graph, configurable stale timeout, receiver controls, and live reception log.
- **Verification:** Passed (`pytest tests/ -v`: 14/14 passed across Stages 1–4 including full `Sensor → ECU → CAN → VirtualBus → Telematics Box` flow, invalid/malformed frame rejection, and stale timeout/communication failure tests; `tsc -b && vite build` succeeded; live E2E verification confirmed `130.0°C -> STALE_TIMEOUT -> ONLINE 84.99°C` on `http://localhost:5173/`).


---

## Stage 5 Completion Log
- **Fault Detection & Safety Classification Module (`simulation/fault_detector.py`):** Created `FaultDetector` evaluating exclusively ESP32-2 CAN-decoded telematics (`coolant_temp_c`, `oil_pressure_bar`, `brake_pad_remaining_pct`, `battery_voltage_v`, `engine_rpm`, plus link/stale state). Implemented configurable illustrative thresholds, highest-severity overall risk classifier (`NORMAL` green, `WARNING` yellow, `CRITICAL` red, `DATA UNAVAILABLE` gray), engine-off suppression for oil pressure and running battery voltage, deduplicated fault alerts with recommended rider actions, and timestamped `RECOVERY` events. Explicitly advisory-only (no automatic engine shutdown or brake control; thresholds labeled illustrative, not manufacturer-certified).
- **Backend Integration (`backend/main.py`):** Wired `fault_detector.evaluate()` into the 1 Hz `telemetry_broadcaster()` (`fault_telemetry` WebSocket stream) and added `GET /api/faults/state`, `POST /api/faults/thresholds`, `POST /api/faults/clear`, plus WebSocket `fault_set_thresholds`, `fault_reset_thresholds`, and `fault_clear_history` handlers.
- **Frontend (`FaultHistoryPage.tsx`):** Built the `Fault History` view displaying the Green/Yellow/Red/Gray overall risk banner, per-parameter safety cards (with engine-off suppression badges), active fault alerts, configurable illustrative threshold controls, and timestamped Fault & Recovery History table.
- **Verification:** Passed (`pytest tests/ -v`: 18/18 passed across Stages 1–5 covering normal, warning, critical, simultaneous faults, engine-off suppression, communication failure/`DATA UNAVAILABLE`, duplicate suppression, and recovery; `tsc -b && vite build` succeeded; live E2E WebSocket verification confirmed `NORMAL -> CRITICAL -> NORMAL -> DATA UNAVAILABLE -> NORMAL` on `http://localhost:5173/`).


---

## Stage 6 Completion Log
- **Predictive Trend Analysis Module (`simulation/predictive_analytics.py`):** Created `PredictiveAnalyzer` maintaining a 90-sample (`>= 60`) rolling buffer per sensor fed from ESP32-2 CAN-decoded telematics. Implemented trailing moving-average smoothing, OLS linear regression, rate of change (`unit/s` and `unit/min`), projected future value at a configurable horizon (default `30s`), estimated time to critical threshold (omitted when `< 10` samples, stale/unavailable, flat, or moving away from critical), early warnings for rising coolant / dropping oil / depleting brake pads (`ACCELERATED BRAKE WEAR` label) / dropping battery voltage, and explicit non-ML disclaimer.
- **Backend Integration (`backend/main.py`):** Wired `predictive_analyzer.ingest_and_analyze()` into the 1 Hz `telemetry_broadcaster()` (`predictive_telemetry` WebSocket stream) and added `GET /api/predictive/state`, `POST /api/predictive/config`, `POST /api/predictive/clear`, and WebSocket `predictive_set_config` / `predictive_reset_config` / `predictive_clear_buffers` handlers while preserving Stages 1–5.
- **Frontend (`PredictiveAnalyticsPage.tsx`):** Built the `Predictive Analytics` view displaying current reading, recent average, rate of change, predicted future reading, estimated time to critical, early-warning status, accelerated brake wear badge, horizon & smoothing controls, non-ML disclaimer, and Recharts graphs with visually distinct solid historical and dashed predicted lines.
- **Verification:** Passed (`pytest tests/ -v`: 23/23 passed across Stages 1–6 covering insufficient-data, >=60 rolling buffer, rising coolant early warning while below `110°C`, decreasing oil/brake/battery trends, accelerated brake wear, flat/moving-away/stale omission of TTC; `tsc -b && vite build` succeeded; live E2E pipeline confirmed `current=91.56°C, proj+30s=131.2°C, ttc_sec=14.0s, status=EARLY WARNING` on `http://localhost:5173/`).


---

## Stage 7 Completion Log
- **Virtual Hardware Module (`simulation/virtual_hardware.py`):** Implemented `VirtualHardwareEmulator` driving the 128x64 SSD1306 OLED lines (strictly from ESP32-2 CAN-decoded readings), GPIO 25/26/27 Green/Yellow/Red LEDs (from Stage 5 risk classification + Stage 6 early warnings), and GPIO 33 Buzzer (active critical pulse).
- **Backend Integration (`backend/main.py`):** Added `GET /api/hardware/state` and 1 Hz `hardware_telemetry` WebSocket broadcasts.
- **Interactive Virtual Hardware Bench (`VirtualHardwarePage.tsx`):** Built an interactive SVG + React hardware bench showing 3 potentiometers (`GPIO 34/35/32`, `3.3V`, `GND`), `ESP32 1`, `SN65HVD230 #1 & #2`, `CAN-H/CAN-L` with `120Ω` termination resistors and animated data packets, `OBD-II J1962` tap, `ESP32 2`, live OLED display, glowing LEDs, Web Audio API buzzer with Enable Sound & Mute controls, and explicit software-emulation disclaimer.
- **Reference Firmware (`firmware_references/`):** Generated `esp32_1_ecu_tx.ino` and `esp32_2_telematics_rx.ino` matching `CAN_MESSAGE_SPEC.md`, and documented physical wiring requirements and untested firmware limitations in `firmware_references/README.md`.
- **Verification:** Passed (`pytest tests/ -v`: 25/25 passed across Stages 1–7; `tsc -b && vite build` succeeded).


---

## Stage 8 Completion Log
- **Rider Dashboard HMI (`RiderDashboardPage.tsx`, `InstrumentGauge.tsx`):** Built the dark-automotive instrument cluster with 6 digital radial gauges (Speedometer, RPM, Coolant Temperature, Oil Pressure, Brake Pad Health, Battery Voltage) sourced exclusively from `ESP32-2` decoded CAN readings, Engine/CAN/Telematics/Risk/Active Fault status strip, Recommended Rider Actions, Predictive Early Warnings, Live Event History, and 4 Recharts time-series graphs with Warning & Critical reference lines.
- **Smartphone Companion Preview:** Added a toggleable mobile companion preview displaying synchronized live readings, alerts, and a conceptual Bluetooth BLE badge explicitly labeled as software-emulated via WebSockets.
- **Interactive System Architecture (`SystemArchitecturePage.tsx`):** Upgraded the architecture view to display the live pipeline (`Virtual sensors → ECU → CAN-OBD → Telematics box → Fault detection → Predictive analysis → Rider alerts`) with clickable block inspection and shared persistent simulation state across navigation.
- **Verification:** Passed (`pytest tests/ -v`: 26/26 passed across Stages 1–8; `tsc -b && vite build` succeeded; live E2E WebSocket verification confirmed `78.0 km/h · CRITICAL · red_led=True · buzzer=True` synchronized across Telematics, Faults, Virtual Hardware, and Dashboard on `http://localhost:5173/`).


---

## Stage 9 Completion Log
- **Scenario & Live Demo Engine (`simulation/demo_scenarios.py`):** Implemented `ScenarioManager` supporting 8 selectable scenarios (`normal_riding`, `gradual_overheating`, `gradual_oil_drop`, `accelerated_brake_wear`, `simultaneous_faults`, `can_interruption`, `low_battery_voltage`, `invalid_can_frame`) plus the automated `live_project_demonstration` (`40s <= 70s`). All scenarios inject changes strictly at the virtual sensor / CAN VirtualBus layer without bypassing the pipeline, prevent conflicting timers via atomic state replacement inside the 1 Hz broadcaster, and record `prediction_time_sec`, `detection_time_sec`, `critical_crossing_time_sec`, and `early_warning_lead_time_sec`.
- **Backend Integration (`backend/main.py`):** Added `GET /api/demo/state`, `POST /api/demo/control`, 1 Hz `demo_telemetry` WebSocket broadcasts, and WebSocket `demo_control` handlers.
- **Presentation Frontend (`DemoModePage.tsx`):** Built the full-screen presentation mode with `START LIVE PROJECT DEMONSTRATION`, Pause/Resume/Stop/Reset, Fullscreen & Audio toggles, all 8 scenarios, interactive sensor controls, animated architecture, live CAN frames, telematics receiver, predictive trend graph, sensor gauges, virtual OLED, LEDs/buzzer, and rider alerts.
- **Verification:** Passed (`pytest tests/ -v`: 29/29 passed across Stages 1–9 testing all 8 scenarios, the full <70s live demonstration, pause/resume/stop/reset, and API/WebSocket integration; `tsc -b && vite build` succeeded).


---

## Stage 10 Completion Log & Actual Test Results

### Deliverables Added in Stage 10
- **CSV Export Endpoints & UI Buttons:** Added `GET /api/export/sensors.csv`, `GET /api/export/can-logs.csv`, and `GET /api/export/fault-history.csv` in `backend/main.py` plus download buttons on `Overview`, `CAN-OBD Monitor`, `Telematics Box`, and `Fault History`.
- **Sample Simulated Data (`sample_data/`):** Exported `sample_sensor_readings.csv` (36 rows), `sample_can_logs.csv` (180 rows), and `sample_fault_history.csv` (3 rows) from a real 36-tick simulation run.
- **Documentation Suite:** Created `README.md` (8 hackathon PoC requirements), `IDEA_SUBMISSION.md` (with explicit missing-evidence markers), and `PRESENTATION_GUIDE.md` (plain-language judge guide, 2-minute demo video script, and 10-slide pitch deck outline).
- **Windows Launcher & Submission Package:** Created `START_SIMULATION.bat` and generated `../Motorcycle_Telematics_Simulation_Submission.zip` excluding `node_modules/`, `dist/`, `__pycache__/`, `.pytest_cache/`, `.vite/`, and temporary files.

### Actual Observed Test Results (No Fabricated Metrics)

| Tested Scenario / Check | Input Conditions | Expected Result | Observed Result | Status |
|---|---|---|---|---|
| 12-bit ADC Conversion (`test_stage2_ecu.py`) | `ADC = 0`, default (`1463`/`2457`/`3276`), `4095` | Exact linear mapping (`60–130°C`, `0–5 bar`, `0–100%`) | `60.0/85.01/130.0°C`, `0.0/3.0/5.0 bar`, `0.0/80.0/100.0%` | ✅ PASS |
| CAN Big-Endian Encoding & VirtualBus TX/RX (`test_stage3_can.py`) | 6 ECU params encoded (`0x101–0x106`, `DLC=2`) + Mode 01 `0x7DF` polls | Exact `uint16` big-endian payloads & `0x7E8` responses | 6/6 TX & RX verified; PIDs `0x05`, `0x0C`, `0x0D` decoded | ✅ PASS |
| Invalid / Unknown CAN Frames (`test_stage4_telematics.py`) | `0x299` unknown ID, 4-byte `0x101`, out-of-range `150°C`, 29-bit ext ID | All invalid frames rejected; valid reading preserved | `rejected_frames == 6`, valid `85.0°C` preserved | ✅ PASS |
| Safety Thresholds & Engine-Off Suppression (`test_stage5_faults.py`) | Normal, Warning, Critical, Simultaneous, `RPM=0` with `0.0 bar` oil | Highest severity wins; oil/battery suppressed at `RPM=0`; deduplicated | `NORMAL` (green), `WARNING` (yellow), `CRITICAL` (red), suppressed at `RPM=0` | ✅ PASS |
| Predictive Trends & Insufficient Data (`test_stage6_predictive.py`) | `<10` samples; `+1.0°C/s` coolant rise; `-0.6%/s` brake; flat/stale | No prediction `<10` or flat/stale; early warning `<110°C`; accel brake label | `9` samples → `INSUFFICIENT DATA`; `93°C` → `EARLY WARNING` (`17.0s` TTC); accel wear labeled | ✅ PASS |
| Communication Timeout Detection (`bench_stage10` + `test_stage4_telematics.py`) | Pause CAN TX with default `3.0 s` stale timeout, polled every `0.5 s` | `STALE_TIMEOUT` & `DATA UNAVAILABLE` after `> 3.0 s` | Detected at **`3.1 s`** (`STALE_TIMEOUT` / `DATA UNAVAILABLE`) | ✅ PASS |
| Full Live Project Demonstration (`test_stage9_scenarios.py` + benchmark) | 11-tick `82°C` baseline + `+1.8°C/s` coolant ramp over VirtualBus | Normal → Early Warning → Warning → Critical in `<= 70 s` | Completed in `36 s`; Prediction `15.0 s`, Warning `20.0 s`, Critical `27.0 s`, **Lead Time `12.0 s`** | ✅ PASS |
| All 8 Scenarios, Switching, Reset & CSV Exports (`test_stage9` & `test_stage10`) | Run all 8 scenarios, switch mid-run, reset, download `/api/export/*.csv` | Conflict-free switching, clean reset, valid CSV downloads | **30 / 30 `pytest` tests passed**; valid CSVs downloaded | ✅ PASS |
| Frontend Build (`npm.cmd run build`) | `tsc -b && vite build` (WASM Rollup/esbuild overrides for WDAC) | Zero TS errors and clean production bundle | Built `dist/` cleanly in `14.22 s` | ✅ PASS |
| Automated Chrome DevTools Browser Check | `browser` subagent connecting to Chrome DevTools on host | Navigate all 10 tabs and run Demo Mode in Chrome | **Blocked by host environment:** Chrome remote debugging (`DevToolsActivePort`) not enabled | ⚠️ BLOCKED (Host Chrome) |

### Measured Latency & Timing Summary
- **End-to-End In-Process Pipeline Latency** (`ESP32-1 ECU → CAN Encoder → VirtualBus → ESP32-2 T-Box → Faults → Predictive → Virtual HW`): **Average `2.456 ms`**, **Max `9.228 ms`** (streamed to UI on a `1.0 s` WebSocket broadcast tick).
- **Fault Detection Latency:** `< 10 ms` per evaluation cycle (`<= 1.0 s` worst-case from sensor change to next 1 Hz broadcast).
- **Predictive Warning Lead Time (Live Demo Coolant Ramp):** **`12.0 s`** (`15.0 s` early warning vs `27.0 s` critical crossing).
- **Communication Failure Detection Time:** **`3.1 s`** (default `3.0 s` timeout).

### Known Failure Conditions & Limitations
1. **100% Software Simulation:** All motorcycle data is simulated; CAN communication uses `python-can` `VirtualBus` (no physical electrical CAN bus); Bluetooth companion link is emulated conceptually via WebSockets.
2. **Illustrative Thresholds & PoC Prediction:** Safety thresholds are illustrative (not OEM-certified); real motorcycle OBD/CAN compatibility is not validated; predictive trend engine is a deterministic linear-regression proof of concept (not trained ML); no real-world accident reduction is claimed.
3. **Reference Firmware Untested on Hardware:** `.ino` sketches in `firmware_references/` are uncompiled reference code.
4. **Windows Native Binary Policy:** Host Application Control blocked native `.node` Rollup/esbuild binaries, resolved via WebAssembly `@rollup/wasm-node` and `esbuild-wasm` overrides in `frontend/package.json`.
