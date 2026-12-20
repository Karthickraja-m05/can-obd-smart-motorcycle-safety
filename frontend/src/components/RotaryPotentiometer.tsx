import React, { useCallback, useRef } from "react";

interface RotaryPotentiometerProps {
  id: string;
  label: string;
  unit: string;
  adcValue: number;
  convertedValue: number;
  minLabel: string;
  maxLabel: string;
  formulaText: string;
  accentColor: string;
  decimals?: number;
  onChangeAdc: (nextAdc: number) => void;
}

const MIN_ANGLE_DEG = -135;
const MAX_ANGLE_DEG = 135;
const SWEEP_DEG = MAX_ANGLE_DEG - MIN_ANGLE_DEG;

function polarToCartesian(cx: number, cy: number, radius: number, angleDeg: number) {
  const angleRad = ((angleDeg - 90) * Math.PI) / 180.0;
  return {
    x: cx + radius * Math.cos(angleRad),
    y: cy + radius * Math.sin(angleRad),
  };
}

function describeArc(cx: number, cy: number, radius: number, startAngle: number, endAngle: number): string {
  const start = polarToCartesian(cx, cy, radius, endAngle);
  const end = polarToCartesian(cx, cy, radius, startAngle);
  const largeArcFlag = endAngle - startAngle <= 180 ? "0" : "1";
  return ["M", start.x, start.y, "A", radius, radius, 0, largeArcFlag, 0, end.x, end.y].join(" ");
}

