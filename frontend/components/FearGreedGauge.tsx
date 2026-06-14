"use client";

export default function FearGreedGauge({
  value,
  classification,
}: { value?: number | null; classification?: string | null }) {
  const v = Math.max(0, Math.min(100, value ?? 0));
  const colorFor = (n: number) =>
    n < 25 ? "#dc2626" :
    n < 45 ? "#f97316" :
    n < 55 ? "#f59e0b" :
    n < 75 ? "#84cc16" : "#16a34a";
  const color = colorFor(v);

  // Half-doughnut via SVG arc
  const cx = 100, cy = 100, r = 80;
  const startAngle = 180, endAngle = 0;
  const angle = startAngle - (v / 100) * (startAngle - endAngle);
  const toXY = (a: number) => {
    const rad = (a * Math.PI) / 180;
    return [cx + r * Math.cos(rad), cy - r * Math.sin(rad)];
  };
  const [sx, sy] = toXY(startAngle);
  const [ex, ey] = toXY(angle);
  const largeArc = startAngle - angle > 180 ? 1 : 0;
  const arcPath = `M ${sx} ${sy} A ${r} ${r} 0 ${largeArc} 1 ${ex} ${ey}`;
  const bgPath = `M ${cx - r} ${cy} A ${r} ${r} 0 1 1 ${cx + r} ${cy}`;

  return (
    <div className="card flex flex-col items-center">
      <h3 className="section-title self-start">Fear &amp; Greed Index</h3>
      <svg viewBox="0 0 200 130" className="w-full max-w-xs">
        <path d={bgPath} stroke="#e5e7eb" strokeWidth={16} fill="none" strokeLinecap="round" />
        <path d={arcPath} stroke={color} strokeWidth={16} fill="none" strokeLinecap="round" />
        <text x={100} y={95} textAnchor="middle" fontSize="36" fontWeight="700" fill="#111827">
          {value ?? "—"}
        </text>
        <text x={100} y={120} textAnchor="middle" fontSize="14" fill="#6b7280">
          {classification ?? "Unknown"}
        </text>
      </svg>
      <div className="text-xs text-subtle text-center mt-1">
        0 = Extreme Fear · 100 = Extreme Greed
      </div>
    </div>
  );
}
