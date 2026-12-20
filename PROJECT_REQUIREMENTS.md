# PROJECT REQUIREMENTS

## Project Title
**CAN-OBD BASED SMART MOTORCYCLE TELEMATICS AND PREDICTIVE SAFETY MONITORING SYSTEM**

## Theme
**Protecting Two-Wheeler Riders and Pedestrians**

## Simulation Philosophy
The complete project is implemented as a **100% software simulation** without physical hardware. Virtual sensors, virtual motorcycle ECU physics/states, CAN 2.0B / OBD-II bus frames (`python-can` `VirtualBus`), telematics processing, predictive safety analytics, and virtual output hardware (OLED display, status LEDs, warning buzzer, and Rider Dashboard) are all emulated in software and streamed in real time over WebSockets.

---

## Planned End-to-End Architecture

```text
Virtual Sensors
      │
      ▼
 Virtual ECU
      │
      ▼
CAN-OBD Communication (python-can VirtualBus)
      │
      ▼
Telematics Box (Edge Telemetry & Data Logger)
      │
      ▼
Fault Detection (DTCs, Thresholds & Anomaly Rules)
      │
      ▼
Predictive Analysis (Rider & Pedestrian Safety Risk Scoring)
      │
      ▼
OLED, LED, Buzzer and Rider Dashboard (Live Alerts & HMI)
```

### Architecture Stage Breakdown
1. **Virtual Sensors**: Emulated wheel speed, engine RPM, throttle position, brake pressure (front/rear), lean angle (IMU), coolant/oil temperature, battery voltage, GPS coordinates, and forward pedestrian/obstacle proximity radar/LiDAR simulation.
2. **Virtual ECU**: Motorcycle Engine Control Unit state machine computing engine load, gear position, ABS/traction status, fault injection hooks, and OBD-II PID / proprietary CAN signal encoding.
3. **CAN-OBD Communication**: Real-time CAN frame transmission and reception using `python-can` `VirtualBus` (standard 11-bit OBD-II IDs `0x7DF` / `0x7E8` and motorcycle CAN broadcast frames), bus load calculation, and frame decoding.
4. **Telematics Box**: Virtual onboard T-Box aggregating decoded CAN-OBD streams, GPS trip telemetry, edge buffering, event tagging, and WebSocket uplink to the HMI/cloud dashboard.
5. **Fault Detection**: Diagnostic Trouble Code (DTC) engine (`P0xxx`, `C0xxx`, `U0xxx` codes), sensor plausibility checks, overheating/low-voltage/brake-fault detection, and persistent Fault History logging.
6. **Predictive Analysis**: Real-time rider safety and pedestrian collision-risk scoring (harsh braking, excessive lean angle in wet/urban zones, pedestrian crosswalk proximity TTC, component degradation / predictive maintenance alerts).
7. **OLED, LED, Buzzer and Rider Dashboard**: Virtual hardware output panel (128x64 monochrome OLED status screen emulator, RGB/multi-status warning LEDs, synthesized Web Audio API / visual buzzer alert emulator) paired with an automotive Rider Dashboard and Demo Mode scenarios.

---

## Technology Stack
- **Frontend**: React, TypeScript, Vite, Recharts (for real-time telemetry charts), Lucide icons / custom automotive dark UI.
- **Backend**: Python 3.10+, FastAPI, Uvicorn, WebSockets.
- **CAN Bus Emulation**: `python-can` (`interface="virtual"` / `VirtualBus`).
- **Testing**: `pytest` + FastAPI `TestClient` / WebSocket tests, TypeScript & Vite production build verification.

---

## 10-Stage Development Plan

| Stage | Name | Scope |
|---|---|---|
| **Stage 1** | Foundation, Architecture & Live WebSocket Skeleton | Directory structure, `PROJECT_REQUIREMENTS.md`, `IMPLEMENTATION_STATUS.md`, FastAPI backend + WebSocket heartbeat, `python-can` VirtualBus readiness check, React + TypeScript + Vite dark automotive shell with 10-item sidebar navigation, verified frontend-backend communication. |
| **Stage 2** | Virtual Sensors & Motorcycle ECU Engine | Physics-informed virtual motorcycle sensors (RPM, speed, lean angle, brake, temp, battery, pedestrian proximity) and Virtual ECU state machine with interactive ride/fault controls. |
| **Stage 3** | CAN-OBD VirtualBus Communication Layer | `python-can` `VirtualBus` producer/consumer, CAN frame encoding/decoding, OBD-II PID request/response (`0x7DF`/`0x7E8`), and live CAN-OBD Monitor table & bus metrics. |
| **Stage 4** | Telematics Box & Real-Time Streaming Pipeline | Virtual T-Box aggregator, trip/GPS telemetry, packet buffering, Recharts real-time telemetry graphs, and structured WebSocket channels. |
| **Stage 5** | Fault Detection & DTC Management | Rule-based + plausibility fault engine, OBD-II DTC generation/clearing, fault injection controls, and Fault History log view. |
| **Stage 6** | Predictive Safety & Pedestrian Protection Analytics | Rider crash-risk & pedestrian Time-to-Collision (TTC) / urban speed-zone risk scoring, predictive maintenance warnings, and Predictive Analytics dashboard. |
| **Stage 7** | Virtual Hardware Emulator (OLED, LED, Buzzer) | Software emulation of 128x64 OLED display, multi-channel warning LEDs, and audio/visual buzzer alerts driven by live telematics and safety events. |
| **Stage 8** | Rider Dashboard HMI | Consolidated dark-automotive Rider Dashboard with speedometer/tachometer gauges, lean indicator, pedestrian proximity HUD, and live safety alerts. |
| **Stage 9** | Demo Mode & Automated Safety Scenarios | Pre-built hackathon demo scenarios (Urban Pedestrian Crossing, Emergency Braking, Engine Overheat / Sensor Fault, Aggressive Cornering) with one-click playback. |
| **Stage 10** | End-to-End Integration, Testing & Polish | Full pipeline automated tests, latency/stability verification, documentation finalization, and hackathon presentation readiness. |

---

## Directory Structure
```text
Motorcycle_Telematics_Simulation/
├── frontend/              # React + TypeScript + Vite dark automotive UI
├── backend/               # FastAPI + WebSocket server & API routes
├── simulation/            # Modular simulation packages (Sensors, ECU, CAN, Telematics, Analytics, Virtual HW)
├── tests/                 # Automated backend, WebSocket, and simulation tests
├── firmware_references/   # Embedded MCU, CAN transceiver, OBD-II, OLED/LED/Buzzer reference specs
├── docs/                  # Technical guides and architecture documentation
├── PROJECT_REQUIREMENTS.md
└── IMPLEMENTATION_STATUS.md
```
