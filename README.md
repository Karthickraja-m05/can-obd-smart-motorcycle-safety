# CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System

**Hackathon Theme:** Protecting Two-Wheeler Riders and Pedestrians  
**Submission Type:** Card 02 — Software Proof of Concept (100% Software Simulation + ESP32 Reference Firmware & Bench Architecture)  
**Live Interactive Web App (Vercel):** https://can-obd-smart-motorcycle-safety.vercel.app/  
**Live Backend API & Swagger (Render):** https://can-obd-smart-motorcycle-safety.onrender.com/docs *(note: free-tier Render instance may take ~30–50s to wake on first load after inactivity)*  
**GitHub Repository:** https://github.com/Karthickraja-m05/can-obd-smart-motorcycle-safety  

> **Honest Scope & Simulation Notice (For Evaluators)**  
> This Proof of Concept is a **100% software-emulated system** built to run reliably on any standard Windows/Linux/macOS laptop with **zero physical hardware required**. All motorcycle sensor readings are simulated, CAN communication uses `python-can` `VirtualBus` (no physical electrical CAN signaling), Bluetooth companion connectivity is conceptually emulated via WebSockets, fault thresholds are illustrative demonstration values (not OEM-certified), real motorcycle CAN/OBD compatibility has not been validated, the predictive engine is a deterministic moving-average + linear-regression proof of concept (not a trained ML model), and no real-world accident reduction has been demonstrated.

---

## Quick Evaluator Guide (Alignment with Marking Criteria)

| Marking Criterion | Weight | How This PoC Addresses It | Where to Verify in Repo |
|---|---|---|---|
| **Road Safety Impact** | **25%** | Targets thermal failure, oil-pressure loss, accelerated brake pad wear, and charging loss *before* roadside breakdown or degraded stopping near pedestrians (`12.0 s` measured early-warning lead time in simulated thermal ramp; fail-safe `DATA UNAVAILABLE` instead of false green). | [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md), [`simulation/fault_detector.py`](simulation/fault_detector.py), [`simulation/predictive_analytics.py`](simulation/predictive_analytics.py) |
| **Proof of Concept (Software)** | **20%** | Reproducible 10-stage full-stack app (`FastAPI` + `python-can VirtualBus` + `React/TS/Vite` + `Recharts`), `30/30` passing automated `pytest` tests, CSV data exports, sample datasets, and 1-click Windows launcher. | [`START_SIMULATION.bat`](START_SIMULATION.bat), [`tests/`](tests/), [`sample_data/`](sample_data/) |
| **Novelty & Innovation** | **10%** | Strict architectural decoupling (`ESP32-1` and `ESP32-2` communicate *only* via `VirtualBus` CAN frames); fail-safe stale detection (`3.1 s`); explainable non-ML trend alerts; interactive SVG hardware bench + Web Audio buzzer. | [`simulation/telematics_box.py`](simulation/telematics_box.py), [`frontend/src/pages/VirtualHardwarePage.tsx`](frontend/src/pages/VirtualHardwarePage.tsx) |
| **Technical Soundness** | **10%** | Documented big-endian `uint16` CAN protocol (`0x101–0x106`) + separate educational Mode `0x01` OBD-II (`0x7DF`/`0x7E8`), DLC/range validation, engine-off fault suppression, deduplicated alerts & recovery logs. | [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md), [`simulation/can_obd.py`](simulation/can_obd.py) |
| **Problem & Evidence** | **10%** | Sharply scoped two-wheeler + pedestrian mechanical/brake-degradation problem; transparently marks missing regional accident/field evidence for later pilot completion without fabricating stats. | [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md) (Section 7) |
| **Feasibility & Pilot Readiness** | **10%** | Advisory-only design (no intrusive engine/brake actuation); estimated ~$24–$33 USD bench BOM; matching uncompiled ESP32 TWAI reference `.ino` sketches & wiring specs ready for bench porting. | [`firmware_references/`](firmware_references/) |
| **Demo Video** | **10%** | Built-in **70-second Live Project Demonstration** (`Demo Mode` page) + structured 2-minute script (`20s` problem + `70s` software demo + `30s` impact/next steps). | [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md), [`frontend/src/pages/DemoModePage.tsx`](frontend/src/pages/DemoModePage.tsx) |
| **Scalability & Cost** | **5%** | Low-cost microcontroller + CAN transceiver architecture applicable across commuter two-wheelers once OEM DBCs are validated. | Section 5 below & [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md) |

