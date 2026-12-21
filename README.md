<div align="center">
  <img src="docs/images/header.svg" width="100%" alt="CAN-OBD Smart Motorcycle Telematics & Predictive Safety System">
</div>

<br>

<div align="center">

[![Live Web App](https://img.shields.io/badge/Live%20Demo-can--obd--smart--motorcycle--safety.vercel.app-06b6d4?style=for-the-badge&logo=vercel&logoColor=white)](https://can-obd-smart-motorcycle-safety.vercel.app/)
[![Backend API](https://img.shields.io/badge/API%20Docs-Render%20FastAPI-46E3B7?style=for-the-badge&logo=render&logoColor=black)](https://can-obd-smart-motorcycle-safety.onrender.com/docs)
[![Demo Video](https://img.shields.io/badge/Demo%20Video-Watch%202m%20Cut-red?style=for-the-badge&logo=googledrive&logoColor=white)](https://drive.google.com/file/d/123frWCP46Fmh-xJaSvTkGBlSrjHh58T9/view?usp=sharing)
[![Pitch Deck](https://img.shields.io/badge/Pitch%20Deck-PDF-blueviolet?style=for-the-badge&logo=googledrive&logoColor=white)](https://drive.google.com/file/d/1RuPrqgX8Q0SKO7dneONfMtk6n6N9A9Wm/view?usp=sharing)

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)
![React](https://img.shields.io/badge/React%20%7C%20TypeScript-Vite-61DAFB?style=flat-square&logo=react&logoColor=black)
![CAN](https://img.shields.io/badge/CAN-python--can%20VirtualBus-7c3aed?style=flat-square)
![Tests](https://img.shields.io/badge/pytest-30%2F30%20passed-10b981?style=flat-square)

**Theme 02 — Protecting Two-Wheeler Riders and Pedestrians** · **Team Phoenix** *(Chennai Institute of Technology)*

</div>

---

## Competition Submission Links

| Resource | Link | Notes |
|---|---|---|
| **Live Web Application** | [can-obd-smart-motorcycle-safety.vercel.app](https://can-obd-smart-motorcycle-safety.vercel.app/) | React + TypeScript + Dark Neumorphism / Light Glassmorphism UI |
| **Backend API & Docs** | [can-obd-smart-motorcycle-safety.onrender.com/docs](https://can-obd-smart-motorcycle-safety.onrender.com/docs) | FastAPI + WebSockets *(free-tier sleeps after idle; kept warm via GitHub cron)* |
| **2-Minute Demo Video** | [CAN_OBD_Smart_Motorcycle_Demo_2min_Subtitled.mp4](https://drive.google.com/file/d/123frWCP46Fmh-xJaSvTkGBlSrjHh58T9/view?usp=sharing) | Subtitled walkthrough of the live simulation |
| **Pitch Deck (PDF)** | [Team_Phoenix_Pitch_Deck_Final.pdf](https://drive.google.com/file/d/1RuPrqgX8Q0SKO7dneONfMtk6n6N9A9Wm/view?usp=sharing) | Competition pitch deck |
| **Presentation Slides (PPTX)** | [TEAM PHOENIX FINAL PPT.pptx](https://drive.google.com/file/d/1MXKKkeTed8t-JZ1lw0V-uuxu5Y1pgKRW/view?usp=sharing) | Editable slide deck |
| **Full Drive Folder** | [Can-OBD-Smart-Motorcycle-System](https://drive.google.com/drive/folders/1XcPEgHivVlFtH_sTZOSqPYygFmnOmVL9) | Shared competition artifacts |

> **Simulation Notice:** Everything in this software repository runs without physical hardware. Sensor values, `python-can VirtualBus` frames, and Bluetooth companion links are software-emulated; safety thresholds are illustrative; real OEM motorcycle CAN buses have not been tested; and the linear-trend module is a proof of concept rather than a trained ML model.

---

## Problem Motivation

Two-wheeler riders and pedestrians represent the most exposed road users in mixed city traffic—accounting for **46.2%** and **20.6%** of 2024 road fatalities respectively in the hackathon theme brief *(all crash causes combined)*. Unlike four-wheelers, motorcycles rarely give riders early warning when **coolant temperature**, **oil pressure**, **brake pad health**, or **charging voltage** degrade mid-ride. Catching those trends *before* a stall or loss of braking power helps riders pull over and service safely—protecting both the rider and nearby pedestrians.

---

## System Architecture

Instead of letting a dashboard read sliders directly, the backend models two separated controllers—**ESP32-1 (Virtual ECU)** and **ESP32-2 (Telematics Box)**—connected strictly through `python-can VirtualBus`.

<div align="center">
  <img src="docs/images/system_architecture.svg" width="100%" alt="System Architecture — ESP32-1 ECU to VirtualBus to ESP32-2 Telematics and Rider Outputs">
</div>

<details>
<summary><b>Proposed Hardware Concept Diagram (Option A: Field Motorcycle vs. Option B: Bench Simulator)</b></summary>
<br>
<div align="center">
  <img src="docs/images/architecture_block_diagram.jpg" width="88%" alt="Hardware Implementation Concept Block Diagram">
</div>
</details>

### How the Pipeline Operates
1. **Virtual ECU (`simulation/ecu_esp32.py`):** Converts three virtual 12-bit potentiometers (`0–4095`, GPIO `34/35/32`) plus speed, RPM, and battery voltage at `1 Hz` with live serial logging.
2. **CAN-OBD Layer (`simulation/can_obd.py`):** Encodes custom 11-bit big-endian `uint16` frames (`0x101–0x106`, `DLC=2`) and runs a separate Mode `0x01` OBD-II request/response (`0x7DF → 0x7E8`) demo for PIDs `0x05`, `0x0C`, and `0x0D`.
3. **Telematics Receiver (`simulation/telematics_box.py`):** Decodes exclusively from `VirtualBus`, drops malformed DLCs, unknown IDs, or out-of-range payloads, and flags `DATA UNAVAILABLE` if communication stalls past `3.0 s`.
4. **Safety & Trend Analysis (`simulation/fault_detector.py`, `simulation/predictive_analytics.py`):** Classifies `Normal / Warning / Critical` states (suppressing oil/battery alerts when ignition/RPM is off) and fits an OLS linear trend over a 90-sample rolling buffer (`>= 10` samples minimum) to predict time-to-critical across a `30 s` horizon.
5. **Advisory Outputs:** Updates the **Rider Dashboard**, **Mobile Preview**, **Virtual Hardware Bench** (OLED, G/Y/R LEDs, Web Audio buzzer), **Fault History**, and one-click **70 s Live Demo Mode** over WebSockets (`/ws/telemetry`) with CSV export endpoints.

---

## CAN Protocol Summary

Full specification: [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md)

| ID | Signal | Encoding | Range |
|---|---|---|---|
| `0x101` | Coolant Temperature | `uint16` BE (`× 100`) | `60.00 – 130.00 °C` |
| `0x102` | Engine Oil Pressure | `uint16` BE (`× 100`) | `0.00 – 5.00 bar` |
| `0x103` | Brake Pad Remaining | `uint16` BE (`× 100`) | `0.00 – 100.00 %` |
| `0x104` | Vehicle Speed | `uint16` BE (`× 100`) | `0.00 – 160.00 km/h` |
| `0x105` | Engine RPM | `uint16` BE (`× 1`) | `0 – 12000 RPM` |
| `0x106` | Battery Voltage | `uint16` BE (`× 100`) | `9.00 – 15.00 V` |
| `0x7DF → 0x7E8` | Mode `0x01` PIDs `0x05`, `0x0C`, `0x0D` | Standard OBD-II (`DLC=8`) | Educational Demo |

---

## Verification Results & Known Limits

### Measured Results (`pytest` & Integration Suite)

| Check | Measured Output | Status |
|---|---|---|
| **Full Test Suite (`python -m pytest tests/ -v`)** | **30 / 30 passed** across Stages 1–10 (`tests/test_stage1_*.py` – `test_stage10_*.py`) | Pass |
| **End-to-End Loop Latency** | **2.456 ms** average, **9.228 ms** max over 36 simulated ticks | Pass |
| **Automated Live Demo (< 70 s)** | Early warning at `15.0 s`, Warning at `20.0 s`, Critical at `27.0 s` (**12.0 s lead time**) | Pass |
| **Malformed Frame Filtering** | Unknown `0x299`, wrong DLC, out-of-range `150 °C`, extended ID rejected (`6/6`) | Pass |
| **Bus Timeout Detection** | Transitioned to `STALE_TIMEOUT` / `DATA UNAVAILABLE` in **3.1 s** (`3.0 s` limit) | Pass |
| **Engine-Off Fault Suppression** | `0.0 bar` oil and `11.2 V` suppressed at `0 RPM` to prevent false roadside alarms | Pass |
| **Frontend Build (`npm.cmd run build`)** | Clean TypeScript compile (`tsc -b`) and Vite production bundle | Pass |

### Current Limitations
- `python-can VirtualBus` simulates software frame transport only—not physical CAN-H/CAN-L electrical signaling, EMI, or arbitration collisions.
- Reference ESP32 TWAI sketches in [`firmware_references/`](firmware_references/) have not been compiled or flashed to physical boards yet.
- OEM motorcycle CAN DBCs vary across manufacturers; real-bike compatibility and road-trial crash reduction are not claimed here.
- Linear trend estimation cannot anticipate abrupt non-linear failures (e.g., sudden hose rupture).

---

## Estimated Bench Hardware Cost (Reference Only)

| Component | Est. Cost (INR) |
|---|---:|
| 2 × ESP32 DevKit boards | ₹800 |
| CAN interface modules (`SN65HVD230`) | ₹300 |
| 3 × Potentiometers & SSD1306 OLED | ₹290 |
| LEDs (G/Y/R), piezo buzzer & wiring | ₹260 |
| 120 Ω termination, power & enclosure | ₹420 |
| **Estimated Bench Total** | **₹2,070** |

---

## Run Locally

Requires **Python 3.10+** and **Node.js 20+**.

```powershell
# Windows one-click launch (opens http://localhost:5173/)
.\START_SIMULATION.bat
```

<details>
<summary><b>Manual Startup, Tests & Exports</b></summary>

```powershell
# 1. Start FastAPI + WebSocket + VirtualBus backend
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

# 2. Start React + Vite frontend (separate terminal)
cd frontend
npm.cmd install
npm.cmd run dev -- --host 127.0.0.1 --port 5173

# 3. Verify tests & build
python -m pytest tests/ -v
cd frontend; npm.cmd run build
```

- Sample CSV telemetry is included in [`sample_data/`](sample_data/), and live exports run at `/api/export/sensors.csv`, `/api/export/can-logs.csv`, and `/api/export/fault-history.csv`.
- Detailed protocol & judging notes live in [`CAN_MESSAGE_SPEC.md`](CAN_MESSAGE_SPEC.md), [`IDEA_SUBMISSION.md`](IDEA_SUBMISSION.md), [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md), and [`IMPLEMENTATION_STATUS.md`](IMPLEMENTATION_STATUS.md).

</details>

---

## Team Phoenix

**Chennai Institute of Technology** · Department of Electronics and Communication Engineering (3rd Year)

| Name | Role |
|---|---|
| **Karthick Raja** | Team Leader |
| **Bharath Raj R** | Team Member |
| **Samarjith JN** | Team Member |
| **Seyon Rhakesh PP** | Team Member |
