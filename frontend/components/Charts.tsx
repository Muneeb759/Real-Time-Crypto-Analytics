"use client";
import {
  BarChart, Bar, LineChart, Line, AreaChart, Area, PieChart, Pie, Cell,
  XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid, Legend,
} from "recharts";

type Row = Record<string, any>;

const axis = { stroke: "#9ca3af", fontSize: 12 };
const grid = "#e5e7eb";
const tooltipStyle = {
  background: "#ffffff",
  border: "1px solid #e5e7eb",
  borderRadius: 8,
  color: "#111827",
};

export function MarketCapChart({ data }: { data: Row[] }) {
  const rows = [...data]
    .sort((a, b) => (b.market_cap ?? 0) - (a.market_cap ?? 0))
    .slice(0, 15);
  return (
    <div className="card h-80">
      <h3 className="section-title">Market Cap (Top 15)</h3>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={rows}>
          <CartesianGrid stroke={grid} strokeDasharray="3 3" />
          <XAxis dataKey="symbol" {...axis} />
          <YAxis {...axis} tickFormatter={(v) => `${(v / 1e9).toFixed(0)}B`} />
          <Tooltip contentStyle={tooltipStyle} />
          <Bar dataKey="market_cap" fill="#6366f1" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function PriceChangeChart({ data }: { data: Row[] }) {
  const rows = [...data].sort(
    (a, b) => (b.price_change_24h ?? 0) - (a.price_change_24h ?? 0),
  );
  return (
    <div className="card h-80">
      <h3 className="section-title">24h Price Change (%)</h3>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={rows}>
          <CartesianGrid stroke={grid} strokeDasharray="3 3" />
          <XAxis dataKey="symbol" {...axis} />
          <YAxis {...axis} />
          <Tooltip contentStyle={tooltipStyle} />
          <Bar dataKey="price_change_24h" radius={[6, 6, 0, 0]}>
            {rows.map((r, i) => (
              <Cell key={i} fill={(r.price_change_24h ?? 0) >= 0 ? "#16a34a" : "#dc2626"} />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function VolumeChart({ data }: { data: Row[] }) {
  const rows = [...data]
    .sort((a, b) => (b.total_volume ?? 0) - (a.total_volume ?? 0))
    .slice(0, 15);
  return (
    <div className="card h-80">
      <h3 className="section-title">Volume Comparison</h3>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={rows}>
          <CartesianGrid stroke={grid} strokeDasharray="3 3" />
          <XAxis dataKey="symbol" {...axis} />
          <YAxis {...axis} tickFormatter={(v) => `${(v / 1e9).toFixed(0)}B`} />
          <Tooltip contentStyle={tooltipStyle} />
          <Bar dataKey="total_volume" fill="#06b6d4" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function VolatilityChart({ data }: { data: Row[] }) {
  return (
    <div className="card h-80">
      <h3 className="section-title">Volatility Ranking (Top 10)</h3>
      <ResponsiveContainer width="100%" height="85%">
        <BarChart data={data}>
          <CartesianGrid stroke={grid} strokeDasharray="3 3" />
          <XAxis dataKey="symbol" {...axis} />
          <YAxis {...axis} tickFormatter={(v) => `${(v / 1e9).toFixed(0)}B`} />
          <Tooltip contentStyle={tooltipStyle} />
          <Bar dataKey="volatility_score" fill="#f59e0b" radius={[6, 6, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

export function HistoryChart({ data, coin }: { data: Row[]; coin: string }) {
  return (
    <div className="card h-80">
      <h3 className="section-title">Price Trend · {coin.toUpperCase()}</h3>
      <ResponsiveContainer width="100%" height="85%">
        <AreaChart data={data}>
          <defs>
            <linearGradient id="priceGrad" x1="0" y1="0" x2="0" y2="1">
              <stop offset="5%" stopColor="#6366f1" stopOpacity={0.4} />
              <stop offset="95%" stopColor="#6366f1" stopOpacity={0} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke={grid} strokeDasharray="3 3" />
          <XAxis dataKey="extracted_at" {...axis}
            tickFormatter={(v) => new Date(v).toLocaleTimeString([], {
              hour: "2-digit", minute: "2-digit",
            })} />
          <YAxis {...axis} domain={["auto", "auto"]} />
          <Tooltip contentStyle={tooltipStyle} />
          <Area type="monotone" dataKey="current_price" stroke="#6366f1"
                fill="url(#priceGrad)" strokeWidth={2} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}

export function DominanceChart({ btc, eth }: { btc: number; eth: number }) {
  const others = Math.max(0, 100 - (btc || 0) - (eth || 0));
  const data = [
    { name: "BTC", value: btc, color: "#f7931a" },
    { name: "ETH", value: eth, color: "#627eea" },
    { name: "Others", value: others, color: "#9ca3af" },
  ];
  return (
    <div className="card h-80">
      <h3 className="section-title">Market Dominance</h3>
      <ResponsiveContainer width="100%" height="85%">
        <PieChart>
          <Pie data={data} dataKey="value" innerRadius={60} outerRadius={95}
               label={(d: any) => `${d.name} ${d.value?.toFixed(1)}%`}>
            {data.map((d, i) => <Cell key={i} fill={d.color} />)}
          </Pie>
          <Tooltip contentStyle={tooltipStyle} />
          <Legend />
        </PieChart>
      </ResponsiveContainer>
    </div>
  );
}

export function GlobalTrendChart({ data }: { data: Row[] }) {
  return (
    <div className="card h-80">
      <h3 className="section-title">Total Market Cap (Trend)</h3>
      <ResponsiveContainer width="100%" height="85%">
        <LineChart data={data}>
          <CartesianGrid stroke={grid} strokeDasharray="3 3" />
          <XAxis dataKey="extracted_at" {...axis}
            tickFormatter={(v) => new Date(v).toLocaleTimeString([], {
              hour: "2-digit", minute: "2-digit",
            })} />
          <YAxis {...axis} tickFormatter={(v) => `${(v / 1e12).toFixed(1)}T`} />
          <Tooltip contentStyle={tooltipStyle} />
          <Line type="monotone" dataKey="total_market_cap_usd"
                stroke="#6366f1" strokeWidth={2} dot={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