---

## 1. Theme and Problem
- **Theme:** **Protecting Two-Wheeler Riders and Pedestrians**.
- **Problem Definition:** Two-wheeler riders lack the protective cabin of four-wheel vehicles and share dense urban streets and pedestrian crossings. When critical faults develop during a ride—such as **accelerated brake pad wear**, **engine overheating**, **oil-pressure drop**, or **charging voltage failure**—most commuter motorcycles provide either no early warning or only a late warning light after damage or braking loss has already begun. Sudden breakdowns or degraded stopping distance in mixed traffic put both the rider and nearby pedestrians at immediate risk.

---

## 2. Solution Overview
This system is an end-to-end **smart motorcycle telematics, fault classification, and predictive trend-monitoring simulation** designed around two separated embedded node models (`ESP32-1` ECU and `ESP32-2` Telematics Box) communicating over a software CAN bus:

- **Who Uses It:**
  - **Two-Wheeler Riders:** Receive plain-language early warnings, recommended actions, and unmistakable visual/audible alerts (OLED, status LEDs, buzzer, and companion Rider Dashboard) *before* critical breakdown.
  - **Engineering Faculty, Evaluators & Fleet/Pilot Teams:** Inspect raw 12-bit ADC values, live CAN frames (`0x101–0x106` & educational `0x7DF/0x7E8`), frame rejection logs, predictive regression curves, and downloadable CSV telemetry.
- **What It Does (10 Application Views):**
  1. `Overview` — Live WebSocket health, `python-can VirtualBus` loopback probe, 10-stage progress, CSV exports.
  2. `Motorcycle ECU (ESP32-1)` — 3 interactive rotary potentiometers (`GPIO 34/35/32`, 12-bit ADC `0–4095`), secondary ride parameters (`0–160 km/h`, `0–12000 RPM`, `9–15 V`), Start/Stop/Reset, live Serial Monitor.
  3. `CAN-OBD Monitor` — Live `0x101–0x106` custom broadcast table + separate educational Mode `0x01` OBD-II (`0x7DF → 0x7E8`) demo + Pause/Resume/Clear/Connect/Disconnect controls.
  4. `Telematics Box (ESP32-2)` — Isolated CAN receiver decoding strictly from `VirtualBus`, rejecting malformed/unknown frames, detecting `3.0 s` stale timeouts, and plotting a 60-sample rolling history.
  5. `Predictive Analytics` — Moving-average smoothing + linear-regression trend estimation (`>=10` samples required, default `30 s` horizon), Time-to-Critical estimates, and `ACCELERATED BRAKE WEAR` labeling.
  6. `Virtual Hardware` — Interactive SVG schematic (`ESP32-1`, `SN65HVD230 #1 & #2`, `CAN-H/L` + `120 Ω` ends, `OBD-II` tap, `ESP32-2`, animated CAN packets, live SSD1306 OLED, Green/Yellow/Red LEDs, Web Audio buzzer with Enable/Mute).
  7. `Rider Dashboard` — Dark-automotive digital gauges, 4 thresholded Recharts graphs, and mobile-responsive **Smartphone Companion Preview** (conceptual BLE, WebSocket-emulated).
  8. `Demo Mode` — 8 selectable fault scenarios + one-click **`START LIVE PROJECT DEMONSTRATION`** (`< 70 s` automated showcase with recorded lead-time metrics).
  9. `Fault History` — Green / Yellow / Red / `DATA UNAVAILABLE` risk classifier, engine-off suppression, configurable thresholds, deduplicated fault & recovery log.
  10. `System Architecture` — Live clickable block-by-block inspector across the entire pipeline.

---

## 3. How It Works

### System Block Diagram (Proposed Hardware Prototype & Bench Simulator)
![System Block Diagram — CAN-OBD Smart Motorcycle Telematics & Predictive Safety System](docs/images/architecture_block_diagram.jpg)