export const RotaryPotentiometer: React.FC<RotaryPotentiometerProps> = ({
  id,
  label,
  unit,
  adcValue,
  convertedValue,
  minLabel,
  maxLabel,
  formulaText,
  accentColor,
  decimals = 1,
  onChangeAdc,
}) => {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const isDraggingRef = useRef(false);

  const clampedAdc = Math.max(0, Math.min(4095, Math.round(adcValue)));
  const ratio = clampedAdc / 4095;
  const angleDeg = MIN_ANGLE_DEG + ratio * SWEEP_DEG;

  const updateFromPointer = useCallback(
    (clientX: number, clientY: number) => {
      const svg = svgRef.current;
      if (!svg) return;
      const rect = svg.getBoundingClientRect();
      const cx = rect.left + rect.width / 2;
      const cy = rect.top + rect.height / 2;
      const dx = clientX - cx;
      const dy = clientY - cy;

      // Angle in degrees where 0 is 12 o'clock, negative is left, positive is right
      let deg = (Math.atan2(dx, -dy) * 180) / Math.PI;
      if (deg < MIN_ANGLE_DEG) {
        deg = deg < -170 ? MAX_ANGLE_DEG : MIN_ANGLE_DEG;
      } else if (deg > MAX_ANGLE_DEG) {
        deg = deg > 170 ? MIN_ANGLE_DEG : MAX_ANGLE_DEG;
      }
      const nextRatio = Math.max(0, Math.min(1, (deg - MIN_ANGLE_DEG) / SWEEP_DEG));
      onChangeAdc(Math.round(nextRatio * 4095));
    },
    [onChangeAdc]
  );

  const handlePointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    e.currentTarget.setPointerCapture(e.pointerId);
    isDraggingRef.current = true;
    updateFromPointer(e.clientX, e.clientY);
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!isDraggingRef.current) return;
    updateFromPointer(e.clientX, e.clientY);
  };

  const handlePointerUp = (e: React.PointerEvent<SVGSVGElement>) => {
    if (isDraggingRef.current) {
      isDraggingRef.current = false;
      e.currentTarget.releasePointerCapture(e.pointerId);
    }
  };

  const handleWheel = (e: React.WheelEvent<SVGSVGElement>) => {
    e.preventDefault();
    const step = e.shiftKey ? 150 : 40;
    const delta = e.deltaY < 0 ? step : -step;
    onChangeAdc(Math.max(0, Math.min(4095, clampedAdc + delta)));
  };

  const handleKeyDown = (e: React.KeyboardEvent<SVGSVGElement>) => {
    if (e.key === "ArrowRight" || e.key === "ArrowUp") {
      e.preventDefault();
      onChangeAdc(Math.min(4095, clampedAdc + 41));
    } else if (e.key === "ArrowLeft" || e.key === "ArrowDown") {
      e.preventDefault();
      onChangeAdc(Math.max(0, clampedAdc - 41));
    }
  };

  const pointerTip = polarToCartesian(80, 80, 38, angleDeg);
  const trackPath = describeArc(80, 80, 58, MIN_ANGLE_DEG, MAX_ANGLE_DEG);
  const activeArcPath =
    clampedAdc > 0 ? describeArc(80, 80, 58, MIN_ANGLE_DEG, Math.max(MIN_ANGLE_DEG + 0.5, angleDeg)) : "";

  return (
    <div className="pot-card">
      <div className="pot-header">
        <div>
          <h3>{label}</h3>
          <span className="sim-tag">SIMULATED SENSOR</span>
        </div>
        <div className="pot-readout-badge" style={{ borderColor: accentColor, color: accentColor }}>
          {convertedValue.toFixed(decimals)} {unit}
        </div>
      </div>

      <div className="pot-dial-wrap">
        <svg
          ref={svgRef}
          viewBox="0 0 160 150"
          className="pot-svg"
          role="slider"
          tabIndex={0}
          aria-label={`${label} virtual rotary potentiometer (simulated)`}
          aria-valuemin={0}
          aria-valuemax={4095}
          aria-valuenow={clampedAdc}
          onPointerDown={handlePointerDown}
          onPointerMove={handlePointerMove}
          onPointerUp={handlePointerUp}
          onWheel={handleWheel}
          onKeyDown={handleKeyDown}
        >
          {/* Outer tick marks */}
          {Array.from({ length: 11 }).map((_, idx) => {
            const tickAngle = MIN_ANGLE_DEG + (idx / 10) * SWEEP_DEG;
            const inner = polarToCartesian(80, 80, 65, tickAngle);
            const outer = polarToCartesian(80, 80, 71, tickAngle);
            return (
              <line
                key={idx}
                x1={inner.x}
                y1={inner.y}
                x2={outer.x}
                y2={outer.y}
                stroke={idx / 10 <= ratio ? accentColor : "#334155"}
                strokeWidth={idx % 5 === 0 ? 2.2 : 1.3}
                strokeLinecap="round"
              />
            );
          })}

          {/* Track arc */}
          <path d={trackPath} fill="none" stroke="#1e293b" strokeWidth={8} strokeLinecap="round" />

          {/* Active fill arc */}
          {activeArcPath && (
            <path d={activeArcPath} fill="none" stroke={accentColor} strokeWidth={8} strokeLinecap="round" />
          )}

          {/* Knob body */}
          <circle cx="80" cy="80" r="44" fill="#0f172a" stroke="#334155" strokeWidth="2" />
          <circle cx="80" cy="80" r="35" fill="#162033" stroke="#1e293b" strokeWidth="1" />

          {/* Knob indicator needle */}
          <line
            x1="80"
            y1="80"
            x2={pointerTip.x}
            y2={pointerTip.y}
            stroke={accentColor}
            strokeWidth="3.5"
            strokeLinecap="round"
          />
          <circle cx="80" cy="80" r="5" fill={accentColor} />

          {/* Min / Max labels */}
          <text x="20" y="138" fill="#64748b" fontSize="10" fontFamily="monospace">
            {minLabel}
          </text>
          <text x="140" y="138" fill="#64748b" fontSize="10" fontFamily="monospace" textAnchor="end">
            {maxLabel}
          </text>
        </svg>
      </div>

      <div className="pot-slider-block">
        <div className="pot-slider-labels">
          <span>Sync Slider (12-bit ADC)</span>
          <code>
            ADC: {clampedAdc} / 4095
          </code>
        </div>
        <input
          id={id}
          type="range"
          min={0}
          max={4095}
          step={1}
          value={clampedAdc}
          onChange={(e) => onChangeAdc(Number(e.target.value))}
          className="ecu-slider"
          style={{ accentColor }}
          aria-label={`${label} synchronized ADC slider`}
        />
      </div>

      <div className="pot-formula-row">
        <span>{formulaText}</span>
      </div>
    </div>
  );
};
