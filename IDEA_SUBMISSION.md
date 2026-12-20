# IDEA SUBMISSION

## 1. Theme
**Protecting Two-Wheeler Riders and Pedestrians**

---

## 2. Problem Definition
Two-wheeler riders have minimal physical protection compared to four-wheel passenger vehicles. When critical subsystem degradation occurs mid-ride—such as engine overheating, dropping oil pressure, accelerated brake pad wear, or charging voltage failure—riders often receive little or no early warning before a sudden loss of braking performance or mechanical breakdown occurs in mixed traffic. Delayed rider reaction or degraded stopping capability directly endangers both the motorcyclist and nearby pedestrians sharing urban streets and crossings.

---

## 3. Road Users and Place
- **Primary Road Users:** Daily two-wheeler commuters, delivery/commercial motorcycle riders, and pedestrians sharing dense urban corridors, intersections, and pedestrian crossings.
- **Target Context / Place:** Urban and semi-urban roadways where stop-and-go traffic increases thermal stress, brake pad wear, and close interactions between two-wheelers and pedestrians.

---

## 4. Proposed Solution
We propose a **CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System** demonstrated today as a **100% software simulation proof of concept**:
1. **ECU Data Acquisition (`ESP32-1` virtual node):** Samples motorcycle health parameters (coolant temperature, oil pressure, brake pad remaining, speed, RPM, battery voltage) and encodes them onto a CAN bus (`0x101–0x106`, plus educational Mode `0x01` OBD-II `0x7DF`/`0x7E8`).
2. **Isolated Telematics Receiver (`ESP32-2` virtual node):** Decodes CAN frames independently, validates payload lengths and physical bounds, rejects malformed/unknown frames, and detects communication timeouts (`3.0 s` default) as `DATA UNAVAILABLE`.
3. **Safety Classification & Trend Prediction:** Classifies active faults (`NORMAL` / `WARNING` / `CRITICAL` / `DATA UNAVAILABLE`) without intrusive automatic engine cutoff or brake takeover, and applies moving-average + linear-regression trend estimation (`>=10` valid samples, `30 s` horizon) to generate early warnings **before** critical thresholds are crossed.
4. **Rider & Hardware Alerts:** Surfaces clear advisories on a virtual SSD1306 OLED, Green/Yellow/Red LEDs, piezo buzzer, and a dark-automotive Rider Dashboard + conceptual smartphone companion view.

---

## 5. Novelty
- **Strictly Decoupled CAN-to-HMI Pipeline in Software:** Even in simulation, the Telematics Box (`ESP32-2`), Fault Classifier, Predictive Engine, and Rider Dashboard consume *only* frames decoded from `python-can` `VirtualBus`, mirroring real embedded node separation.
- **Fail-Safe Stale Data Handling:** Explicitly flags missing or interrupted CAN communication as `DATA UNAVAILABLE` rather than defaulting to `NORMAL`.
- **Transparent, Lightweight Trend Early Warning:** Uses explainable moving-average smoothing and linear regression (requiring `>=10` samples and gating flat/receding/stale series) suitable for low-cost microcontroller telemetry without black-box ML overhead.
- **Full-Stack Bench + Reference Firmware:** Pairs interactive virtual hardware (animated CAN bus, potentiometers, OLED, LEDs, Web Audio buzzer) with matching reference `.ino` firmware sketches.

---

## 6. Road Safety Impact and Measurable Outcomes
### Intended Safety Outcomes (Hypothesized — Not Yet Field-Validated)
- Give riders **earlier lead time** (observed `12.0 s` in our simulated `+1.8°C/s` thermal ramp test) to decelerate safely and pull over *before* sudden mechanical failure or brake degradation occurs near pedestrians.
- Prevent false confidence when telemetry drops by surfacing `DATA UNAVAILABLE` within `3.1 s` of CAN link interruption.
- Provide clear, non-distracting recommended rider actions instead of raw diagnostic hex codes.

> **Important Note:** No real-world accident reduction has been demonstrated; all outcomes above reflect simulation-stage metrics and proposed safety goals.

---

## 7. Evidence
### Verified in Current Software Simulation
- **30 / 30 automated tests passed** covering 12-bit ADC conversion, big-endian `0x101–0x106` CAN framing, Mode `0x01` OBD-II polling, invalid frame rejection, `3.1 s` stale communication detection, engine-off oil/battery fault suppression, linear-regression early warnings (`12.0 s` measured lead time in the live demo scenario), and virtual hardware synchronization.
- **Average end-to-end simulation pipeline latency:** `2.456 ms` (in-process) at `1 Hz` WebSocket update cadence.

### Missing Real-World Evidence (Explicitly Identified for Later Completion)
The following evidence has **not** been collected yet and must be completed prior to any real-world deployment claims:
- `[MISSING EVIDENCE]` Regional two-wheeler / pedestrian accident statistics from official road-transport authorities (no statistics fabricated here).
- `[MISSING EVIDENCE]` Field observations of rider behavior and alert response times on real motorcycles.
- `[MISSING EVIDENCE]` Validation of CAN/OBD-II compatibility across specific commercial motorcycle makes/models.
- `[MISSING EVIDENCE]` Physical bench & road-vibration endurance testing of the reference ESP32 `.ino` firmware.

---

## 8. Feasibility
- **Technical Feasibility:** Proven in software using standard Python (`FastAPI`, `python-can` `VirtualBus`), React/TypeScript, and lightweight integer/fixed-point CAN framing (`2-byte` payloads) designed for ESP32 TWAI hardware.
- **Economic Feasibility:** Estimated bench prototype hardware cost is ~$24–$33 USD (~₹2,000–₹2,800 INR) using off-the-shelf ESP32 modules, SN65HVD230 transceivers, and an SSD1306 OLED (excluding automotive enclosures and EMC/load-dump protection needed for production).
- **Operational Feasibility:** Advisory-only monitoring avoids safety-critical actuation liabilities (no automatic engine cutoff or automated braking).
