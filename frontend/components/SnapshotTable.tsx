"use client";
import { useMemo, useState } from "react";
import { fmtMoney, fmtPct, classifyPct } from "@/lib/api";

type Row = Record<string, any>;
type SortKey =
  | "market_cap_rank" | "current_price" | "market_cap"
  | "total_volume" | "price_change_24h" | "volatility_score";

export default function SnapshotTable({
  data, onSelect, selected,
}: {
  data: Row[];
  onSelect: (coinId: string) => void;
  selected: string;
}) {
  const [q, setQ] = useState("");
  const [sortKey, setSortKey] = useState<SortKey>("market_cap_rank");
  const [asc, setAsc] = useState(true);

  const rows = useMemo(() => {
    const filtered = data.filter((r) => {
      const t = q.toLowerCase().trim();
      return !t || (
        (r.name?.toLowerCase().includes(t)) ||
        (r.symbol?.toLowerCase().includes(t))
      );
    });
    return [...filtered].sort((a, b) => {
      const av = a[sortKey] ?? (asc ? Infinity : -Infinity);
      const bv = b[sortKey] ?? (asc ? Infinity : -Infinity);
      return asc ? av - bv : bv - av;
    });
  }, [data, q, sortKey, asc]);

  const sortBy = (k: SortKey) => {
    if (k === sortKey) setAsc(!asc);
    else { setSortKey(k); setAsc(false); }
  };

  const Th = ({ k, label }: { k: SortKey; label: string }) => (
    <th onClick={() => sortBy(k)}
        className="text-left py-2 px-3 font-medium cursor-pointer select-none hover:text-ink">
      {label}{sortKey === k ? (asc ? " ↑" : " ↓") : ""}
    </th>
  );

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-3 gap-3">
        <h3 className="section-title mb-0">All Coins (Click row → trend)</h3>
        <input
          type="text"
          placeholder="Search name or symbol…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
          className="border border-border rounded-lg px-3 py-1.5 text-sm w-64
                     focus:outline-none focus:ring-2 focus:ring-accent/40"
        />
      </div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-sm">
          <thead className="text-subtle border-b border-border">
            <tr>
              <Th k="market_cap_rank" label="#" />
              <th className="text-left py-2 px-3 font-medium">Coin</th>
              <Th k="current_price" label="Price" />
              <Th k="market_cap" label="Market Cap" />
              <Th k="total_volume" label="Volume" />
              <Th k="price_change_24h" label="24h %" />
              <Th k="volatility_score" label="Volatility" />
            </tr>
          </thead>
          <tbody>
            {rows.map((r) => (
              <tr key={r.coin_id} onClick={() => onSelect(r.coin_id)}
                  className={`border-b border-border cursor-pointer hover:bg-muted ${
                    selected === r.coin_id ? "bg-indigo-50" : ""
                  }`}>
                <td className="py-2 px-3">{r.market_cap_rank ?? "—"}</td>
                <td className="py-2 px-3">
                  <div className="flex items-center gap-2">
                    {r.image && <img src={r.image} alt="" className="w-5 h-5 rounded-full" />}
                    <span>{r.name}</span>
                    <span className="text-subtle">({r.symbol?.toUpperCase()})</span>
                  </div>
                </td>
                <td className="py-2 px-3">{fmtMoney(r.current_price)}</td>
                <td className="py-2 px-3">{fmtMoney(r.market_cap)}</td>
                <td className="py-2 px-3">{fmtMoney(r.total_volume)}</td>
                <td className={`py-2 px-3 ${classifyPct(r.price_change_24h)}`}>
                  {fmtPct(r.price_change_24h)}
                </td>
                <td className="py-2 px-3">{fmtMoney(r.volatility_score)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
