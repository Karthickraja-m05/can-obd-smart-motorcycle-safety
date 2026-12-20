# CAN_MESSAGE_SPEC.md

## Overview
This document specifies the **software-emulated CAN 2.0A (11-bit identifier) messaging protocol** used by **Stage 3** of the *CAN-OBD Based Smart Motorcycle Telematics and Predictive Safety Monitoring System* over `python-can` `VirtualBus`.

> **Important Scope & Simulation Disclaimer**
> - This project uses **custom demonstration CAN identifiers (`0x101`–`0x106`)** alongside a **separate educational SAE J1979 / ISO 15765-4 OBD-II Mode `0x01` request-response demonstration (`0x7DF` / `0x7E8`)**.
> - **Standard OBD-II diagnostic requests and custom simulation CAN frames are strictly separated** in both protocol logic and the live CAN-OBD Monitor UI.
> - **No Universal Compatibility Claim:** Real motorcycles use manufacturer-specific CAN DBCs, K-Line (ISO 9141 / ISO 14230), or OEM diagnostic protocols; this simulation **does not claim universal motorcycle OBD compatibility**.
> - **No Electrical Layer Simulation:** All frames pass through `python-can`'s in-memory `VirtualBus` (`interface="virtual"`). Differential CANH/CANL voltages, termination resistors, bit stuffing, arbitration loss, and physical transceiver timing are **not** simulated.

---

## 1. Virtual Bus Transport Architecture
- **Library:** `python-can` (`interface="virtual"`)
- **Virtual Channel:** `"motorcycle_can_bus"` (transmitting ECU node and receiving CAN Monitor / OBD-II client node share the same in-process virtual channel)
- **Identifier Type:** Standard 11-bit CAN ID (`is_extended_id=False`)
- **Transmission Cadence:** All 6 custom demonstration sensor frames (`0x101`–`0x106`) are transmitted every **1.0 second** when the VirtualBus is connected and streaming is active.

---

## 2. Custom Demonstration CAN Identifiers (`0x101`–`0x106`)

All custom frames use:
- **Payload Length (`DLC`):** `2` bytes
- **Data Type:** Unsigned 16-bit integer (`uint16`)
- **Byte Order:** **Big-Endian** (`struct.pack(">H", raw_value)`)
- **Fixed-Point Scaling:**
  - Temperature, Oil Pressure, Brake Pad Remaining, Vehicle Speed, and Battery Voltage are multiplied by **`100`** prior to encoding (`raw = round(value * 100)`).
  - Engine RPM is encoded **directly as an integer** (`raw = round(rpm)`).

| CAN ID (Hex) | Parameter | DLC | Encoding Type | Scale Factor | Encoded Range (`uint16`) | Physical Range & Unit | Decode Formula |
|---|---|---|---|---|---|---|---|
| `0x101` | Coolant Temperature | `2` | `uint16` Big-Endian | `× 100` | `6000` – `13000` | `60.00` – `130.00 °C` | `raw / 100.0` |
| `0x102` | Engine Oil Pressure | `2` | `uint16` Big-Endian | `× 100` | `0` – `500` | `0.00` – `5.00 bar` | `raw / 100.0` |
| `0x103` | Brake Pad Remaining | `2` | `uint16` Big-Endian | `× 100` | `0` – `10000` | `0.00` – `100.00 %` | `raw / 100.0` |
| `0x104` | Vehicle Speed | `2` | `uint16` Big-Endian | `× 100` | `0` – `16000` | `0.00` – `160.00 km/h` | `raw / 100.0` |
| `0x105` | Engine RPM | `2` | `uint16` Big-Endian | `× 1` (integer) | `0` – `12000` | `0` – `12000 RPM` | `raw` |
| `0x106` | Battery Voltage | `2` | `uint16` Big-Endian | `× 100` | `900` – `1500` | `9.00` – `15.00 V` | `raw / 100.0` |

### Example Custom Frame Payloads
- **Coolant = `85.01 °C`** → `round(85.01 * 100) = 8501 = 0x2135` → CAN ID `0x101`, DLC `2`, Payload `21 35`
- **Oil Pressure = `3.00 bar`** → `round(3.00 * 100) = 300 = 0x012C` → CAN ID `0x102`, DLC `2`, Payload `01 2C`
- **Brake Pad Remaining = `80.00 %`** → `round(80.00 * 100) = 8000 = 0x1F40` → CAN ID `0x103`, DLC `2`, Payload `1F 40`
- **Vehicle Speed = `72.50 km/h`** → `round(72.50 * 100) = 7250 = 0x1C52` → CAN ID `0x104`, DLC `2`, Payload `1C 52`
- **Engine RPM = `1400 RPM`** → `1400 = 0x0578` → CAN ID `0x105`, DLC `2`, Payload `05 78`
- **Battery Voltage = `13.80 V`** → `round(13.80 * 100) = 1380 = 0x0564` → CAN ID `0x106`, DLC `2`, Payload `05 64`

---

## 3. Educational Standard OBD-II Mode `0x01` Request-Response Demonstration

To illustrate how standard automotive diagnostic polling differs from custom broadcast telemetry, Stage 3 implements an on-demand **OBD-II Mode `0x01` (Show Current Data)** demonstration over the same `python-can` `VirtualBus` using ISO 15765-4 single-frame formatting (`DLC = 8`, `0x00` padding):

- **Diagnostic Tester Request CAN ID:** `0x7DF` (Functional Broadcast)
- **Virtual ECU Response CAN ID:** `0x7E8` (Primary ECU Physical Response, Service `0x41 = 0x01 + 0x40`)

| Mode | PID | Parameter | Request Frame (`0x7DF`, DLC 8) | Response Frame (`0x7E8`, DLC 8) | Standard SAE J1979 Encoding / Decoding |
|---|---|---|---|---|---|
| `0x01` | `0x05` | Engine Coolant Temperature | `02 01 05 00 00 00 00 00` | `03 41 05 [A] 00 00 00 00` | Encode: `A = clamp(round(temp_c) + 40, 0, 255)`<br>Decode: `temp_c = A - 40` (°C) |
| `0x01` | `0x0C` | Engine RPM | `02 01 0C 00 00 00 00 00` | `04 41 0C [A] [B] 00 00 00` | Encode: `raw = clamp(round(rpm * 4), 0, 65535)`, `A = raw >> 8`, `B = raw & 0xFF`<br>Decode: `rpm = ((A * 256) + B) / 4.0` (RPM) |
| `0x01` | `0x0D` | Vehicle Speed | `02 01 0D 00 00 00 00 00` | `03 41 0D [A] 00 00 00 00` | Encode: `A = clamp(round(speed_kmh), 0, 255)`<br>Decode: `speed_kmh = A` (km/h) |

### Key Protocol Distinction
1. **Custom Simulation Broadcasts (`0x101`–`0x106`):** Continuously pushed every 1 second by the simulated motorcycle ECU using compact 2-byte unsigned big-endian fixed-point payloads (`DLC = 2`).
2. **Standard OBD-II Diagnostics (`0x7DF` / `0x7E8`):** Request-response polling triggered on demand using ISO-TP single-frame length headers (`0x02`/`0x03`/`0x04`), Mode `0x01` / `0x41` service bytes, and SAE J1979 PID scaling (`DLC = 8`).
