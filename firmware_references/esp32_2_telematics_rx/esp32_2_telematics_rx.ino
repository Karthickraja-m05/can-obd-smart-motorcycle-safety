/*
 * REFERENCE FIRMWARE ONLY — UNTESTED ON PHYSICAL HARDWARE
 * ESP32 2 — Virtual Motorcycle Telematics Box Receiver (Stage 7 Reference)
 *
 * Receives custom 11-bit CAN frames 0x101–0x106 per CAN_MESSAGE_SPEC.md,
 * validates DLC=2 & sensor ranges, drives SSD1306 OLED + LEDs + Buzzer,
 * and monitors for 3-second stale CAN telemetry timeout.
 *
 * Pin Mapping:
 * - CAN TX -> GPIO 5 (to SN65HVD230 TXD)
 * - CAN RX <- GPIO 4 (from SN65HVD230 RXD)
 * - OLED SDA -> GPIO 21, OLED SCL -> GPIO 22
 * - Green LED -> GPIO 25, Yellow LED -> GPIO 26, Red LED -> GPIO 27
 * - Buzzer control -> GPIO 33
 */

#include <Arduino.h>
#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include "driver/twai.h"

static const gpio_num_t CAN_TX_PIN = GPIO_NUM_5;
static const gpio_num_t CAN_RX_PIN = GPIO_NUM_4;

static const int PIN_OLED_SDA = 21;
static const int PIN_OLED_SCL = 22;
static const int PIN_LED_GREEN  = 25;
static const int PIN_LED_YELLOW = 26;
static const int PIN_LED_RED    = 27;
static const int PIN_BUZZER     = 33;

Adafruit_SSD1306 display(128, 64, &Wire, -1);

static float coolantC = 85.0f;
static float oilBar   = 3.0f;
static float brakePct = 80.0f;
static float speedKmh = 0.0f;
static uint16_t rpm   = 0;
static float batteryV = 12.6f;
static uint32_t lastValidRxMs = 0;

static uint16_t decodeBigEndianU16(const uint8_t *data) {
  return ((uint16_t)data[0] << 8) | (uint16_t)data[1];
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_YELLOW, OUTPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  Wire.begin(PIN_OLED_SDA, PIN_OLED_SCL);
  display.begin(SSD1306_SWITCHCAPVCC, 0x3C);

  twai_general_config_t g_config = TWAI_GENERAL_CONFIG_DEFAULT(CAN_TX_PIN, CAN_RX_PIN, TWAI_MODE_NORMAL);
  twai_timing_config_t t_config = TWAI_TIMING_CONFIG_500KBITS();
  twai_filter_config_t f_config = TWAI_FILTER_CONFIG_ACCEPT_ALL();
  twai_driver_install(&g_config, &t_config, &f_config);
  twai_start();
  lastValidRxMs = millis();
}

void loop() {
  twai_message_t rx;
  while (twai_receive(&rx, 0) == ESP_OK) {
    if (rx.extd || rx.data_length_code != 2) continue;
    uint16_t raw = decodeBigEndianU16(rx.data);
    bool valid = false;

    if (rx.identifier == 0x101) {
      float v = raw / 100.0f;
      if (v >= 60.0f && v <= 130.0f) { coolantC = v; valid = true; }
    } else if (rx.identifier == 0x102) {
      float v = raw / 100.0f;
      if (v >= 0.0f && v <= 5.0f) { oilBar = v; valid = true; }
    } else if (rx.identifier == 0x103) {
      float v = raw / 100.0f;
      if (v >= 0.0f && v <= 100.0f) { brakePct = v; valid = true; }
    } else if (rx.identifier == 0x104) {
      float v = raw / 100.0f;
      if (v >= 0.0f && v <= 160.0f) { speedKmh = v; valid = true; }
    } else if (rx.identifier == 0x105) {
      if (raw <= 12000) { rpm = raw; valid = true; }
    } else if (rx.identifier == 0x106) {
      float v = raw / 100.0f;
      if (v >= 9.0f && v <= 15.0f) { batteryV = v; valid = true; }
    }
    if (valid) lastValidRxMs = millis();
  }

  bool stale = (millis() - lastValidRxMs) > 3000;
  bool critical = !stale && (
    coolantC >= 110.0f ||
    brakePct <= 15.0f ||
    (rpm > 0 && (oilBar < 1.0f || batteryV < 11.0f))
  );
  bool warning = !stale && !critical && (
    coolantC >= 100.0f ||
    brakePct <= 30.0f ||
    (rpm > 0 && (oilBar < 1.8f || batteryV < 12.0f))
  );

  digitalWrite(PIN_LED_GREEN, (!stale && !warning && !critical) ? HIGH : LOW);
  digitalWrite(PIN_LED_YELLOW, (warning || stale) ? HIGH : LOW);
  digitalWrite(PIN_LED_RED, critical ? HIGH : LOW);
  digitalWrite(PIN_BUZZER, critical ? HIGH : LOW);

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.printf("TBOX [%s]\n", stale ? "NO DATA" : (critical ? "CRITICAL" : (warning ? "WARNING" : "NORMAL")));
  display.printf("SPD:%.0fkm/h RPM:%u\n", speedKmh, rpm);
  display.printf("CLT:%.1fC OIL:%.2fb\n", coolantC, oilBar);
  display.printf("BRK:%.0f%% BAT:%.1fV\n", brakePct, batteryV);
  display.display();
  delay(100);
}