> *Note: **Option A (Real Motorcycle)** represents the future field-integration concept; **Option B (ECU Simulator)** is what this repository emulates 100% in software using virtual potentiometers, ESP32-1/2 node models, and `python-can VirtualBus`.*

### End-to-End Software Simulation Pipeline
```text
┌─────────────────────────┐     12-bit ADC (0–4095)     ┌──────────────────────────────┐
│   Virtual Sensors       │ ──────────────────────────► │  ESP32-1 Virtual ECU         │
│  Coolant, Oil, Brake,   │   GPIO 34, 35, 32 + Ride    │  1 Hz Telemetry & Serial Log │
│  Speed, RPM, Voltage    │                             └──────────────┬───────────────┘
└─────────────────────────┘                                            │ 0x101–0x106 (DLC=2, Big-Endian)
                                                                       ▼
┌─────────────────────────┐     python-can VirtualBus   ┌──────────────────────────────┐
│  ESP32-2 Telematics Box │ ◄────────────────────────── │  CAN-OBD VirtualBus Layer    │
│  DLC & Range Validator  │   Channel: motorcycle_can_bus│  + Mode 01 OBD-II (0x7DF/7E8)│
│  3s Stale Timeout Check │                             └──────────────────────────────┘
└────────────┬────────────┘
             │ Validated CAN-Decoded Readings Only (No UI Bypass)
             ├──────────────────────────────────────────────────────┐
             ▼                                                      ▼
┌─────────────────────────────────┐                    ┌─────────────────────────────────┐
│  Fault Detection & Risk Engine  │                    │  Predictive Trend Analyzer      │
│  Green / Yellow / Red /         │                    │  90-Sample Buffer (>=10 min)    │
│  DATA UNAVAILABLE + Recoveries  │                    │  Moving Avg + OLS Regression    │
└────────────┬────────────────────┘                    └────────────────┬────────────────┘
             │                                                          │
             └──────────────────────────┬───────────────────────────────┘
                                        ▼
             ┌────────────────────────────────────────────────────┐
             │  Virtual Hardware (OLED, LEDs, Web Audio Buzzer)   │
             │  & Dark-Automotive Rider Dashboard / Demo Mode     │
             └────────────────────────────────────────────────────┘
```

### CAN Message Protocol Summary (See [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md))
- **Custom Demonstration Broadcasts (`DLC = 2`, Unsigned 16-bit Big-Endian):**
  - `0x101` Coolant Temperature (`× 100`, `60.00–130.00 °C`)
  - `0x102` Engine Oil Pressure (`× 100`, `0.00–5.00 bar`)
  - `0x103` Brake Pad Remaining (`× 100`, `0.00–100.00 %`)
  - `0x104` Vehicle Speed (`× 100`, `0.00–160.00 km/h`)
  - `0x105` Engine RPM (`× 1` integer, `0–12000 RPM`)
  - `0x106` Battery Voltage (`× 100`, `9.00–15.00 V`)
- **Separate Educational OBD-II Mode `0x01` Poll (`0x7DF → 0x7E8`, `DLC = 8`):** PID `0x05` (Coolant `A - 40`), PID `0x0C` (RPM `(256A + B)/4`), PID `0x0D` (Speed `A`). Clearly separated from custom IDs; no universal motorcycle compatibility claimed.

---

## 4. Setup and Run

### Prerequisites
- **Python 3.10+** (`python -m pip`)
- **Node.js 20+** (`npm.cmd` on Windows PowerShell)

### Option A: One-Click Windows Launch
Run [`START_SIMULATION.bat`](START_SIMULATION.bat) inside `Motorcycle_Telematics_Simulation\`. It starts both servers and opens **http://localhost:5173/** automatically.

### Option B: Manual Startup Commands
1. **Start Backend (`FastAPI` + `WebSocket` + `VirtualBus`):**
   ```powershell
   cd Motorcycle_Telematics_Simulation
   python -m pip install -r backend/requirements.txt
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
2. **Start Frontend (`React` + `TypeScript` + `Vite`):**
   ```powershell
   cd Motorcycle_Telematics_Simulation/frontend
   npm.cmd install
   npm.cmd run dev -- --host 127.0.0.1 --port 5173
   ```
