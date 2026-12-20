/*
 * REFERENCE FIRMWARE ONLY — UNTESTED ON PHYSICAL HARDWARE
 * ESP32 1 — Virtual Motorcycle ECU Transmitter (Stage 7 Reference)
 *
 * Implements the exact CAN protocol documented in CAN_MESSAGE_SPEC.md:
 * - Custom 11-bit CAN IDs 0x101–0x106 (uint16 big-endian, DLC=2)
 * - Educational SAE J1979 Mode 01 responder (0x7DF -> 0x7E8) for PIDs 0x05, 0x0C, 0x0D
 *
 * Pin Mapping (SN65HVD230 CAN Transceiver + 3 Potentiometers):
 * - Potentiometer 1 (Coolant 60-130°C)  -> GPIO 34 (ADC1_CH6)
 * - Potentiometer 2 (Oil 0-5 bar)        -> GPIO 35 (ADC1_CH7)
 * - Potentiometer 3 (Brake 0-100%)       -> GPIO 32 (ADC1_CH4)
 * - Potentiometers VCC -> 3.3V, GND -> GND
 * - CAN TX -> GPIO 5 (to SN65HVD230 TXD)
 * - CAN RX <- GPIO 4 (from SN65HVD230 RXD)
 */

#include <Arduino.h>
#include "driver/twai.h"

static const gpio_num_t CAN_TX_PIN = GPIO_NUM_5;
static const gpio_num_t CAN_RX_PIN = GPIO_NUM_4;

static const int PIN_POT_COOLANT = 34;
static const int PIN_POT_OIL     = 35;
static const int PIN_POT_BRAKE   = 32;

static uint32_t lastTxMs = 0;

static void sendCustomU16Frame(uint32_t canId, uint16_t value) {
  twai_message_t msg = {};
  msg.identifier = canId;
  msg.extd = 0;
  msg.rtr = 0;
  msg.data_length_code = 2;
  msg.data[0] = (uint8_t)((value >> 8) & 0xFF);  // Big-endian MSB
  msg.data[1] = (uint8_t)(value & 0xFF);         // Big-endian LSB
  twai_transmit(&msg, pdMS_TO_TICKS(10));
}

static void handleObdRequest(const twai_message_t &rx, float coolantC, uint16_t rpm, float speedKmh) {
  if (rx.extd || rx.identifier != 0x7DF || rx.data_length_code < 3) return;
  if (rx.data[1] != 0x01) return;  // Mode 01 only

  uint8_t pid = rx.data[2];
  twai_message_t resp = {};
  resp.identifier = 0x7E8;
  resp.extd = 0;
  resp.data_length_code = 8;

  if (pid == 0x05) {
    int a = constrain((int)roundf(coolantC) + 40, 0, 255);
    resp.data[0] = 0x03; resp.data[1] = 0x41; resp.data[2] = 0x05; resp.data[3] = (uint8_t)a;
    twai_transmit(&resp, pdMS_TO_TICKS(10));
  } else if (pid == 0x0C) {
    uint16_t raw = (uint16_t)constrain((int)roundf(rpm * 4.0f), 0, 65535);
    resp.data[0] = 0x04; resp.data[1] = 0x41; resp.data[2] = 0x0C;
    resp.data[3] = (uint8_t)((raw >> 8) & 0xFF);
    resp.data[4] = (uint8_t)(raw & 0xFF);
    twai_transmit(&resp, pdMS_TO_TICKS(10));
  } else if (pid == 0x0D) {
    int a = constrain((int)roundf(speedKmh), 0, 255);
    resp.data[0] = 0x03; resp.data[1] = 0x41; resp.data[2] = 0x0D; resp.data[3] = (uint8_t)a;
    twai_transmit(&resp, pdMS_TO_TICKS(10));
  }
}

void setup() {
  Serial.begin(115200);
  analogReadResolution(12);

  twai_general_config_t g_config = TWAI_GENERAL_CONFIG_DEFAULT(CAN_TX_PIN, CAN_RX_PIN, TWAI_MODE_NORMAL);
  twai_timing_config_t t_config = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();

  if (twai_driver_install(&g_config, &t_config, &f_config) == ESP_OK && twai_start() == ESP_OK) {
    Serial.println("[ESP32-1] Reference TWAI CAN driver started @ 500 kbps");
  } else {
    Serial.println("[ESP32-1] ERROR starting TWAI CAN driver");
  }
}

void loop() {
  int adcCoolant = analogRead(PIN_POT_COOLANT);
  int adcOil     = analogRead(PIN_POT_OIL);
  int adcBrake   = analogRead(PIN_POT_BRAKE);

  float coolantC  = 60.0f + ((float)adcCoolant / 4095.0f) * 70.0f;
  float oilBar    = ((float)adcOil / 4095.0f) * 5.0f;
  float brakePct  = ((float)adcBrake / 4095.0f) * 100.0f;
  float speedKmh  = 0.0f;   // Placeholder secondary parameter
  uint16_t rpm    = 1400;   // Placeholder idle RPM
  float batteryV  = 13.8f;  // Placeholder charging rail

  twai_message_t rxMsg;
  while (twai_receive(&rxMsg, 0) == ESP_OK) {
    handleObdRequest(rxMsg, coolantC, rpm, speedKmh);
  }

  uint32_t now = millis();
  if (now - lastTxMs >= 1000) {
    lastTxMs = now;
    sendCustomU16Frame(0x101, (uint16_t)roundf(coolantC * 100.0f));
    sendCustomU16Frame(0x102, (uint16_t)roundf(oilBar * 100.0f));
    sendCustomU16Frame(0x103, (uint16_t)roundf(brakePct * 100.0f));
    sendCustomU16Frame(0x104, (uint16_t)roundf(speedKmh * 100.0f));
    sendCustomU16Frame(0x105, rpm);
    sendCustomU16Frame(0x106, (uint16_t)roundf(batteryV * 100.0f));
  }
}
