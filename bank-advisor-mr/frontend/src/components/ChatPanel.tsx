"use client";

import { useChat } from "@livekit/components-react";
import { useState, useRef, useEffect } from "react";

interface Props {
  token: string;
  serverUrl: string;
}

const CITIES  = ["Nouakchott", "Nouadhibou", "Kiffa", "Zouérat", "Atar", "Kaédi"];
const NEEDS   = ["mobile", "loan", "card", "account", "transfer", "islamic"];

export default function ChatPanel({ token, serverUrl }: Props) {
  const [city,    setCity]    = useState("Nouakchott");
  const [need,    setNeed]    = useState("mobile");
  const [history, setHistory] = useState<Record<string, number>>({});
  const [recs,    setRecs]    = useState<any[] | null>(null);
  const [loading, setLoading] = useState(false);

  async function fetchRecommendation() {
    setLoading(true);
    try {
      const res = await fetch("http://localhost:8001/recommend", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ city, need, history }),
      });
      const data = await res.json();
      setRecs(data.recommendations);
    } catch {
      alert("Backend not reachable.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="bg-white/5 rounded-2xl border border-white/10 p-6 flex flex-col gap-5 overflow-y-auto">
      <h2 className="text-white font-semibold text-xl">💬 Quick Recommendation</h2>

      {/* City selector */}
      <div>
        <label className="text-slate-400 text-xs uppercase tracking-wider mb-2 block">City</label>
        <div className="flex flex-wrap gap-2">
          {CITIES.map((c) => (
            <button key={c} onClick={() => setCity(c)}
              className={`px-3 py-1.5 rounded-xl text-sm font-medium transition-colors
                ${city === c
                  ? "bg-emerald-500 text-white"
                  : "bg-white/10 text-slate-300 hover:bg-white/20"}`}>
              {c}
            </button>
          ))}
        </div>
      </div>

      {/* Need selector */}
      <div>
        <label className="text-slate-400 text-xs uppercase tracking-wider mb-2 block">I need…</label>
        <div className="flex flex-wrap gap-2">
          {NEEDS.map((n) => (
            <button key={n} onClick={() => setNeed(n)}
              className={`px-3 py-1.5 rounded-xl text-sm font-medium capitalize transition-colors
                ${need === n
                  ? "bg-emerald-500 text-white"
                  : "bg-white/10 text-slate-300 hover:bg-white/20"}`}>
              {n}
            </button>
          ))}
        </div>
      </div>

      {/* Get recommendation button */}
      <button onClick={fetchRecommendation} disabled={loading}
        className="bg-emerald-500 hover:bg-emerald-400 disabled:bg-emerald-900
                   text-white font-semibold py-3 rounded-xl transition-colors">
        {loading ? "Searching…" : "Get Recommendation"}
      </button>

      {/* Results */}
      {recs && (
        <div className="space-y-3">
          <h3 className="text-slate-300 text-sm font-semibold uppercase tracking-wider">
            Top Banks for {need} in {city}
          </h3>
          {recs.map((rec, i) => (
            <div key={rec.bank}
              className={`rounded-xl p-4 border transition-all
                ${i === 0
                  ? "bg-emerald-500/15 border-emerald-500/40"
                  : "bg-white/5 border-white/10"}`}>
              <div className="flex items-start justify-between">
                <div>
                  <p className="text-white font-semibold">
                    {i === 0 ? "🏆 " : `${i + 1}. `}{rec.bank}
                  </p>
                  <p className="text-slate-400 text-xs mt-1">{rec.description}</p>
                </div>
                <div className="text-right shrink-0 ml-3">
                  <p className="text-emerald-400 font-bold text-lg">
                    {rec.avg_rating.toFixed(1)}★
                  </p>
                  <p className="text-slate-500 text-xs">{rec.n_reviews} reviews</p>
                </div>
              </div>
              <div className="mt-2 flex gap-2">
                {Object.entries(rec.weights as Record<string, number>).map(([k, v]) => (
                  <span key={k} className="text-xs bg-white/10 text-slate-400 px-2 py-0.5 rounded-full">
                    {k.toUpperCase()} {Math.round(v * 100)}%
                  </span>
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
