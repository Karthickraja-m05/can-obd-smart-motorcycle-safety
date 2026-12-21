<div align="center">
  <img src="docs/images/header.svg" width="100%" alt="CAN-OBD Smart Motorcycle Telematics & Predictive Safety System Banner">
</div>

<br>

<div align="center">

[![Live Website](https://img.shields.io/badge/Live%20Website-can--obd--smart--motorcycle--safety.vercel.app-06b6d4?style=for-the-badge&logo=vercel&logoColor=white)](https://can-obd-smart-motorcycle-safety.vercel.app/)
[![Backend API](https://img.shields.io/badge/Backend%20Swagger-Render%20API-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://can-obd-smart-motorcycle-safety.onrender.com/docs)

![Python](https://img.shields.io/badge/Python-3.10+-blue?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI%20%7C%20WebSocket-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Frontend](https://img.shields.io/badge/Frontend-React%20%7C%20TypeScript%20%7C%20Vite-61DAFB?style=for-the-badge&logo=react&logoColor=black)
![CAN Bus](https://img.shields.io/badge/CAN%20Bus-python--can%20VirtualBus-blueviolet?style=for-the-badge)
![Tests](https://img.shields.io/badge/Pytest-30%2F30%20Passing-brightgreen?style=for-the-badge)
![Lead Time](https://img.shields.io/badge/Early%20Warning-12.0s%20Lead%20Time-success?style=for-the-badge)
![Theme](https://img.shields.io/badge/Theme-Two--Wheeler%20%26%20Pedestrian%20Safety-red?style=for-the-badge)

**🌐 Live Website:** [https://can-obd-smart-motorcycle-safety.vercel.app/](https://can-obd-smart-motorcycle-safety.vercel.app/)

</div>

---

### 🏆 Live App & Hackathon Submissions (Quick Links)
- 🌐 **[Launch Live Web App (Vercel)](https://can-obd-smart-motorcycle-safety.vercel.app/)** *(Dark Neumorphism & Light Glassmorphism UI)*
- ⚡ **[Explore Live Backend API & Swagger (Render)](https://can-obd-smart-motorcycle-safety.onrender.com/docs)** *(Free-tier instance may take ~30–50 s to wake after inactivity)*
- 📄 **[Idea Submission Document (`IDEA_SUBMISSION.md`)](IDEA_SUBMISSION.md)**
- 🎬 **[2-Minute Demo Script & 10-Slide Pitch Deck Outline (`PRESENTATION_GUIDE.md`)](PRESENTATION_GUIDE.md)**
- 🎥 **Demo Video (2 min max, Google Drive):** `[PLACEHOLDER — Insert Google Drive Demo Video Link Here]`
- 📊 **Pitch Deck (PDF/PPT ≤ 50 MB, Google Drive):** `[PLACEHOLDER — Insert Google Drive Pitch Deck Link Here]`

> [!IMPORTANT]
> **Honest Scope & Software Simulation Notice (For Evaluators)**  
> This Proof of Concept is a **100% software-emulated system** designed to run cleanly on any standard laptop with **zero physical hardware required**. All motorcycle sensor telemetry is simulated, CAN bus traffic runs over `python-can` `VirtualBus` (not electrical CAN signaling), Bluetooth companion sync is conceptually emulated over WebSockets, safety thresholds are illustrative demonstration limits (not OEM-certified), real motorcycle DBC/OBD compatibility has not been validated, the predictive engine uses deterministic moving-average + OLS linear regression (not a trained ML model), and no real-world accident reduction has been demonstrated.

---

# 📌 Project Overview

Two-wheeler riders have no protective cabin and operate in dense mixed traffic alongside pedestrians. When critical faults develop mid-ride—such as **accelerated brake pad wear**, **engine overheating**, **oil-pressure drop**, or **charging voltage failure**—most commuter motorcycles provide either no trend warning or only a late warning lamp after damage or stopping-distance loss has already begun.

This project implements an end-to-end **CAN-OBD Smart Motorcycle Telematics & Predictive Safety Monitoring Simulation** structured around two isolated embedded node models (`ESP32-1` Virtual ECU and `ESP32-2` Telematics Box) communicating strictly over a software CAN bus.

The system is engineered to balance:
* ⚡ **Low-latency telemetry (`2.456 ms` avg)** across `ECU → VirtualBus → Telematics → Safety Pipeline`
* 🔒 **Strict node isolation** (`ESP32-2` decodes exclusively from `VirtualBus` CAN frames—zero UI shortcutting)
* 📈 **Explainable predictive alerts (`12.0 s` lead time)** before reaching critical thresholds
* 🛡️ **Fail-safe uncertainty handling** (`DATA UNAVAILABLE` on `3.0 s` stale timeout, never false green)

---

# 🎯 Objectives

* Simulate realistic 12-bit ESP32 ADC (`0–4095`) motorcycle sensor acquisition across coolant, oil pressure, brake pads, speed, RPM, and battery voltage.
* Transmit custom 11-bit big-endian `uint16` CAN frames (`0x101–0x106`) alongside separate educational Mode `0x01` OBD-II requests (`0x7DF → 0x7E8`).
* Validate payload length (DLC), range bounds, unknown CAN IDs, and communication dropouts inside an independent Telematics Box receiver (`ESP32-2`).
* Detect developing hazardous trends early using smoothed moving averages and Ordinary Least Squares (OLS) linear regression without heavy black-box ML bloat.
* Deliver clear, non-intrusive advisory outputs across virtual SSD1306 OLED, G/Y/R LEDs, Web Audio buzzer, mobile-responsive Rider Dashboard, and 70-second Demo Mode.

---

# 🖼️ System Architecture & CAN-OBD Pipeline

![System Block Diagram — CAN-OBD Smart Motorcycle Telematics & Predictive Safety System](docs/images/architecture_block_diagram.jpg)

> *Note: **Option A (Real Motorcycle)** illustrates the proposed field integration concept; **Option B (ECU Simulator)** is what this repository implements 100% in software using virtual rotary potentiometers, separated ESP32-1/2 backend modules, and `python-can VirtualBus`.*

```text
Virtual Sensors (Potentiometers GPIO 34/35/32 + Speed / RPM / Battery)
        │  12-bit ADC (0–4095)
        ▼
ESP32-1 Virtual ECU (1 Hz Telemetry & Serial Monitor)
        │  Custom CAN Frames 0x101–0x106 (DLC=2, uint16 Big-Endian)
        │  + Separate Educational OBD-II Mode 01 (0x7DF -> 0x7E8)
        ▼
python-can VirtualBus (Software CAN Network)
        │
        ▼
ESP32-2 Telematics Box (Strict Frame Validator, Range Check, 3s Timeout)
        │  Validated CAN-Decoded Readings Only (Zero Bypass)
        ├──────────────────────────────┐
        ▼                              ▼
Fault Classifier                 Predictive Trend Analyzer
(Normal / Warn / Crit /          (90-Sample Buffer >= 10 min,
 DATA UNAVAILABLE + Recoveries)   Moving Avg + OLS Regression)
        └──────────────┬───────────────┘
                       ▼
Virtual Hardware (OLED, LEDs, Web Audio Buzzer) & Live Rider Dashboard / Demo Mode
```

### CAN Message Protocol Summary ([`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md))

| CAN ID | Parameter | Scaling / Encoding | Valid Range | Role |
|---|---|---|---|---|
| `0x101` | Coolant Temperature | `uint16` Big-Endian (`× 100`) | `60.00 – 130.00 °C` | Custom Demo Broadcast |
| `0x102` | Engine Oil Pressure | `uint16` Big-Endian (`× 100`) | `0.00 – 5.00 bar` | Custom Demo Broadcast |
| `0x103` | Brake Pad Remaining | `uint16` Big-Endian (`× 100`) | `0.00 – 100.00 %` | Custom Demo Broadcast |
| `0x104` | Vehicle Speed | `uint16` Big-Endian (`× 100`) | `0.00 – 160.00 km/h` | Custom Demo Broadcast |
| `0x105` | Engine RPM | `uint16` Big-Endian (`× 1`) | `0 – 12000 RPM` | Custom Demo Broadcast |
| `0x106` | Battery Voltage | `uint16` Big-Endian (`× 100`) | `9.00 – 15.00 V` | Custom Demo Broadcast |
| `0x7DF → 0x7E8` | Mode `0x01` PIDs `0x05`, `0x0C`, `0x0D` | Standard OBD-II (`DLC = 8`) | Coolant, RPM, Speed | Educational Demo Only |

---

# 🧬 Fault Scenarios & Safety Challenges Handled

The simulation includes 8 switchable scenarios propagating through the full ECU → CAN → Telematics → Safety pipeline:

---

### 🔥 Gradual Engine Overheating
Thermal ramps (`100°C` Warning, `110°C` Critical) risk sudden engine seizure or stalled traffic stoppage.  
**Handled by:** Smoothed OLS regression forecasting `Time to Critical` across a `30 s` horizon after `>= 10` valid samples, generating early warnings before critical crossing.

---

### 🛢️ Oil Pressure Drop (With Engine-Off Suppression)
Lubrication failure (`< 1.8 bar` Warning, `< 1.0 bar` Critical) threatens mechanical failure, while zero oil pressure at ignition-off causes false alarms in naive monitors.  
**Handled by:** Conditional engine-state gating (`RPM == 0` suppresses false low-oil/low-battery alarms) paired with deduplicated fault & recovery logging.

---

### 🛑 Accelerated Brake Pad Wear
Worn brake pads (`<= 30%` Warning, `<= 15%` Critical) dramatically lengthen stopping distance near urban pedestrian crossings.  
**Handled by:** Dedicated `ACCELERATED BRAKE WEAR` trend detector, Time-to-Critical estimation, and red/audible critical rider alerts on OLED + Web Audio buzzer + Smartphone Preview.

---

### 🔌 CAN Dropouts, Stale Data & Malformed Frames
Disconnected harnesses, sensor glitches, or corrupted payloads can silently freeze naive dashboards in a dangerous "NORMAL" green state.  
**Handled by:** Strict `ESP32-2` frame rejection (`DLC != 2`, unknown CAN IDs, extended IDs, out-of-range payloads) and automatic `3.0 s` stale timeout flipping status to **`DATA UNAVAILABLE`**.

---

# 📈 Results, Verification & Judge Takeaways

### Quick Evaluator Alignment (Hackathon Marking Criteria)

| Criterion | Weight | Key Contribution in This Repository | Reference |
|---|---|---|---|
| **Road Safety Impact** | **25%** | `12.0 s` simulated thermal early-warning lead time; fail-safe `DATA UNAVAILABLE` state; advisory rider alerts protecting riders & pedestrians. | [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md) |
| **Proof of Concept** | **20%** | Full-stack 10-page interactive app (`FastAPI` + `python-can` + `React/TS/Vite` + `Recharts`), `30/30` tests, CSV exports, Dark Neumorphism & Light Glassmorphism themes. | [`START_SIMULATION.bat`](START_SIMULATION.bat), [`tests/`](tests/) |
| **Novelty & Innovation** | **10%** | Strict `VirtualBus` isolation between `ESP32-1` and `ESP32-2`; live SVG bench with animated packets + SSD1306 OLED + Web Audio buzzer. | [`VirtualHardwarePage.tsx`](frontend/src/pages/VirtualHardwarePage.tsx) |
| **Technical Soundness** | **10%** | Documented big-endian protocol, separate Mode `0x01` OBD-II demo, alert deduplication & recovery event tracking. | [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md) |
| **Problem & Evidence** | **10%** | Clearly bounded problem; transparent list of missing real-world field/crash evidence for future pilot studies (zero fabricated metrics). | [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md) |
| **Feasibility & Cost** | **10%** | Non-intrusive monitoring (no brake/throttle actuation); ~$26–$35 USD (~₹2,200–₹2,990 INR) bench BOM + reference ESP32 `.ino` sketches. | [`firmware_references/`](firmware_references/) |
| **Demo Video & Pitch** | **10%** | Built-in `< 70 s` automated **`START LIVE PROJECT DEMONSTRATION`** + 2-minute script & 10-slide outline. | [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md), [`DemoModePage.tsx`](frontend/src/pages/DemoModePage.tsx) |
| **Scalability** | **5%** | Portable microcontroller + transceiver architecture extendable across commuter fleets upon OEM DBC validation. | [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md) |

### 1. Headline Measured Results

| Test / Scenario | Conditions Tested | Observed Result | Outcome |
|---|---|---|---|
| **Automated Test Suite** (`pytest`) | Stages 1–10 unit & integration tests (`python -m pytest tests/ -v`) | **`30 / 30` tests passing** (`6.10 s`) | ✅ PASS |
| **End-to-End Pipeline Latency** | 36-tick run (`ECU → CAN → VirtualBus → T-Box → Faults → Predictive`) | **Avg `2.456 ms`**, **Max `9.228 ms`** (`1 Hz` WS loop) | ✅ PASS |
| **Automated 70s Live Demo** | 11-tick `82°C` baseline + `+1.8°C/s` coolant ramp | Early Warn **`15.0 s`**, Warn **`20.0 s`**, Crit **`27.0 s`** → **`12.0 s` lead time** | ✅ PASS |
| **Malformed / Invalid CAN Rejection** | Unknown `0x299`, 4-byte `0x101`, `150°C` out-of-range, 29-bit extended ID | **6/6 invalid frames rejected** (`85.0°C` valid state preserved) | ✅ PASS |
| **Communication Failure Detection** | CAN TX paused with `3.0 s` timeout (`0.5 s` check cadence) | Detected in **`3.1 s`** (`STALE_TIMEOUT` → `DATA UNAVAILABLE`) | ✅ PASS |
| **Engine-Off Suppression** | Engine stopped (`RPM = 0`) with `0.0 bar` oil & `11.2 V` battery | Inappropriate oil/battery alarms suppressed (`NORMAL`) | ✅ PASS |
| **Frontend Production Build** | TypeScript check + Vite WASM build (`tsc -b && vite build`) | Clean bundle built in **`5.40 s`** (zero TS errors) | ✅ PASS |

### 2. Key Takeaways for Judges

1. **Zero Data Bypass Between ECU and Dashboard:** Every single gauge, OLED line, LED color, fault banner, and predictive curve originates from CAN frames decoded by `ESP32-2`.
2. **12.0-Second Predictive Lead Time Without ML Hallucinations:** Detrended smoothed OLS regression yields explainable slopes (`°C/s`, `bar/s`, `%/s`, `V/s`) and abstains when samples `< 10`, stale, flat, or recovering.
3. **Resilient Against Bus Dropouts & Corrupt Payloads:** Disconnecting CAN transmission cleanly transitions the cockpit to `DATA UNAVAILABLE` in `3.1 s` rather than showing misleading green metrics.
4. **Modern Dual-Theme Cockpit UI:** Includes smooth morphing between **Dark Neumorphism** (`#0F1115`, soft raised/inset controls, purple/cyan glow) and **Light Glassmorphism** (frosted blur VisionOS aesthetic) with `localStorage` persistence and 3D tilt depth.

### 3. Where It Fails / Known Limitations
- **Software-Only Validation:** `python-can VirtualBus` does not simulate physical CAN-H/CAN-L electrical levels, bus arbitration collisions, or automotive EMI; included `.ino` sketches are reference code only.
- **No Universal OEM DBC Support:** Production motorcycles vary across proprietary CAN mappings and K-Line/ISO 14230 buses.
- **Linear Trend Simplification:** OLS regression cannot anticipate sudden step failures (e.g., burst coolant hose) and requires `>= 10` samples before predicting.
- **Missing Field Trial Evidence:** Regional accident reduction and on-bike mileage metrics remain uncollected and are explicitly listed in [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md).

---

# 💰 Proposed Bench Hardware BOM & Software Datasets

- **Included Sample Exports ([`sample_data/`](sample_data/)):** `sample_sensor_readings.csv` (`36` rows), `sample_can_logs.csv` (`180` frames), `sample_fault_history.csv` (`3` records), plus live `/api/export/*.csv` endpoints.
- **Reference Firmware ([`firmware_references/`](firmware_references/)):** Uncompiled Arduino sketches [`esp32_1_ecu_tx.ino`](firmware_references/esp32_1_ecu_tx/esp32_1_ecu_tx.ino) & [`esp32_2_telematics_rx.ino`](firmware_references/esp32_2_telematics_rx/esp32_2_telematics_rx.ino).

| Proposed Component | Qty | Role in Proposed Bench Build | Est. Cost (USD) | Est. Cost (INR) |
|---|---:|---|---:|---:|
| ESP32 DevKit V1 | 2 | Node 1 (ECU TX) & Node 2 (T-Box RX) | $12.00 – $16.00 | ₹1,000 – ₹1,400 |
| SN65HVD230 3.3V CAN Transceiver | 2 | CAN-H / CAN-L differential interface | $4.00 – $6.00 | ₹360 – ₹500 |
| 10 kΩ Rotary Potentiometers | 3 | Analog sensor inputs (GPIO 34/35/32) | $1.50 | ₹120 |
| 0.96" SSD1306 I2C OLED (128×64) | 1 | Local rider alert display (GPIO 21/22) | $3.00 – $4.00 | ₹250 – ₹350 |
| G/Y/R LEDs + Resistors + Piezo Buzzer | 1 set | GPIO 25/26/27 LEDs & GPIO 33 buzzer | $1.50 | ₹120 |
| OBD-II J1962 + 120 Ω Terminators + Wires | 1 set | Bench CAN tap & bus termination | $4.00 – $6.00 | ₹350 – ₹500 |
| **Estimated Total Bench Prototype Cost** | — | *Unbuilt reference estimate (excludes automotive enclosure/isolation)* | **~$26 – $35 USD** | **~₹2,200 – ₹2,990 INR** |

---

# 🚀 1-Minute Reviewer Quickstart

Verify the end-to-end simulation and automated test suite locally on Windows/Linux/macOS (`Python 3.10+`, `Node.js 20+`).

<details open>
<summary><b>Setup, Run & 60-Second Judge Walkthrough</b></summary>
<br>

**Option A — One-Click Windows Launch**
```powershell
# Inside Motorcycle_Telematics_Simulation/
.\START_SIMULATION.bat
```

**Option B — Manual Startup (Backend + Frontend)**
```powershell
# 1. Start FastAPI + WebSocket + python-can VirtualBus backend
cd Motorcycle_Telematics_Simulation
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# 2. Start React + TypeScript + Vite frontend (new terminal)
cd Motorcycle_Telematics_Simulation/frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173
```

**Run Automated Tests & Production Build**
```powershell
cd Motorcycle_Telematics_Simulation
python -m pytest tests/ -v
# Expected: 30 passed

cd frontend
npm.cmd run build
```

**60-Second Judge Walkthrough (In App at `http://localhost:5173/` or Live Vercel URL)**
1. Open **01. Overview** → verify `WS LIVE` and toggle **Dark Neu / Light Glass** in the top-right bar.
2. Open **08. Demo Mode** → click **`START LIVE PROJECT DEMONSTRATION`** to run the full baseline → trend warning → critical alert showcase under `70 s`.
3. Open **06. Virtual Hardware** → enable sound, rotate Potentiometer 1 (`GPIO 34`), and observe live CAN packets, SSD1306 OLED, LEDs, and buzzer.
4. Open **07. Rider Dashboard** or **03. CAN-OBD Monitor** → inspect Smartphone Preview, live `0x101–0x106` frames, educational Mode `0x01` OBD-II polling, and CSV exports.

</details>

---

# 🎥 Demo Video

A full walk-through demonstrating live CAN frame transmission, `ESP32-2` frame rejection, 12-second predictive early-warning lead time, interactive virtual hardware outputs, and dual-theme rider dashboard is scripted in [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md).

<div align="center">
  <img src="docs/images/architecture_block_diagram.jpg" alt="CAN-OBD Motorcycle Telematics Architecture & Demo Preview" width="680">
  <p><i>Demo Video Link: <code>[PLACEHOLDER — Insert Google Drive Demo Video Link Here]</code></i></p>
</div>

---

# 📋 Submission Checklist & Team

### Artifact Checklist

| Required Item | Artifact Location | Description |
|---|---|---|
| **1. Idea Submission** | [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md) | Theme, problem definition, novelty, safety impact & missing evidence log. |
| **2. Presentation & Script** | [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md) | 2-minute demo video script + 10-slide pitch deck outline. |
| **3. Protocol Spec** | [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md) | Custom `0x101–0x106` encoding & educational OBD-II Mode `0x01` spec. |
| **4. Simulation Modules** | [`simulation/`](simulation/) | Virtual ECU, VirtualBus CAN-OBD, Telematics Box, Faults, Predictive, Hardware, Demo. |
| **5. Backend & API** | [`backend/`](backend/) | FastAPI REST + WebSocket server & CSV export endpoints. |
| **6. Frontend App** | [`frontend/`](frontend/) | 10-page React + TypeScript cockpit with Dark Neumorphism & Light Glassmorphism. |
| **7. Firmware & Data** | [`firmware_references/`](firmware_references/), [`sample_data/`](sample_data/) | Uncompiled ESP32 `.ino` sketches & sample CSV telemetry logs. |
| **8. Automated Tests** | [`tests/`](tests/) | `30` stage-by-stage `pytest` tests + [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md). |

### Team — Chennai Institute of Technology

| Name | Role |
|---|---|
| **Karthickraja** | Team Leader |
| **Bharath Raj** | Team Member |
| **Seyon Rhakesh** | Team Member |
| **Samarjith JN** | Team Member |
