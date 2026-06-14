"use client";
import { useEffect, useState } from "react";
import useSWR from "swr";
import { fetcher, fmtMoney, fmtPct, classifyPct } from "@/lib/api";

type Coin = { coin_id: string; name: string; symbol: string; image?: string | null };
type Status = {
  models_ready: boolean;
  meta?: {
    horizon_minutes?: number;
    buy_threshold_pct?: number;
    rows_used?: number;
    classifier?: { best_model?: string; f1?: number; accuracy?: number; auc?: number };
    regressor?: { best_model?: string; rmse?: number; mae?: number; r2?: number };
    trained_at?: string;
  };
};
type Recommendation = {
  coin_id: string;
  name: string;
  symbol: string;
  image?: string | null;
  recommendation: "BUY" | "DON'T BUY";
  confidence: number;
  current_price: number;
  expected_price: number;
  expected_change_pct: number;
  horizon_minutes: number;
  horizon_label: string;
  classifier_model?: string;
  regressor_model?: string;
};

const HORIZON_OPTIONS = [
  { label: "5 minutes", steps: 1 },
  { label: "30 minutes", steps: 6 },
  { label: "1 hour", steps: 12 },
  { label: "4 hours", steps: 48 },
  { label: "24 hours", steps: 288 },
];

export default function Predictions({ selectedCoinId }: { selectedCoinId?: string }) {
  const [horizonSteps, setHorizonSteps] = useState(12);
  const [selectedCoin, setSelectedCoin] = useState<string>("");
  const [rec, setRec] = useState<Recommendation | null>(null);
  const [recErr, setRecErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const { data: status } = useSWR<Status>("/api/ml/status", fetcher, {
    refreshInterval: 8_000,
  });
  const { data: coins } = useSWR<Coin[]>("/api/ml/coins", fetcher, {
    refreshInterval: 60_000,
  });

  // Sync selectedCoin from dashboard selection prop
  useEffect(() => {
    if (selectedCoinId) {
      setSelectedCoin(selectedCoinId);
    }
  }, [selectedCoinId]);

  // Set default coin if none selected
  useEffect(() => {
    if (!selectedCoin && coins && coins.length > 0) {
      setSelectedCoin(coins[0].coin_id);
    }
  }, [coins, selectedCoin]);

  const askRecommendation = async () => {
    if (!selectedCoin) return;
    setLoading(true);
    setRecErr(null);
    setRec(null);
    try {
      const r = await fetcher(`/api/ml/recommend/${selectedCoin}?horizon_steps=${horizonSteps}`);
      setRec(r);
    } catch (e: any) {
      setRecErr(e.message);
    } finally {
      setLoading(false);
    }
  };

  // Auto-fetch prediction when coin or horizon changes
  useEffect(() => {
    if (selectedCoin) {
      askRecommendation();
    }
  }, [selectedCoin, horizonSteps]);

  const meta = status?.meta ?? {};
  const ready = status?.models_ready ?? false;

  return (
    <section className="card space-y-5">
      <header className="flex items-start justify-between gap-3 flex-wrap">
        <div>
          <h2 className="text-xl font-semibold text-ink">
            🤖 Buy Advisor (PyCaret)
          </h2>
          <p className="text-sm text-subtle max-w-2xl">
            PyCaret runs locally, compares every algorithm, and we keep the
            single best classifier (by <strong>F1</strong>) plus the single best
            regressor (by <strong>RMSE</strong>). Ask for a coin to get a
            <strong> BUY / DON'T BUY</strong> verdict + expected future price.
          </p>
        </div>
      </header>

      {/* Recommendation */}
      <div className="rounded-xl border border-border p-4 space-y-3">
        <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
          <div className="md:col-span-2">
            <Field label="Pick a coin">
              <select
                value={selectedCoin}
                onChange={(e) => setSelectedCoin(e.target.value)}
                className="input"
                disabled={!coins || coins.length === 0}
              >
                {coins?.map((c) => (
                  <option key={c.coin_id} value={c.coin_id}>
                    {c.name} ({c.symbol?.toUpperCase()})
                  </option>
                ))}
              </select>
            </Field>
          </div>
          <div className="md:col-span-2">
            <Field label="Prediction horizon">
              <select
                value={horizonSteps}
                onChange={(e) => setHorizonSteps(Number(e.target.value))}
                className="input"
              >
                {HORIZON_OPTIONS.map((o) => (
                  <option key={o.steps} value={o.steps}>{o.label}</option>
                ))}
              </select>
            </Field>
          </div>
          <button
            onClick={askRecommendation}
            disabled={!selectedCoin || loading}
            className="btn-primary"
          >
            {loading ? "Analyzing…" : "Get Recommendation"}
          </button>
        </div>

        <div className="flex items-center gap-2 text-xs text-subtle">
          <span className={`pill ${ready ? "bg-emerald-50 text-success" : "bg-amber-50 text-amber-700"}`}>
            {ready ? "PyCaret ready" : "PyCaret will auto-train on first request"}
          </span>
          {ready && meta.classifier?.best_model && (
            <span>
              Best classifier: <strong>{meta.classifier.best_model}</strong> ·
              F1={meta.classifier.f1?.toFixed(3)} | Best regressor:{" "}
              <strong>{meta.regressor?.best_model}</strong> ·
              RMSE={meta.regressor?.rmse?.toFixed(3)}
            </span>
          )}
        </div>

        {recErr && <p className="text-sm text-danger">{recErr}</p>}

        {rec && (
          <div className="mt-3 rounded-xl border border-border bg-white p-5 grid grid-cols-1 md:grid-cols-5 gap-4">
            <div className="flex items-center gap-3 md:col-span-2">
              {rec.image && <img src={rec.image} className="w-10 h-10 rounded-full" alt="" />}
              <div>
                <div className="text-lg font-semibold">{rec.name}</div>
                <div className="text-sm text-subtle">{rec.symbol}</div>
              </div>
            </div>

            <div className="flex flex-col items-start justify-center">
              <div className="text-xs uppercase text-subtle">Recommendation</div>
              <div className={`text-2xl font-bold ${
                rec.recommendation === "BUY" ? "text-success" : "text-danger"
              }`}>
                {rec.recommendation}
              </div>
              <div className="text-xs text-subtle">
                confidence {(rec.confidence * 100).toFixed(1)}%
              </div>
            </div>

            <div>
              <div className="text-xs uppercase text-subtle">Current Price</div>
              <div className="text-xl font-semibold">
                {fmtMoney(rec.current_price)}
              </div>
            </div>

            <div>
              <div className="text-xs uppercase text-subtle">
                Expected · {rec.horizon_label}
              </div>
              <div className="text-xl font-semibold">
                {fmtMoney(rec.expected_price)}
              </div>
              <div className={`text-sm ${classifyPct(rec.expected_change_pct)}`}>
                {fmtPct(rec.expected_change_pct)}
              </div>
            </div>

            <div className="md:col-span-5 text-xs text-subtle border-t border-border pt-3">
              Powered by <strong>{rec.classifier_model}</strong> (classifier) and{" "}
              <strong>{rec.regressor_model}</strong> (regressor) — chosen as the
              best F1 / lowest RMSE on your local data.
            </div>
          </div>
        )}
      </div>
    </section>
  );
}

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <label className="block">
      <span className="text-xs uppercase text-subtle">{label}</span>
      <div className="mt-1">{children}</div>
    </label>
  );
}

