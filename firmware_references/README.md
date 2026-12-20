# Firmware References

This directory provides **reference ESP32 Arduino sketches** and physical bench wiring documentation aligned with [`../CAN_MESSAGE_SPEC.md`](../CAN_MESSAGE_SPEC.md).

## Reference Firmware Files
- [`esp32_1_ecu_tx/esp32_1_ecu_tx.ino`](esp32_1_ecu_tx/esp32_1_ecu_tx.ino) — ESP32 1 virtual ECU TWAI CAN transmitter (`0x101–0x106`, 1 Hz) and educational Mode `0x01` OBD-II responder (`0x7DF → 0x7E8`).
- [`esp32_2_telematics_rx/esp32_2_telematics_rx.ino`](esp32_2_telematics_rx/esp32_2_telematics_rx.ino) — ESP32 2 Telematics Box TWAI receiver, range validator, 3-second stale timeout detector, SSD1306 OLED driver, status LEDs, and buzzer output.

---

## Conceptual & Physical Wiring Requirements

### Power & Potentiometer Inputs (ESP32 1)
- Common Potentiometer `VCC` → `3.3 V` (**never 5 V** on ESP32 ADC pins!)
- Common Potentiometer `GND` → Common `Ground` (shared between ESP32 1, transceivers, and ESP32 2)
- Potentiometer 1 `SIG` (Coolant) → `ESP32 1 GPIO 34` (input-only ADC1 channel)
- Potentiometer 2 `SIG` (Oil Pressure) → `ESP32 1 GPIO 35` (input-only ADC1 channel)
- Potentiometer 3 `SIG` (Brake Pad) → `ESP32 1 GPIO 32` (ADC1 channel)

### Dual CAN Nodes (`SN65HVD230` 3.3V CAN Transceivers)
- Both `ESP32 1` and `ESP32 2`:
  - `GPIO 5` (CAN TX) → Transceiver `TXD`
  - `GPIO 4` (CAN RX) ← Transceiver `RXD`
  - Transceiver `VCC` → `3.3 V`, `GND` → `Ground`
- Twisted-pair `CAN-H` and `CAN-L` bus between Transceiver 1 and Transceiver 2 with **120 Ω bench termination resistors at both ends** of the bus.
- Optional OBD-II J1962 diagnostic tap: Pin 6 (`CAN-H`), Pin 14 (`CAN-L`), Pin 4/5 (`Signal/Chassis GND`).

### ESP32 2 HMI Outputs
- SSD1306 I2C OLED `SDA` → `GPIO 21`, `SCL` → `GPIO 22` (with I2C pull-ups if module lacks onboard pull-ups)
- `Green LED` → `GPIO 25` (via 220–330 Ω current-limiting resistor to GND)
- `Yellow LED` → `GPIO 26` (via 220–330 Ω current-limiting resistor to GND)
- `Red LED` → `GPIO 27` (via 220–330 Ω current-limiting resistor to GND)
- `Buzzer control` → `GPIO 33` (drive active piezo buzzer via NPN transistor / logic-level MOSFET + flyback diode if current exceeds 12 mA ESP32 GPIO rating)

---

## Untested Firmware Limitations
1. **Uncompiled & Untested on Hardware:** These `.ino` files are provided strictly as architectural reference code alongside the 100% software simulation. They have **not** been compiled in Arduino IDE / PlatformIO or flashed onto physical ESP32 silicon.
2. **External Library Dependencies:** `esp32_2_telematics_rx.ino` requires `Adafruit_GFX` and `Adafruit_SSD1306` libraries matching your specific OLED I2C address (`0x3C` or `0x3D`).
3. **No Automotive Isolation or Protection:** Real motorcycle electrical environments exhibit severe load-dump transients, inductive ignition noise, and reverse-polarity hazards; a production unit requires automotive-grade TVS protection, isolated DC-DC buck converters, and OEM-verified DBCs.
4. **Illustrative Thresholds Only:** Fault thresholds in these sketches are illustrative demonstration limits, not manufacturer-certified safety limits.
