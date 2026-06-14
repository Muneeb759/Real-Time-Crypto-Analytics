const BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export const fetcher = async (path: string) => {
  const r = await fetch(`${BASE}${path}`, { cache: "no-store" });
  if (!r.ok) throw new Error(`API ${path} → ${r.status}`);
  return r.json();
};

export async function postJson(path: string, body?: any) {
  const r = await fetch(`${BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!r.ok) throw new Error(`POST ${path} → ${r.status}`);
  return r.json();
}

export function fmtMoney(v: number | null | undefined): string {
  if (v == null || isNaN(v as number)) return "—";
  const abs = Math.abs(v);
  if (abs >= 1e12) return `$${(v / 1e12).toFixed(2)}T`;
  if (abs >= 1e9) return `$${(v / 1e9).toFixed(2)}B`;
  if (abs >= 1e6) return `$${(v / 1e6).toFixed(2)}M`;
  if (abs >= 1e3) return `$${(v / 1e3).toFixed(2)}K`;
  return `$${v.toFixed(2)}`;
}

export function fmtPct(v: number | null | undefined): string {
  if (v == null || isNaN(v as number)) return "—";
  return `${v >= 0 ? "+" : ""}${v.toFixed(2)}%`;
}

export function classifyPct(v: number | null | undefined): string {
  if (v == null) return "text-subtle";
  return v >= 0 ? "text-success" : "text-danger";
}
