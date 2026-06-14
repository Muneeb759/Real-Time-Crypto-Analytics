"use client";
import { useState } from "react";
import useSWR from "swr";
import { fetcher, postJson, fmtMoney, fmtPct, classifyPct } from "@/lib/api";
import KpiCards from "@/components/KpiCards";
import {
  MarketCapChart, PriceChangeChart, VolumeChart, VolatilityChart,
  HistoryChart, DominanceChart, GlobalTrendChart,
} from "@/components/Charts";
import SnapshotTable from "@/components/SnapshotTable";
import FearGreedGauge from "@/components/FearGreedGauge";
import TrendingCoins from "@/components/TrendingCoins";
import Predictions from "@/components/Predictions";

const REFRESH = 60_000;

export default function Dashboard() {
  const [selected, setSelected] = useState("bitcoin");

  const { data: kpis } = useSWR("/api/kpis", fetcher, { refreshInterval: REFRESH });
  const { data: snapshot } = useSWR<any[]>("/api/snapshot", fetcher, { refreshInterval: REFRESH });
  const { data: volatility } = useSWR<any[]>("/api/volatility?n=10", fetcher, { refreshInterval: REFRESH });
  const { data: history } = useSWR<any[]>(
    selected ? `/api/history/${selected}?limit=80` : null,
    fetcher, { refreshInterval: REFRESH },
  );
  const { data: globalData } = useSWR<any>("/api/global", fetcher, { refreshInterval: REFRESH });
  const { data: globalHist } = useSWR<any[]>("/api/global/history?limit=60", fetcher, { refreshInterval: REFRESH });
  const { data: sentiment } = useSWR<any>("/api/sentiment", fetcher, { refreshInterval: REFRESH });
  const { data: trending } = useSWR<any[]>("/api/trending?n=10", fetcher, { refreshInterval: REFRESH });
  const { data: gainers } = useSWR<any[]>("/api/top-gainers?n=5", fetcher, { refreshInterval: REFRESH });
  const { data: losers } = useSWR<any[]>("/api/top-losers?n=5", fetcher, { refreshInterval: REFRESH });

  const runEtl = async () => {
    try {
      await postJson("/api/etl/run");
      alert("ETL run queued.");
    } catch (e: any) {
      alert("Failed: " + e.message);
    }
  };

  return (
    <main className="min-h-screen bg-white">
      <div className="max-w-7xl mx-auto p-6 space-y-6">

        <header className="flex items-center justify-between gap-4 flex-wrap">
          <div>
            <h1 className="text-3xl font-bold text-ink">📈 Crypto Analytics</h1>
            <p className="text-subtle text-sm">
              Multi-source · CoinGecko + Fear &amp; Greed · auto-refresh 60s
            </p>
          </div>
          <div className="flex items-center gap-2">
            <span className="pill bg-emerald-50 text-success">● Live</span>
            <button onClick={runEtl} className="btn-outline">Run ETL Now</button>
          </div>
        </header>

        {kpis && <KpiCards data={kpis} />}

        <section className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {globalData && (
            <DominanceChart
              btc={globalData.btc_dominance ?? 0}
              eth={globalData.eth_dominance ?? 0}
            />
          )}
          {sentiment && (
            <FearGreedGauge
              value={sentiment.value}
              classification={sentiment.classification}
            />
          )}
          {trending && <TrendingCoins data={trending} />}
        </section>

        <section className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <MovementCard title="Top Gainers (24h)" rows={gainers ?? []} positive />
          <MovementCard title="Top Losers (24h)" rows={losers ?? []} />
        </section>

        <section className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {snapshot && <MarketCapChart data={snapshot} />}
          {snapshot && <PriceChangeChart data={snapshot} />}
          {snapshot && <VolumeChart data={snapshot} />}
          {volatility && <VolatilityChart data={volatility} />}
        </section>

        {globalHist && globalHist.length > 1 && (
          <GlobalTrendChart data={globalHist} />
        )}

        {history && history.length > 0 && (
          <HistoryChart data={history} coin={selected} />
        )}

        {snapshot && (
          <SnapshotTable
            data={snapshot}
            onSelect={setSelected}
            selected={selected}
          />
        )}

        <Predictions selectedCoinId={selected} />

        <footer className="text-center text-xs text-subtle py-6">
          Data sources: CoinGecko · Alternative.me Fear &amp; Greed · Click a row to view trend
        </footer>
      </div>
    </main>
  );
}

function MovementCard({ title, rows, positive }: {
  title: string; rows: any[]; positive?: boolean;
}) {
  return (
    <div className="card">
      <h3 className="section-title">{title}</h3>
      {rows.length === 0 && <div className="text-subtle text-sm">Loading…</div>}
      <ul className="divide-y divide-border">
        {rows.map((r) => (
          <li key={r.symbol + r.name} className="flex items-center justify-between py-2">
            <div className="flex items-center gap-3">
              {r.image && <img src={r.image} className="w-6 h-6 rounded-full" alt="" />}
              <div>
                <div className="font-medium">{r.name}</div>
                <div className="text-xs text-subtle uppercase">{r.symbol}</div>
              </div>
            </div>
            <div className="text-right">
              <div className="text-sm">{fmtMoney(r.current_price)}</div>
              <div className={`text-sm ${classifyPct(r.price_change_24h)}`}>
                {fmtPct(r.price_change_24h)}
              </div>
            </div>
          </li>
        ))}
      </ul>
    </div>
  );
}