3. **Open in Browser:** **http://localhost:5173/**
4. **Run Automated Verification Suite (`pytest` + Frontend Build):**
   ```powershell
   cd Motorcycle_Telematics_Simulation
   python -m pytest tests/ -v
   cd frontend
   npm.cmd run build
   ```

### 60-Second Judge Walkthrough (In the Running App)
1. Open **http://localhost:5173/** → confirm `WS LIVE` and `ONLINE` on **Overview**.
2. Click **08. Demo Mode** → click **`START LIVE PROJECT DEMONSTRATION`** (runs in ~36–40 seconds: Normal baseline → Developing thermal fault → Predictive Early Warning → Warning → Critical OLED/LED/Buzzer alerts) and inspect the recorded **Early-Warning Lead Time**.
3. Click **06. Virtual Hardware** → enable sound, rotate Potentiometer 1 (`GPIO 34`), and watch animated CAN packets, OLED lines, LEDs, and buzzer respond.
4. Click **07. Rider Dashboard** or **01. Overview** → inspect thresholded graphs, Smartphone Companion Preview, and download CSV exports.

---

## 5. Data or Components (Including Estimated Hardware Cost)

### Software Datasets & Sample Exports
- All runtime telemetry is generated live by the virtual ECU and transmitted over `python-can VirtualBus`.
- Sample exported CSV files from a 36-tick live demonstration run are included in [`sample_data/`](sample_data/):
  - [`sample_data/sample_sensor_readings.csv`](sample_data/sample_sensor_readings.csv) (`36` decoded CAN telemetry rows)
  - [`sample_data/sample_can_logs.csv`](sample_data/sample_can_logs.csv) (`180` captured CAN frames)
  - [`sample_data/sample_fault_history.csv`](sample_data/sample_fault_history.csv) (`3` fault/transition records)
- Live CSV exports are available anytime via `/api/export/sensors.csv`, `/api/export/can-logs.csv`, and `/api/export/fault-history.csv`.

### Proposed Bench Hardware BOM (Estimated Cost — Reference Only, Unbuilt)
Reference ESP32 Arduino sketches matching `CAN_MESSAGE_SPEC.md` are stored in [`firmware_references/`](firmware_references/) ([`esp32_1_ecu_tx.ino`](firmware_references/esp32_1_ecu_tx/esp32_1_ecu_tx.ino), [`esp32_2_telematics_rx.ino`](firmware_references/esp32_2_telematics_rx/esp32_2_telematics_rx.ino), and [`firmware_references/README.md`](firmware_references/README.md)).

| Proposed Component | Qty | Role in Proposed Bench Build | Est. Cost (USD) | Est. Cost (INR) |
|---|---:|---|---:|---:|
| ESP32 DevKit V1 | 2 | Node 1 (ECU TX) & Node 2 (T-Box RX) | $12.00 – $16.00 | ₹1,000 – ₹1,400 |
| SN65HVD230 3.3V CAN Transceiver | 2 | CAN-H / CAN-L differential interface | $4.00 – $6.00 | ₹360 – ₹500 |
| 10 kΩ Rotary Potentiometers | 3 | Analog sensor bench inputs (GPIO 34/35/32) | $1.50 | ₹120 |
| 0.96" SSD1306 I2C OLED (128×64) | 1 | Local rider display (GPIO 21/22) | $3.00 – $4.00 | ₹250 – ₹350 |
| LEDs (G/Y/R) + Resistors + Piezo Buzzer | 1 set | GPIO 25/26/27 LEDs & GPIO 33 alert buzzer | $1.50 | ₹120 |
| OBD-II J1962 Connector + 120 Ω Terminators + Breadboard/Wires | 1 set | Bench CAN tap & bus termination | $4.00 – $6.00 | ₹350 – ₹500 |
| **Estimated Total Bench Prototype Cost** | — | *Unbuilt reference estimate (excludes automotive isolation/enclosure)* | **~$26 – $35 USD** | **~₹2,200 – ₹2,990 INR** |

---

## 6. Results, Test Conditions, Measurements and Limitations

### Automated Test Summary (`python -m pytest tests/ -v`)
- **Result:** **`30 / 30 passed`** across [`tests/test_stage1_backend.py`](tests/test_stage1_backend.py) through [`tests/test_stage10_integration.py`](tests/test_stage10_integration.py).
- **Frontend Production Build (`npm.cmd run build`):** `tsc -b && vite build` succeeded cleanly (`dist/` built in `14.22 s`, zero TypeScript errors).

