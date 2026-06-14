"use client";
import { fmtMoney, fmtPct } from "@/lib/api";

type Kpis = {
  total_market_cap: number;
  average_market_cap: number;
  average_price: number;
  total_volume_24h: number;
  highest_gainer: { name?: string; symbol?: string; price_change_24h?: number };
  most_volatile: { name?: string; symbol?: string };
};

export default function KpiCards({ data }: { data: Kpis }) {
  const cards = [
    { label: "Total Market Cap", value: fmtMoney(data.total_market_cap), tint: "bg-indigo-50" },
    { label: "24h Volume", value: fmtMoney(data.total_volume_24h), tint: "bg-cyan-50" },
    {
      label: "Top Gainer (24h)",
      value: data.highest_gainer?.name ?? "—",
      sub: fmtPct(data.highest_gainer?.price_change_24h),
      tint: "bg-emerald-50",
      good: (data.highest_gainer?.price_change_24h ?? 0) >= 0,
    },
    {
      label: "Most Volatile",
      value: data.most_volatile?.name ?? "—",
      sub: data.most_volatile?.symbol?.toUpperCase(),
      tint: "bg-amber-50",
    },
    { label: "Average Price", value: fmtMoney(data.average_price), tint: "bg-rose-50" },
  ];

  return (
    <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
      {cards.map((c) => (
        <div key={c.label} className={`card ${c.tint}`}>
          <div className="text-xs uppercase tracking-wide text-subtle">{c.label}</div>
          <div className="text-xl font-semibold mt-1 truncate">{c.value}</div>
          {c.sub && (
            <div className={`text-sm mt-1 ${c.good ? "text-success" : "text-subtle"}`}>
              {c.sub}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
