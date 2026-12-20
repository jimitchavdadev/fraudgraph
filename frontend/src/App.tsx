import React, { useEffect, useState } from "react";
import { LogOut, Network } from "lucide-react";
import { clearToken, fgFetch, getToken, setToken } from "./api";
import { CaseDetailPanel } from "./components/CaseDetailPanel";
import { GraphExplorer } from "./components/GraphExplorer";
import { IngestPanel } from "./components/IngestPanel";
import type { AnalystUser, FraudCase, SubgraphPayload } from "./types";

interface OverviewStats {
  total_transactions: number;
  high_risk_alerts: number;
  open_cases: number;
  confirmed_fraud_cases: number;
  graph_nodes: number;
  graph_edges: number;
}

export default function App() {
  const [user, setUser] = useState<AnalystUser | null>(null);
  const [email, setEmail] = useState("lead@fraudgraph.demo");
  const [password, setPassword] = useState("DemoPass123!");
  const [authError, setAuthError] = useState("");
  const [overview, setOverview] = useState<OverviewStats | null>(null);
  const [cases, setCases] = useState<FraudCase[]>([]);
  const [selectedCase, setSelectedCase] = useState<FraudCase | null>(null);
  const [subgraph, setSubgraph] = useState<SubgraphPayload | null>(null);

  const loadWorkspace = async () => {
    const [ov, cs] = await Promise.all([
      fgFetch<OverviewStats>("/overview"),
      fgFetch<FraudCase[]>("/cases"),
    ]);
    setOverview(ov);
    setCases(cs);
    const active = selectedCase ? cs.find((c) => c.id === selectedCase.id) || cs[0] : cs[0];
    if (active) {
      setSelectedCase(active);
      const sub = await fgFetch<SubgraphPayload>(`/graph/subgraph/${active.transaction.source_account}?depth=2`);
      setSubgraph(sub);
    }
  };

  useEffect(() => {
    if (!getToken()) return;
    fgFetch<AnalystUser>("/auth/me")
      .then((u) => {
        setUser(u);
        return loadWorkspace();
      })
      .catch(() => clearToken());
  }, []);

  const signIn = async (demoEmail?: string) => {
    setAuthError("");
    try {
      const res = await fgFetch<{ access_token: string; user: AnalystUser }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email: demoEmail || email, password }),
      });
      setToken(res.access_token);
      setUser(res.user);
      await loadWorkspace();
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Login failed");
    }
  };

  const inspectEntity = async (entityId: string) => {
    const sub = await fgFetch<SubgraphPayload>(`/graph/subgraph/${encodeURIComponent(entityId)}?depth=2`);
    setSubgraph(sub);
  };

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-950 px-4">
        <div className="w-full max-w-md rounded-xl border border-slate-800 bg-slate-900 p-7 space-y-5">
          <div className="flex items-center gap-2.5">
            <Network className="w-7 h-7 text-rose-500" />
            <div>
              <h1 className="text-xl font-semibold text-white">FraudGraph</h1>
              <p className="text-xs text-slate-400">Graph Anomaly & Financial Investigation Workbench</p>
            </div>
          </div>
          {authError && <div role="alert" className="text-xs text-rose-400">{authError}</div>}
          <div className="space-y-3">
            <input aria-label="Email" value={email} onChange={(e) => setEmail(e.target.value)} className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-700 rounded text-white" />
            <input aria-label="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-700 rounded text-white" />
            <button type="button" onClick={() => signIn()} className="w-full py-2.5 bg-rose-600 hover:bg-rose-700 text-white text-sm font-medium rounded">
              Sign In
            </button>
          </div>
          <div className="pt-3 border-t border-slate-800 grid grid-cols-3 gap-2">
            {["lead@fraudgraph.demo", "analyst@fraudgraph.demo", "reviewer@fraudgraph.demo"].map((e) => (
              <button key={e} type="button" onClick={() => signIn(e)} className="px-2 py-1.5 text-[11px] bg-slate-950 border border-slate-700 rounded text-slate-300 hover:text-white">
                {e.split("@")[0].toUpperCase()}
              </button>
            ))}
          </div>
        </div>
      </div>
    );
  }

  const canInvestigate = user.role !== "VIEWER";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/90 px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <Network className="w-5 h-5 text-rose-500" />
          <span className="font-semibold text-white">FraudGraph</span>
          <span className="text-xs px-2 py-0.5 rounded bg-amber-950/70 border border-amber-700 text-amber-300">
            Demo Ring Dataset Active
          </span>
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="text-slate-300">{user.email} ({user.role})</span>
          <button type="button" onClick={() => { clearToken(); setUser(null); }} className="inline-flex items-center gap-1 px-2.5 py-1.5 border border-slate-700 rounded text-slate-300 hover:text-white">
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        {overview && (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <Stat label="Transactions" val={overview.total_transactions} />
            <Stat label="High-Risk Alerts" val={overview.high_risk_alerts} accent="text-rose-400" />
            <Stat label="Open Cases" val={overview.open_cases} accent="text-amber-400" />
            <Stat label="Confirmed Fraud" val={overview.confirmed_fraud_cases} />
            <Stat label="Graph Entities" val={`${overview.graph_nodes} / ${overview.graph_edges}`} />
          </div>
        )}

        {canInvestigate && <IngestPanel onIngested={loadWorkspace} />}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <section className="lg:col-span-5 rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2 max-h-[620px] overflow-y-auto">
            <h2 className="text-sm font-semibold text-white mb-2">Alert & Case Queue ({cases.length})</h2>
            {cases.map((c) => (
              <button
                key={c.id}
                type="button"
                onClick={() => {
                  setSelectedCase(c);
                  inspectEntity(c.transaction.source_account);
                }}
                className={`w-full text-left p-3 rounded-lg border transition ${
                  selectedCase?.id === c.id ? "border-rose-500 bg-slate-800/80" : "border-slate-800 bg-slate-950/60 hover:bg-slate-900"
                }`}
              >
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono text-rose-400 font-semibold">Score {c.transaction.anomaly_score}</span>
                  <span className="text-slate-400">{c.status}</span>
                </div>
                <div className="text-xs font-medium text-slate-100 mt-1 truncate">{c.title}</div>
                <div className="text-[11px] text-slate-400 mt-0.5 num-tabular">
                  ${c.transaction.amount.toLocaleString()} · {c.transaction.device_id}
                </div>
              </button>
            ))}
          </section>

          <section className="lg:col-span-7 space-y-4">
            <GraphExplorer subgraph={subgraph} onSelectEntity={inspectEntity} />
            <CaseDetailPanel fraudCase={selectedCase} canInvestigate={canInvestigate} onUpdated={loadWorkspace} />
          </section>
        </div>
      </main>
    </div>
  );
}

function Stat({ label, val, accent = "text-white" }: { label: string; val: number | string; accent?: string }) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4">
      <div className="text-[11px] uppercase tracking-wider text-slate-400">{label}</div>
      <div className={`text-xl font-semibold mt-1 num-tabular ${accent}`}>{val}</div>
    </div>
  );
}
