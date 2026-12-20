# PRESENTATION GUIDE

## Plain-Language Explanation for Faculty & Hackathon Judges
This project is a **100% software-simulated smart motorcycle telematics and early-warning safety system** built around the theme **Protecting Two-Wheeler Riders and Pedestrians**.

Instead of waiting for a motorcycle to overheat, lose oil pressure, or suffer worn-out brake pads in traffic, our system continuously monitors sensor signals, sends them over a **software-emulated CAN bus** (`python-can VirtualBus`), validates them in a separate **Telematics Box** receiver, detects active faults, and uses **moving-average + linear-regression trend analysis** to warn the rider *before* a critical limit is reached.

### Important Honest Scope Notes (Share Clearly with Judges)
- All motorcycle data is **simulated** (no physical bike or hardware connected).
- CAN communication is **software-emulated** (`python-can VirtualBus`), and Bluetooth companion status is **conceptual/emulated** over WebSockets.
- Safety thresholds are **illustrative**, real motorcycle OBD compatibility is **not claimed**, and the predictive module is a **deterministic linear-trend proof of concept** (not a trained ML model).

---

## Quick Live Demo Walkthrough (In-App)
1. Open **http://localhost:5173/**.
2. Show **Overview** (WebSocket `WS LIVE`, `python-can VirtualBus READY`, 10/10 stages).
3. Visit **06. Virtual Hardware** to show the interactive ESP32-1 + SN65HVD230 + CAN-H/L + ESP32-2 + OLED/LED/Buzzer bench and click **Enable Sound**.
4. Open **08. Demo Mode**, click **Fullscreen**, and press **START LIVE PROJECT DEMONSTRATION**:
   - **0–11s:** Normal Riding baseline (`>=10` samples collected).
   - **11–20s:** Developing thermal fault + **Predictive Early Warning** (`15.0s` — *before* hitting Warning or Critical!).
   - **21–26s:** **Warning State** (`100–110°C`, Yellow LED ON).
   - **27–35s:** **Critical State** (`>=110°C`, Red LED ON, OLED alert, Web Audio buzzer active, `12.0s` measured early-warning lead time).
5. Show **07. Rider Dashboard** (gauges, threshold graphs, smartphone preview) and **01. Overview / 09. Fault History** CSV export buttons.

---

## Two-Minute Demo Video Script

### 0:00 – 0:20 (First 20 Seconds: Real-World Problem)
> "Every day, millions of two-wheeler riders share busy city roads with pedestrians. Unlike cars, motorcycles give riders minimal physical protection—and if brake pads wear critically thin, coolant overheats, or oil pressure drops mid-ride, riders often realize too late, putting both themselves and nearby pedestrians at risk. Today we present our software-simulated **CAN-OBD Smart Motorcycle Telematics and Predictive Safety Monitoring System**."

### 0:20 – 1:30 (Next 70 Seconds: Working Software Demonstration)
> "Everything running here on localhost is a real-time, 100% software simulation—no physical hardware attached. On the **Motorcycle ECU** and **Virtual Hardware** views, three interactive potentiometers feed 12-bit simulated ADC signals into our virtual **ESP32-1 ECU**, which encodes custom 11-bit CAN frames (`0x101` to `0x106`) and educational OBD-II Mode 01 polls across `python-can`'s `VirtualBus`.  
> Our separate **ESP32-2 Telematics Box** receives exclusively from that virtual CAN bus, validates payload lengths and sensor ranges, and triggers `DATA UNAVAILABLE` within 3 seconds if communication drops.  
> Let's click **START LIVE PROJECT DEMONSTRATION** in **Demo Mode**. First, the system builds a healthy 11-sample riding baseline. As coolant temperature begins climbing, our moving-average and linear-regression analyzer issues a **Predictive Early Warning** at 15 seconds—**12 seconds before** the coolant actually crosses the 110°C critical limit—then transitions cleanly into Warning (Yellow LED) and Critical (Red LED, OLED alert, and browser buzzer). Every gauge and graph on the **Rider Dashboard** and **Smartphone Preview** updates live over WebSockets, and logs export directly to CSV."

### 1:30 – 2:00 (Last 30 Seconds: Safety Impact and Future Implementation)
> "By warning riders *ahead* of critical mechanical or brake degradation—and flagging missing telemetry instead of showing false green status—this advisory-only architecture aims to give two-wheeler riders precious seconds to slow down safely and protect pedestrians. Right now, all sensors, CAN traffic, and Bluetooth companion links are simulated with illustrative thresholds and uncompiled ESP32 reference sketches. Next, we plan to compile and bench-test the reference firmware on physical ESP32 + SN65HVD230 hardware, validate OEM motorcycle CAN protocols, and conduct controlled field trials."

---

## Pitch Deck Outline (10 Slides)

1. **Slide 1 — Title & Theme:** *CAN-OBD Based Smart Motorcycle Telematics & Predictive Safety Monitoring System* · Theme: *Protecting Two-Wheeler Riders and Pedestrians* · Team `[Placeholders]`.
2. **Slide 2 — Problem Statement:** Vulnerability of two-wheeler riders and pedestrians when thermal, lubrication, braking, or electrical degradation goes undetected mid-ride.
3. **Slide 3 — Proposed Solution:** End-to-end architecture (`Virtual Sensors → ESP32-1 ECU → CAN-OBD VirtualBus → ESP32-2 T-Box → Fault Detection → Predictive Trend Analysis → OLED/LED/Buzzer & Rider Dashboard`).
4. **Slide 4 — Novelty & Engineering Design:** Strict CAN isolation between ECU and T-Box, fail-safe `DATA UNAVAILABLE` detection on stale/interrupted bus, explainable non-ML trend prediction, and interactive virtual hardware bench.
5. **Slide 5 — Current Stage & Working Simulation:** All 10 software simulation stages complete (30/30 automated tests passing, 8 automated fault scenarios, <70s live demonstration, CSV exports, and ESP32 reference `.ino` files).
6. **Slide 6 — Live Demonstration Metrics & Scope Honesty:** Observed `2.456 ms` average pipeline latency, `12.0 s` early-warning lead time in simulated thermal ramp, `3.1 s` comm-failure detection; explicit disclosure that all data/CAN/BLE are simulated and thresholds are illustrative.
7. **Slide 7 — Intended Road Safety Impact:** Early rider awareness for timely deceleration, reduced breakdown risk in pedestrian zones, and zero intrusive automatic engine/brake takeover.
8. **Slide 8 — Feasibility & Estimated Prototype Cost:** Low-cost proposed bench BOM (~$24–$33 USD / ~₹2,000–₹2,800 INR using ESP32 + SN65HVD230 + OLED) + open Python/React stack.
9. **Slide 9 — Scalability & Adoption Path:** Modular software pipeline easily connects to real TWAI CAN hardware; potential aftermarket T-Box or OEM companion integration once manufacturer DBCs are validated.
10. **Slide 10 — Team & Roadmap:** Team roles `[Placeholders]`, followed by next-phase roadmap (physical ESP32 bench testing → motorcycle CAN validation → controlled track/field evidence gathering).
