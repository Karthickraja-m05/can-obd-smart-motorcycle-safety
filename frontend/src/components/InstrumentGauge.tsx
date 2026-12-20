import React from "react";

interface InstrumentGaugeProps {
  label: string;
  value: number | null;
  min: number;
  max: number;
  unit: string;
  decimals?: number;
  accentColor: string;
  subLabel?: string;
}

const START_ANGLE = -130;
const END_ANGLE = 130;
const SWEEP = END_ANGLE - START_ANGLE;

function polar(cx: number, cy: number, r: number, angleDeg: number) {
  const rad = ((angleDeg - 90) * Math.PI) / 180;
  return { x: cx + r * Math.cos(rad), y: cy + r * Math.sin(rad) };
}

function arcPath(cx: number, cy: number, r: number, start: number, end: number) {
  const s = polar(cx, cy, r, end);
  const e = polar(cx, cy, r, start);
  const large = end - start <= 180 ? "0" : "1";
  return `M ${s.x} ${s.y} A ${r} ${r} 0 ${large} 0 ${e.x} ${e.y}`;
}

export const InstrumentGauge: React.FC<InstrumentGaugeProps> = ({
  label,
  value,
  min,
  max,
  unit,
  decimals = 1,
  accentColor,
  subLabel,
}) => {
  const ratio =
    value === null ? 0 : Math.max(0, Math.min(1, (value - min) / Math.max(1e-6, max - min)));
  const activeEnd = START_ANGLE + ratio * SWEEP;
  const track = arcPath(75, 72, 54, START_ANGLE, END_ANGLE);
  const fill = ratio > 0 ? arcPath(75, 72, 54, START_ANGLE, Math.max(START_ANGLE + 1, activeEnd)) : "";

  return (
    <div className="gauge-card">
      <div className="gauge-label">{label}</div>
      <svg viewBox="0 0 150 120" className="gauge-svg" role="img" aria-label={`${label} gauge`}>
        <path d={track} fill="none" stroke="#1e293b" strokeWidth="10" strokeLinecap="round" />
        {fill && <path d={fill} fill="none" stroke={accentColor} strokeWidth="10" strokeLinecap="round" />}
        <text x="75" y="72" textAnchor="middle" fill="#f1f5f9" fontSize="20" fontWeight="800" fontFamily="monospace">
          {value === null ? "--" : value.toFixed(decimals)}
        </text>
        <text x="75" y="90" textAnchor="middle" fill="#94a3b8" fontSize="11" fontFamily="monospace">
          {unit}
        </text>
        <text x="20" y="114" fill="#64748b" fontSize="9.5" fontFamily="monospace">
          {min}
        </text>
        <text x="130" y="114" textAnchor="end" fill="#64748b" fontSize="9.5" fontFamily="monospace">
          {max}
        </text>
      </svg>
      {subLabel && <div className="gauge-sub">{subLabel}</div>}
    </div>
  );
};
