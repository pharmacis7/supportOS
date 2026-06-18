"use client";
import { useEffect, useState } from "react";
import { BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer } from "recharts";

const BACKEND = process.env.NEXT_PUBLIC_BACKEND ?? "http://localhost:8000";

type M = {
  total_tickets: number; deflection_rate: number; dollars_saved: number;
  dollars_spent: number; net_roi: number; cost_per_resolution: number;
  escalation_rate: number; spend_by_tier: Record<string, number>;
};

export default function Page() {
  const [m, setM] = useState<M | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const load = () =>
      fetch(`${BACKEND}/metrics`)
        .then(r => {
          if (!r.ok) throw new Error(`Backend returned ${r.status}`);
          return r.json();
        })
        .then(data => { setM(data); setError(null); })
        .catch(err => setError(err.message));
    load();
    const id = setInterval(load, 5000);
    return () => clearInterval(id);
  }, []);

  if (error) return (
    <main style={{ padding: 40, fontFamily: "system-ui" }}>
      <h1 style={{ fontWeight: 500 }}>Support Operator — live ROI</h1>
      <p style={{ color: "#c00", marginTop: 16 }}>
        Could not reach backend: {error}
      </p>
      <p style={{ color: "#666", marginTop: 8 }}>
        Make sure the backend is running at {BACKEND}
      </p>
    </main>
  );

  if (!m) return <main style={{ padding: 40 }}>Loading…</main>;

  const card = (label: string, value: string, big = false) => (
    <div style={{ padding: 24, border: "1px solid #e5e5e5", borderRadius: 12, minWidth: 200 }}>
      <div style={{ color: "#666", fontSize: 13 }}>{label}</div>
      <div style={{ fontSize: big ? 40 : 26, fontWeight: 500 }}>{value}</div>
    </div>
  );

  const tierData = Object.entries(m.spend_by_tier).map(([stage, usd]) => ({ stage, usd }));

  return (
    <main style={{ padding: 40, fontFamily: "system-ui" }}>
      <h1 style={{ fontWeight: 500 }}>Support Operator — live ROI</h1>

      <div style={{ display: "flex", gap: 16, flexWrap: "wrap", marginTop: 24 }}>
        {card("Net ROI", `$${m.net_roi.toFixed(2)}`, true)}
        {card("Dollars saved", `$${m.dollars_saved.toFixed(2)}`)}
        {card("Token spend", `$${m.dollars_spent.toFixed(2)}`)}
        {card("Deflection rate", `${(m.deflection_rate * 100).toFixed(0)}%`)}
        {card("Cost / resolution", `$${m.cost_per_resolution.toFixed(4)}`)}
        {card("Tickets handled", `${m.total_tickets}`)}
        {card("Escalation rate", `${(m.escalation_rate * 100).toFixed(0)}%`)}
      </div>

      <section style={{ marginTop: 40 }}>
        <h2 style={{ fontWeight: 500, fontSize: 18 }}>Spend by tier</h2>
        <div style={{ width: "100%", height: 280, marginTop: 12 }}>
          <ResponsiveContainer>
            <BarChart data={tierData} margin={{ top: 8, right: 16, bottom: 8, left: 8 }}>
              <XAxis dataKey="stage" />
              <YAxis tickFormatter={(v: number) => `$${v}`} />
              <Tooltip formatter={(v) => `$${Number(v).toFixed(4)}`} />
              <Bar dataKey="usd" radius={[6, 6, 0, 0]} fill="#4f46e5" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </section>
    </main>
  );
}
