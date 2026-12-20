# CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System

> **100% Software Simulation Proof of Concept** — No physical hardware is required to run this repository.  
> **Theme:** Protecting Two-Wheeler Riders and Pedestrians

---

## 1. Theme and Problem
- **Theme:** Protecting Two-Wheeler Riders and Pedestrians.
- **Problem:** Two-wheeler riders face heightened vulnerability when mechanical or thermal anomalies (engine overheating, sudden oil-pressure drop, accelerated brake pad wear, or charging voltage loss) develop unnoticed during a ride. Compromised braking or sudden roadside breakdowns increase collision risk for both riders and nearby pedestrians. Many entry-level and mid-range motorcycles also lack real-time predictive health alerts or accessible telematics interfaces.

---

## 2. Solution Overview
This project delivers a **complete 10-stage software-simulated telematics and predictive safety proof of concept (PoC)** connecting virtual sensors, a virtual motorcycle ECU (`ESP32-1`), a `python-can` `VirtualBus` CAN-OBD communication layer, an isolated telematics receiver (`ESP32-2`), rule-based fault classification, deterministic moving-average + linear-regression trend analysis, virtual hardware outputs (SSD1306 OLED, Green/Yellow/Red LEDs, Web Audio buzzer), a dark-automotive Rider Dashboard, and an automated Presentation/Demo Mode.

### Explicit Simulation & Scope Disclaimers
- **All motorcycle sensor data is simulated** (12-bit virtual ADC channels `0–4095` and secondary ride parameters).
- **CAN communication is software-emulated** using `python-can` `VirtualBus` (`interface="virtual"`). Physical CAN electrical layers (differential CANH/CANL voltages, bus arbitration, bit timing) are **not** simulated.
- **Bluetooth companion connectivity is emulated conceptually**; all live telemetry uses local FastAPI WebSockets.
- **Safety thresholds are illustrative** demonstration values only — **not** manufacturer-certified safety limits.
- **Real motorcycle compatibility has not been validated** (no OEM motorcycle DBC or K-line validation).
- **The predictive algorithm is a proof of concept** (deterministic moving average + linear regression, **not** a trained ML model or validated failure predictor).
- **No accident reduction has been demonstrated** through real-world road testing or field deployment.

---

## 3. How It Works
```text
Virtual Sensors (Potentiometers / ADC 0-4095 + Speed / RPM / Voltage)
        │
        ▼
ESP32-1 Virtual ECU (1 Hz timestamped telemetry & Serial Monitor)
        │
        ▼
CAN Encoder + python-can VirtualBus (0x101–0x106 DLC=2 + 0x7DF/0x7E8 OBD-II Demo)
        │
        ▼
ESP32-2 Telematics Box (CAN RX, DLC/range validation, 3s stale timeout, 60-sample buffer)
        │
        ├──► Fault Detection (Normal / Warning / Critical / Data Unavailable + Recovery Log)
        ├──► Predictive Analytics (Moving avg + OLS linear regression, 30s horizon, TTC)
        └──► Virtual Hardware (OLED, LEDs, Buzzer) & Rider Dashboard / Smartphone Preview
```

---

## 4. Setup and Run

### Quick Launch on Windows
Double-click or run:
```bat
START_SIMULATION.bat
```
This opens both backend and frontend terminal windows and launches **http://localhost:5173/** in your browser.

### Manual Startup Commands
1. **Install Backend Dependencies & Start FastAPI + WebSocket Server:**
   ```powershell
   cd Motorcycle_Telematics_Simulation
   python -m pip install -r backend/requirements.txt
   python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
   ```
2. **Install Frontend Dependencies & Start Vite Dev Server:**
   ```powershell
   cd Motorcycle_Telematics_Simulation/frontend
   npm.cmd install
   npm.cmd run dev -- --host 127.0.0.1 --port 5173
   ```
3. **Open Application:** Navigate to **http://localhost:5173/** (or **http://127.0.0.1:5173/**).
4. **Run Automated Tests:**
   ```powershell
   cd Motorcycle_Telematics_Simulation
   python -m pytest tests/ -v
   ```

---

## 5. Data or Components (Including Estimated Hardware Cost)
All runtime telemetry in this repository is simulated in software (`sample_data/` provides sample exported CSVs). For a **proposed future physical bench prototype** (as modeled in Stage 7 and `firmware_references/`), the estimated bill of materials (BOM) is:

| Proposed Component | Quantity | Purpose | Estimated Unit Cost (USD / INR Approx.) |
|---|---|---|---|
| ESP32 DevKit V1 (ECU + T-Box) | 2 | Dual CAN nodes (ESP32-1 TX, ESP32-2 RX) | ~$6–$8 each (~₹500–₹700) |
| SN65HVD230 3.3V CAN Transceiver | 2 | CAN-H / CAN-L differential interface | ~$2–$3 each (~₹180–₹250) |
| 10 kΩ Rotary Potentiometers | 3 | Bench sensor input simulation | ~$0.50 each (~₹40) |
| 0.96" SSD1306 I2C OLED (128×64) | 1 | Local rider status screen | ~$3–$4 (~₹250–₹350) |
| 5mm LEDs + 220 Ω Resistors + Piezo Buzzer | 1 set | Visual (G/Y/R) & audible alerts | ~$1.50 (~₹120) |
| OBD-II J1962 Connector + 120 Ω Resistors + Wires | 1 set | Bench CAN tap & termination | ~$4–$6 (~₹350–₹500) |
| **Estimated Total Bench Prototype BOM** | — | *Proposed physical hardware estimate (unbuilt)* | **~$24–$33 USD (~₹2,000–₹2,800 INR)** |

---

## 6. Results, Test Conditions, Measurements and Limitations

### Observed Automated Test & Benchmark Summary
- **Backend & Pipeline Tests (`python -m pytest tests/ -v`):** **30 / 30 passed** across Stages 1–10 (`test_stage1_backend.py` through `test_stage10_integration.py`).
- **Frontend Production Build (`npm.cmd run build`):** `tsc -b && vite build` succeeded cleanly (`dist/` bundle built with zero TypeScript errors).
- **Measured In-Process Pipeline Latency** (`ESP32-1 ECU → CAN Encoder → python-can VirtualBus → ESP32-2 Telematics → Faults → Predictive → Virtual HW`, 36-tick run):
  - **Average cycle latency:** `2.456 ms` (max `9.228 ms`), updated on a `1.0 s` (1 Hz) WebSocket broadcast cadence.
- **Measured Live Project Demonstration Metrics** (11-sample `82.0°C` normal baseline followed by `+1.8°C/s` coolant rise):
  - **Predictive Early Warning issued at:** `15.0 s` (while coolant was still below `100°C` warning and `110°C` critical).
  - **Warning State (`>= 100°C`) detected at:** `20.0 s`.
  - **Critical Threshold (`>= 110°C`) crossed at:** `27.0 s`.
  - **Measured Early-Warning Lead Time:** **`12.0 s`** prior to critical threshold crossing.
- **Measured Communication Failure Detection Time** (default `3.0 s` stale timeout, polled at `0.5 s` steps): **`3.1 s`** (`STALE_TIMEOUT` / `DATA UNAVAILABLE`).

### Limitations
- Software-only simulation; no physical motorcycle CAN traffic, real sensor noise profiles, or electrical fault modes tested.
- Reference `.ino` firmware in `firmware_references/` has not been compiled in Arduino IDE or flashed to physical ESP32 hardware.
- Browser UI verification via automated Chrome DevTools depends on Chrome remote debugging being active on the host; REST/WebSocket/build verification was run directly against the live servers.

---

## 7. Demo Video and Pitch Deck Links
- **Demo Video Link:** `[PLACEHOLDER — Insert recorded 2-minute demo video URL here]`
- **Pitch Deck Link:** `[PLACEHOLDER — Insert pitch deck slides URL here]`
- **Presentation & Video Script:** See [`PRESENTATION_GUIDE.md`](PRESENTATION_GUIDE.md).

---

## 8. Team Members and Individual Contributions
- **Member 1:** `[PLACEHOLDER — Name, Role (e.g., Embedded & CAN Architecture)]`
- **Member 2:** `[PLACEHOLDER — Name, Role (e.g., Backend & Predictive Analytics)]`
- **Member 3:** `[PLACEHOLDER — Name, Role (e.g., Frontend HMI & Testing)]`
- **Member 4:** `[PLACEHOLDER — Name, Role (Optional)]`
