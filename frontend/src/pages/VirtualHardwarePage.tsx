import React, { useEffect, useRef, useState } from "react";
import { Cpu, Info, Volume2, VolumeX } from "lucide-react";
import { RotaryPotentiometer } from "../components/RotaryPotentiometer";
import { WsConnectionState } from "../hooks/useBackendConnection";
import {
  ECUInputsUpdate,
  ECUSnapshot,
  HardwareStateSnapshot,
} from "../types/telemetry";

interface VirtualHardwarePageProps {
  ecuState: ECUSnapshot | null;
  hardwareState: HardwareStateSnapshot | null;
  wsState: WsConnectionState;
  onUpdateInputs: (inputs: ECUInputsUpdate) => void;
}

export const VirtualHardwarePage: React.FC<VirtualHardwarePageProps> = ({
  ecuState,
  hardwareState,
  wsState,
  onUpdateInputs,
}) => {
  const [soundEnabled, setSoundEnabled] = useState(false);
  const [muted, setMuted] = useState(false);
  const audioCtxRef = useRef<AudioContext | null>(null);

  const buzzerActive = Boolean(hardwareState?.buzzer.active);
  const canActive = Boolean(hardwareState?.can_bus_active);
  const greenOn = Boolean(hardwareState?.leds.green.on);
  const yellowOn = Boolean(hardwareState?.leds.yellow.on);
  const redOn = Boolean(hardwareState?.leds.red.on);
  const oledLines = hardwareState?.oled.lines ?? [
    "MOTO-TBOX [WAITING]",
    "SPD:-- RPM:--",
    "CLT:-- OIL:--",
    "BRK:-- BAT:--",
    "Awaiting CAN frames...",
  ];

  // Browser Web Audio API piezo buzzer pulse during CRITICAL conditions
  useEffect(() => {
    if (!soundEnabled || muted || !buzzerActive) {
      return;
    }

    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (!AudioCtx) return;

    if (!audioCtxRef.current) {
      audioCtxRef.current = new AudioCtx();
    }
    const ctx = audioCtxRef.current;
    if (ctx.state === "suspended") {
      ctx.resume().catch(() => {});
    }

    const playChirp = () => {
      try {
        const osc = ctx.createOscillator();
        const gain = ctx.createGain();
        osc.type = "square";
        osc.frequency.setValueAtTime(2400, ctx.currentTime);
        gain.gain.setValueAtTime(0.06, ctx.currentTime);
        gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + 0.18);
        osc.connect(gain);
        gain.connect(ctx.destination);
        osc.start();
        osc.stop(ctx.currentTime + 0.19);
      } catch {
        // Ignore audio context autoplay errors
      }
    };

    playChirp();
    const timer = window.setInterval(playChirp, 650);
    return () => window.clearInterval(timer);
  }, [soundEnabled, muted, buzzerActive]);

  const handleEnableSound = () => {
    const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
    if (AudioCtx) {
      if (!audioCtxRef.current) {
        audioCtxRef.current = new AudioCtx();
      }
      if (audioCtxRef.current.state === "suspended") {
        audioCtxRef.current.resume().catch(() => {});
      }
    }
    setSoundEnabled(true);
    setMuted(false);
  };

  const coolantAdc = ecuState?.adc.coolant_adc ?? 1463;
  const oilAdc = ecuState?.adc.oil_pressure_adc ?? 2457;
  const brakeAdc = ecuState?.adc.brake_pad_adc ?? 3276;

  return (
    <div className="page-grid">
      {/* Software Hardware Emulation Disclaimer */}
      <section className="card can-disclaimer-card">
        <div className="can-disclaimer-row">
          <Info size={18} className="accent-cyan" />
          <div>
            <strong>Software Hardware Emulation (Stage 7):</strong>{" "}
            Interactive conceptual schematic representing dual ESP32 nodes, SN65HVD230 CAN transceivers,
            OBD-II diagnostic tap, SSD1306 OLED, status LEDs, and piezo buzzer.{" "}
            <strong>This is software hardware emulation only — NOT an electrical circuit solver.</strong>
          </div>
        </div>
      </section>

      {/* Audio & Status Control Bar */}
      <section className="card">
        <div className="ecu-header-bar">
          <div>
            <div className="ecu-title-row">
              <Cpu size={20} className="accent-cyan" />
              <h2>Virtual Hardware Bench — Live CAN &amp; HMI Schematic</h2>
              <span className={`badge ${canActive ? "badge-ok" : "badge-pending"}`}>
                {canActive ? "CAN BUS PACKETS FLOWING" : "CAN BUS IDLE / PAUSED"}
              </span>
            </div>
            <p className="ecu-subtitle">
              Risk State: <strong>{hardwareState?.overall_status ?? "DATA UNAVAILABLE"}</strong> · CAN TX Frames:{" "}
              <code>{hardwareState?.can_tx_frames ?? 0}</code> · Buzzer (GPIO 33):{" "}
              <code>{buzzerActive ? "CRITICAL PULSE (2.4 kHz)" : "OFF"}</code> · WebSocket:{" "}
              <strong>{wsState.toUpperCase()}</strong>
            </p>
          </div>

          <div className="ecu-actions">
            <button
              type="button"
              className={soundEnabled && !muted ? "btn-start" : "btn-primary"}
              onClick={handleEnableSound}
            >
              <Volume2 size={15} />
              <span>{soundEnabled && !muted ? "Sound Enabled" : "Enable Sound"}</span>
            </button>
            <button
              type="button"
              className="btn-stop"
              onClick={() => setMuted(true)}
              disabled={!soundEnabled || muted}
            >
              <VolumeX size={15} />
              <span>Mute</span>
            </button>
          </div>
        </div>
      </section>

      {/* Interactive SVG Hardware Bench Schematic */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Interactive Conceptual Hardware &amp; CAN Bus Schematic</h2>
            <p>
              Animated packets travel from ESP32 1 → SN65HVD230 #1 → CAN-H/CAN-L (120Ω ends) → SN65HVD230 #2 → ESP32 2
            </p>
          </div>
          <span className="sim-tag">CONCEPTUAL WIRING</span>
        </div>

        <div className="hw-svg-wrap">
          <svg viewBox="0 0 1120 520" className="hw-bench-svg" role="img" aria-label="Interactive virtual hardware schematic">
            <defs>
              <filter id="glowGreen" x="-40%" y="-40%" width="180%" height="180%">
                <feGaussianBlur stdDeviation="5" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
              <filter id="glowYellow" x="-40%" y="-40%" width="180%" height="180%">
                <feGaussianBlur stdDeviation="5" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
              <filter id="glowRed" x="-40%" y="-40%" width="180%" height="180%">
                <feGaussianBlur stdDeviation="6" result="blur" />
                <feMerge>
                  <feMergeNode in="blur" />
                  <feMergeNode in="SourceGraphic" />
                </feMerge>
              </filter>
            </defs>

            {/* Power Supply Block */}
            <rect x="20" y="20" width="190" height="84" rx="10" fill="#0b1322" stroke="#334155" strokeWidth="1.5" />
            <text x="34" y="44" fill="#67e8f9" fontSize="12" fontWeight="700">BENCH POWER SUPPLY</text>
            <text x="34" y="64" fill="#e2e8f0" fontSize="11" fontFamily="monospace">5V/12V → 3.3V Regulated</text>
            <text x="34" y="82" fill="#94a3b8" fontSize="10.5" fontFamily="monospace">Common VCC (3.3V) &amp; GND</text>

            {/* 3.3V & GND Rails to Pots + Nodes */}
            <line x1="115" y1="104" x2="115" y2="480" stroke="#ef4444" strokeWidth="1.5" strokeDasharray="4 3" />
            <line x1="95" y1="104" x2="95" y2="495" stroke="#64748b" strokeWidth="1.5" strokeDasharray="4 3" />
            <text x="122" y="132" fill="#f87171" fontSize="10" fontFamily="monospace">3.3V VCC</text>
            <text x="32" y="132" fill="#94a3b8" fontSize="10" fontFamily="monospace">GND</text>

            {/* 3 Virtual Potentiometers Representation */}
            {[
              { y: 155, label: "POT 1: COOLANT", gpio: "GPIO 34", val: `${ecuState?.converted.coolant_temp_c.toFixed(1) ?? "85.0"}°C` },
              { y: 265, label: "POT 2: OIL PRESS", gpio: "GPIO 35", val: `${ecuState?.converted.oil_pressure_bar.toFixed(2) ?? "3.00"} bar` },
              { y: 375, label: "POT 3: BRAKE PAD", gpio: "GPIO 32", val: `${ecuState?.converted.brake_pad_remaining_pct.toFixed(1) ?? "80.0"}%` },
            ].map((pot) => (
              <g key={pot.gpio}>
                <rect x="20" y={pot.y} width="175" height="82" rx="9" fill="#0f172a" stroke="#1e293b" strokeWidth="1.5" />
                <text x="32" y={pot.y + 22} fill="#e2e8f0" fontSize="11" fontWeight="700">{pot.label}</text>
                <text x="32" y={pot.y + 42} fill="#38bdf8" fontSize="12" fontFamily="monospace">{pot.val}</text>
                <text x="32" y={pot.y + 62} fill="#94a3b8" fontSize="10" fontFamily="monospace">VCC→3.3V | GND→GND</text>
                {/* Signal wire to ESP32 1 */}
                <line x1="195" y1={pot.y + 38} x2="255" y2={pot.y + 38} stroke="#06b6d4" strokeWidth="2.2" />
                <text x="202" y={pot.y + 31} fill="#67e8f9" fontSize="10" fontFamily="monospace">SIG→{pot.gpio}</text>
              </g>
            ))}

            {/* ESP32 1 (Virtual Motorcycle ECU) */}
            <rect x="255" y="130" width="175" height="335" rx="12" fill="#0c1526" stroke="#06b6d4" strokeWidth="2" />
            <text x="275" y="158" fill="#67e8f9" fontSize="13" fontWeight="800">ESP32 1 (ECU TX)</text>
            <text x="275" y="176" fill="#94a3b8" fontSize="10.5" fontFamily="monospace">Virtual Motorcycle ECU</text>
            <text x="270" y="200" fill="#cbd5e1" fontSize="10.5" fontFamily="monospace">ADC1 GPIO 34 ← Pot1</text>
            <text x="270" y="308" fill="#cbd5e1" fontSize="10.5" fontFamily="monospace">ADC1 GPIO 35 ← Pot2</text>
            <text x="270" y="418" fill="#cbd5e1" fontSize="10.5" fontFamily="monospace">ADC1 GPIO 32 ← Pot3</text>
            <rect x="270" y="220" width="145" height="58" rx="6" fill="#070b12" stroke="#1e293b" />
            <text x="280" y="242" fill="#34d399" fontSize="10.5" fontFamily="monospace">
              STATE: {ecuState?.engine_running ? "RUNNING" : "STOPPED"}
            </text>
            <text x="280" y="262" fill="#94a3b8" fontSize="10" fontFamily="monospace">
              TX IDs: 0x101..0x106
            </text>

            {/* ESP32 1 -> Transceiver 1 TX/RX */}
            <line x1="430" y1="210" x2="480" y2="210" stroke="#10b981" strokeWidth="2.2" />
            <text x="433" y="202" fill="#34d399" fontSize="9.5" fontFamily="monospace">GPIO5 TX→TXD</text>
            <line x1="430" y1="245" x2="480" y2="245" stroke="#38bdf8" strokeWidth="2.2" />
            <text x="433" y="262" fill="#38bdf8" fontSize="9.5" fontFamily="monospace">GPIO4 RX←RXD</text>

            {/* SN65HVD230 Transceiver 1 */}
            <rect x="480" y="175" width="115" height="105" rx="9" fill="#111a29" stroke="#38bdf8" strokeWidth="1.6" />
            <text x="490" y="198" fill="#e2e8f0" fontSize="11" fontWeight="700">SN65HVD230 #1</text>
            <text x="490" y="216" fill="#94a3b8" fontSize="10" fontFamily="monospace">3.3V CAN XCVR</text>
            <text x="490" y="240" fill="#fbbf24" fontSize="10" fontFamily="monospace">CAN-H ──┐</text>
            <text x="490" y="260" fill="#38bdf8" fontSize="10" fontFamily="monospace">CAN-L ──┘</text>

            {/* CAN-H and CAN-L Bus Lines + 120 Ohm Termination Resistors */}
            <line x1="595" y1="212" x2="770" y2="212" stroke="#f59e0b" strokeWidth="3" />
            <line x1="595" y1="248" x2="770" y2="248" stroke="#38bdf8" strokeWidth="3" />
            <text x="652" y="202" fill="#fbbf24" fontSize="11" fontWeight="700" fontFamily="monospace">CAN-H</text>
            <text x="652" y="268" fill="#38bdf8" fontSize="11" fontWeight="700" fontFamily="monospace">CAN-L</text>

            {/* Left 120 Ohm Bench Termination */}
            <rect x="605" y="217" width="16" height="26" rx="3" fill="#1e293b" stroke="#f59e0b" strokeWidth="1.2" />
            <text x="598" y="280" fill="#cbd5e1" fontSize="9.5" fontFamily="monospace">120Ω</text>

            {/* Right 120 Ohm Bench Termination */}
            <rect x="742" y="217" width="16" height="26" rx="3" fill="#1e293b" stroke="#f59e0b" strokeWidth="1.2" />
            <text x="736" y="280" fill="#cbd5e1" fontSize="9.5" fontFamily="monospace">120Ω</text>

            {/* Animated CAN Data Packets travelling ECU -> Telematics Box */}
            {canActive && (
              <>
                <circle r="5.5" fill="#fbbf24" cy="212">
                  <animate attributeName="cx" values="595;770" dur="1.1s" repeatCount="indefinite" />
                </circle>
                <circle r="5.5" fill="#38bdf8" cy="248">
                  <animate attributeName="cx" values="595;770" dur="1.1s" begin="0.35s" repeatCount="indefinite" />
                </circle>
              </>
            )}

            {/* OBD-II Diagnostic Connector Representation */}
            <line x1="682" y1="212" x2="682" y2="330" stroke="#f59e0b" strokeWidth="1.5" strokeDasharray="3 3" />
            <line x1="696" y1="248" x2="696" y2="330" stroke="#38bdf8" strokeWidth="1.5" strokeDasharray="3 3" />
            <rect x="615" y="330" width="142" height="92" rx="8" fill="#0b1322" stroke="#f59e0b" strokeWidth="1.5" />
            <text x="630" y="352" fill="#fbbf24" fontSize="11" fontWeight="700">OBD-II J1962 TAP</text>
            <text x="630" y="372" fill="#cbd5e1" fontSize="10" fontFamily="monospace">Pin 6: CAN-H</text>
            <text x="630" y="388" fill="#cbd5e1" fontSize="10" fontFamily="monospace">Pin 14: CAN-L</text>
            <text x="630" y="404" fill="#94a3b8" fontSize="9.5" fontFamily="monospace">0x7DF ↔ 0x7E8 Demo</text>

            {/* SN65HVD230 Transceiver 2 */}
            <rect x="770" y="175" width="115" height="105" rx="9" fill="#111a29" stroke="#38bdf8" strokeWidth="1.6" />
            <text x="780" y="198" fill="#e2e8f0" fontSize="11" fontWeight="700">SN65HVD230 #2</text>
            <text x="780" y="216" fill="#94a3b8" fontSize="10" fontFamily="monospace">3.3V CAN XCVR</text>
            <text x="780" y="240" fill="#fbbf24" fontSize="10" fontFamily="monospace">── CAN-H</text>
            <text x="780" y="260" fill="#38bdf8" fontSize="10" fontFamily="monospace">── CAN-L</text>

            {/* Transceiver 2 -> ESP32 2 TX/RX */}
            <line x1="885" y1="210" x2="935" y2="210" stroke="#10b981" strokeWidth="2.2" />
            <text x="887" y="202" fill="#34d399" fontSize="9" fontFamily="monospace">TXD←GPIO5</text>
            <line x1="885" y1="245" x2="935" y2="245" stroke="#38bdf8" strokeWidth="2.2" />
            <text x="887" y="262" fill="#38bdf8" fontSize="9" fontFamily="monospace">RXD→GPIO4</text>

            {/* ESP32 2 (Virtual Telematics Box) */}
            <rect x="935" y="120" width="165" height="230" rx="12" fill="#0c1526" stroke="#10b981" strokeWidth="2" />
            <text x="950" y="146" fill="#34d399" fontSize="13" fontWeight="800">ESP32 2 (T-BOX)</text>
            <text x="950" y="164" fill="#94a3b8" fontSize="10" fontFamily="monospace">Telematics Receiver</text>
            <text x="948" y="190" fill="#cbd5e1" fontSize="10" fontFamily="monospace">GPIO 5  TX → TXD</text>
            <text x="948" y="208" fill="#cbd5e1" fontSize="10" fontFamily="monospace">GPIO 4  RX ← RXD</text>
            <text x="948" y="232" fill="#67e8f9" fontSize="10" fontFamily="monospace">GPIO 21 → OLED SDA</text>
            <text x="948" y="249" fill="#67e8f9" fontSize="10" fontFamily="monospace">GPIO 22 → OLED SCL</text>
            <text x="948" y="274" fill="#34d399" fontSize="10" fontFamily="monospace">GPIO 25 → Green LED</text>
            <text x="948" y="292" fill="#fde047" fontSize="10" fontFamily="monospace">GPIO 26 → Yellow LED</text>
            <text x="948" y="310" fill="#f87171" fontSize="10" fontFamily="monospace">GPIO 27 → Red LED</text>
            <text x="948" y="330" fill="#fca5a5" fontSize="10" fontFamily="monospace">GPIO 33 → Buzzer</text>

            {/* ESP32 2 -> OLED / LEDs / Buzzer Output Wires */}
            <line x1="1015" y1="350" x2="1015" y2="380" stroke="#67e8f9" strokeWidth="2" />
            <line x1="935" y1="325" x2="880" y2="390" stroke="#f87171" strokeWidth="1.8" />

            {/* Live SSD1306 OLED Display */}
            <rect x="890" y="380" width="215" height="122" rx="10" fill="#050b14" stroke="#38bdf8" strokeWidth="2" />
            <rect x="900" y="390" width="195" height="92" rx="4" fill="#020812" stroke="#0f2942" />
            <text x="908" y="405" fill="#38bdf8" fontSize="10" fontWeight="700" fontFamily="monospace">
              {oledLines[0] ?? "MOTO-TBOX"}
            </text>
            <text x="908" y="422" fill="#7dd3fc" fontSize="9.5" fontFamily="monospace">
              {oledLines[1] ?? "SPD:-- RPM:--"}
            </text>
            <text x="908" y="438" fill="#7dd3fc" fontSize="9.5" fontFamily="monospace">
              {oledLines[2] ?? "CLT:-- OIL:--"}
            </text>
            <text x="908" y="454" fill="#7dd3fc" fontSize="9.5" fontFamily="monospace">
              {oledLines[3] ?? "BRK:-- BAT:--"}
            </text>
            <text x="908" y="472" fill={redOn ? "#f87171" : yellowOn ? "#fde047" : "#34d399"} fontSize="9" fontFamily="monospace">
              {oledLines[4] ?? "STATUS: NORMAL"}
            </text>
            <text x="900" y="497" fill="#64748b" fontSize="9.5" fontFamily="monospace">
              SSD1306 OLED (SDA 21 / SCL 22)
            </text>

            {/* LED Bank + Buzzer Output Block */}
            <rect x="780" y="380" width="98" height="122" rx="10" fill="#0b1322" stroke="#334155" strokeWidth="1.5" />
            {/* Green LED (GPIO 25) */}
            <circle
              cx="804"
              cy="404"
              r="9"
              fill={greenOn ? "#10b981" : "#133328"}
              stroke="#34d399"
              strokeWidth="1.3"
              filter={greenOn ? "url(#glowGreen)" : undefined}
            />
            <text x="820" y="408" fill="#cbd5e1" fontSize="9.5" fontFamily="monospace">G25 {greenOn ? "ON" : "OFF"}</text>

            {/* Yellow LED (GPIO 26) */}
            <circle
              cx="804"
              cy="432"
              r="9"
              fill={yellowOn ? "#eab308" : "#3b3211"}
              stroke="#fde047"
              strokeWidth="1.3"
              filter={yellowOn ? "url(#glowYellow)" : undefined}
            />
            <text x="820" y="436" fill="#cbd5e1" fontSize="9.5" fontFamily="monospace">Y26 {yellowOn ? "ON" : "OFF"}</text>

            {/* Red LED (GPIO 27) */}
            <circle
              cx="804"
              cy="460"
              r="9"
              fill={redOn ? "#ef4444" : "#3b1518"}
              stroke="#f87171"
              strokeWidth="1.3"
              filter={redOn ? "url(#glowRed)" : undefined}
            />
            <text x="820" y="464" fill="#cbd5e1" fontSize="9.5" fontFamily="monospace">R27 {redOn ? "ON" : "OFF"}</text>

            {/* Piezo Buzzer (GPIO 33) */}
            <circle
              cx="804"
              cy="486"
              r="8"
              fill={buzzerActive ? "#ef4444" : "#1e293b"}
              stroke={buzzerActive ? "#fca5a5" : "#475569"}
              strokeWidth="1.5"
            />
            <text x="820" y="490" fill={buzzerActive ? "#fca5a5" : "#94a3b8"} fontSize="9.5" fontFamily="monospace">
              BZ33 {buzzerActive ? "BEEP" : "OFF"}
            </text>
          </svg>
        </div>
      </section>

      {/* Interactive Bench Potentiometers + OLED / LED / Buzzer Live Readout */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Interactive Hardware Bench Potentiometers (ESP32 1 GPIO 34, 35, 32)</h2>
            <p>
              Rotating any potentiometer updates the live ESP32 1 ECU, CAN VirtualBus, ESP32 2 OLED, LEDs, and Buzzer
            </p>
          </div>
          <span className="sim-tag">SYNCED WITH ECU</span>
        </div>

        <div className="pot-grid">
          <RotaryPotentiometer
            id="hw-pot-coolant"
            label="Pot 1 · Coolant (GPIO 34)"
            unit="°C"
            adcValue={coolantAdc}
            convertedValue={ecuState?.converted.coolant_temp_c ?? 85.0}
            minLabel="60°C"
            maxLabel="130°C"
            formulaText="SIG→GPIO34 | VCC→3.3V | GND→GND"
            accentColor="#06b6d4"
            decimals={1}
            onChangeAdc={(val) => onUpdateInputs({ coolant_adc: val })}
          />
          <RotaryPotentiometer
            id="hw-pot-oil"
            label="Pot 2 · Oil Press (GPIO 35)"
            unit="bar"
            adcValue={oilAdc}
            convertedValue={ecuState?.converted.oil_pressure_bar ?? 3.0}
            minLabel="0 bar"
            maxLabel="5 bar"
            formulaText="SIG→GPIO35 | VCC→3.3V | GND→GND"
            accentColor="#10b981"
            decimals={2}
            onChangeAdc={(val) => onUpdateInputs({ oil_pressure_adc: val })}
          />
          <RotaryPotentiometer
            id="hw-pot-brake"
            label="Pot 3 · Brake Pad (GPIO 32)"
            unit="%"
            adcValue={brakeAdc}
            convertedValue={ecuState?.converted.brake_pad_remaining_pct ?? 80.0}
            minLabel="0%"
            maxLabel="100%"
            formulaText="SIG→GPIO32 | VCC→3.3V | GND→GND"
            accentColor="#38bdf8"
            decimals={1}
            onChangeAdc={(val) => onUpdateInputs({ brake_pad_adc: val })}
          />
        </div>
      </section>

      {/* Firmware & Physical Wiring Reference Summary */}
      <section className="card">
        <div className="card-header">
          <div>
            <h2>Reference ESP32 Arduino Firmware &amp; Physical Wiring Notes</h2>
            <p>
              Untested reference sketches stored in <code>firmware_references/</code> matching{" "}
              <code>CAN_MESSAGE_SPEC.md</code>
            </p>
          </div>
          <span className="badge badge-pending">UNTESTED REFERENCE CODE</span>
        </div>

        <div className="spec-list">
          <div className="spec-row">
            <code>firmware_references/esp32_1_ecu_tx/esp32_1_ecu_tx.ino</code>
            <span>ESP32 1 TWAI TX (GPIO 5 TX / GPIO 4 RX), ADC GPIO 34/35/32, 0x101–0x106 &amp; 0x7DF→0x7E8</span>
          </div>
          <div className="spec-row">
            <code>firmware_references/esp32_2_telematics_rx/esp32_2_telematics_rx.ino</code>
            <span>ESP32 2 TWAI RX, SSD1306 OLED (GPIO 21/22), LEDs (GPIO 25/26/27), Buzzer (GPIO 33)</span>
          </div>
          <div className="spec-row">
            <span>Physical Wiring &amp; Limitations</span>
            <span>
              Requires common GND, 3.3V VCC, 120Ω end resistors, LED current-limiting resistors, transistor buzzer
              driver; reference sketches are uncompiled/untested on silicon.
            </span>
          </div>
        </div>
      </section>
    </div>
  );
};