### Actual Measured Performance & Scenario Results
| Test / Scenario | Conditions | Observed Result | Status |
|---|---|---|---|
| End-to-End Pipeline Latency | 36-tick in-process run (`ECU → CAN → VirtualBus → T-Box → Faults → Predictive → HW`) | **Avg `2.456 ms`**, **Max `9.228 ms`** (`1 Hz` WebSocket broadcast cadence) | ✅ PASS |
| Live Project Demonstration (`< 70 s`) | 11-tick `82°C` baseline + `+1.8°C/s` coolant ramp | Early Warning at **`15.0 s`**, Warning (`≥100°C`) at **`20.0 s`**, Critical (`≥110°C`) at **`27.0 s`** → **`12.0 s` Early-Warning Lead Time** | ✅ PASS |
| Invalid / Malformed CAN Frames | Unknown ID `0x299`, 4-byte `0x101`, `150°C` out-of-range, 29-bit extended ID | All invalid frames rejected (`rejected_frames == 6`); valid `85.0°C` preserved | ✅ PASS |
| Communication Failure Detection | CAN TX paused with default `3.0 s` timeout (`0.5 s` polling) | Detected at **`3.1 s`** (`STALE_TIMEOUT` / `DATA UNAVAILABLE`, never false green) | ✅ PASS |
| Engine-Off Suppression | Engine stopped (`RPM = 0`) with `0.0 bar` oil & `11.2 V` battery | Oil/battery warnings suppressed (`NORMAL`), preventing false roadside alarms | ✅ PASS |
| CSV Exports & All 8 Scenarios | Scenario switching, reset, `/api/export/sensors.csv`, `can-logs.csv`, `fault-history.csv` | Conflict-free switching, clean reset, valid CSV downloads (`200 OK`) | ✅ PASS |

### Where It Fails / Known Limitations
1. **No Physical Hardware Validation:** All telemetry is generated in software; `python-can VirtualBus` does not simulate physical CANH/CANL voltages, EMI, or bit-level arbitration; reference `.ino` files are uncompiled and untested on silicon.
2. **No OEM Motorcycle Compatibility Claim:** Real motorcycles vary widely across proprietary CAN DBCs and K-Line/ISO 14230 protocols.
3. **Illustrative Thresholds & PoC Prediction:** Thresholds (`100/110°C`, `1.8/1.0 bar`, `30/15%`, `12/11 V`) are illustrative only; linear regression cannot predict sudden non-linear mechanical failures and requires `>= 10` samples before projecting.
4. **No Real-World Accident Reduction Evidence:** Missing field/road-trial data is explicitly flagged in [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md).
5. **Host Environment Notes:** On this Windows host, Application Control blocked native `.node` Rollup/esbuild binaries (resolved via WASM overrides in `frontend/package.json`), and Chrome DevTools remote-debugging automation was unavailable (`DevToolsActivePort` not active), so live UI verification was performed via REST/WebSocket/build checks.

---

## 7. Demo and Pitch Links
- **Demo Video (2 minutes max, Google Drive view link):** `[PLACEHOLDER — Insert Google Drive Demo Video Link Here]`
- **Pitch Deck (PDF/PPT ≤ 50 MB, Google Drive view link):** `[PLACEHOLDER — Insert Google Drive Pitch Deck Link Here]`
- **Supporting Submission Documents Included in Repository:**
  - [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md) — Card 01 Idea Submission (8 required points + explicit missing-evidence list)
  - [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md) — Card 03 (2-minute video script) & Card 04 (10-slide pitch deck outline)
  - [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md) — Complete 10-stage development & test log
  - [`PROJECT_REQUIREMENTS.md`](PROJECT_REQUIREMENTS.md) & [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md)

---

## 8. Team
**Institution:** Chennai Institute of Technology

| Name | Role |
|---|---|
| **Karthickraja** | Team Leader |
| **Bharath Raj** | Team Member |
| **Seyon Rhakesh** | Team Member |
| **Samarjith JN** | Team Member |
