"use client";

type Row = {
  coin_id: string;
  name: string;
  symbol: string;
  thumb?: string | null;
  market_cap_rank?: number | null;
  score?: number | null;
};

export default function TrendingCoins({ data }: { data: Row[] }) {
  return (
    <div className="card">
      <h3 className="section-title">🔥 Trending on CoinGecko</h3>
      {data.length === 0 && (
        <div className="text-subtle text-sm">No trending data yet.</div>
      )}
      <ul className="space-y-2">
        {data.map((r) => (
          <li key={r.coin_id}
              className="flex items-center justify-between border-b border-border last:border-0 py-2">
            <div className="flex items-center gap-3">
              {r.thumb && (
                <img src={r.thumb} alt="" className="w-6 h-6 rounded-full" />
              )}
              <div>
                <div className="font-medium">{r.name}</div>
                <div className="text-xs text-subtle uppercase">{r.symbol}</div>
              </div>
            </div>
            <div className="text-sm text-subtle">
              {r.market_cap_rank ? `#${r.market_cap_rank}` : "—"}
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
