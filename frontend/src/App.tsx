import React, { useEffect, useState } from "react";
import { LogOut, Network } from "lucide-react";
import { clearToken, fgFetch, getToken, setToken } from "./api";
import { CaseDetailPanel } from "./components/CaseDetailPanel";
import { GraphExplorer } from "./components/GraphExplorer";
import { IngestPanel } from "./components/IngestPanel";
import { LoginView } from "./components/LoginView";
import { TransactionFeed } from "./components/TransactionFeed";
import type { AnalystUser, FraudCase, OverviewStats, SubgraphPayload, TransactionRecord } from "./types";

export default function App() {
  const [user, setUser] = useState<AnalystUser | null>(null);
  const [demoMode, setDemoMode] = useState(false);
  const [authError, setAuthError] = useState("");
  const [workspaceError, setWorkspaceError] = useState("");
  const [overview, setOverview] = useState<OverviewStats | null>(null);
  const [cases, setCases] = useState<FraudCase[]>([]);
  const [transactions, setTransactions] = useState<TransactionRecord[]>([]);
  const [queueTab, setQueueTab] = useState<"cases" | "transactions">("cases");
  const [minScore, setMinScore] = useState(0);
  const [selectedCase, setSelectedCase] = useState<FraudCase | null>(null);
  const [subgraph, setSubgraph] = useState<SubgraphPayload | null>(null);

  const loadWorkspace = async (scoreFilter = minScore) => {
    setWorkspaceError("");
    try {
      const [ov, cs, txs] = await Promise.all([
        fgFetch<OverviewStats>("/overview"),
        fgFetch<FraudCase[]>("/cases"),
        fgFetch<TransactionRecord[]>(`/transactions?min_score=${scoreFilter}&limit=50`),
      ]);
      setOverview(ov);
      setCases(cs);
      setTransactions(txs);
      const active = selectedCase ? cs.find((c) => c.id === selectedCase.id) || cs[0] : cs[0];
      if (active) {
        setSelectedCase(active);
        const sub = await fgFetch<SubgraphPayload>(`/graph/subgraph/${encodeURIComponent(active.transaction.source_account)}?depth=2`);
        setSubgraph(sub);
      }
    } catch (err) {
      setWorkspaceError(err instanceof Error ? err.message : "Failed to load workspace data");
    }
  };

  useEffect(() => {
    fgFetch<{ demo_mode?: boolean }>("/health")
      .then((h) => setDemoMode(Boolean(h.demo_mode)))
      .catch(() => setDemoMode(false));
    if (!getToken()) return;
    fgFetch<AnalystUser>("/auth/me")
      .then((u) => {
        setUser(u);
        return loadWorkspace();
      })
      .catch(() => clearToken());
  }, []);

  const signIn = async (email: string, password: string) => {
    setAuthError("");
    try {
      const res = await fgFetch<{ access_token: string; user: AnalystUser }>("/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(res.access_token);
      setUser(res.user);
      await loadWorkspace();
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Login failed");
    }
  };

  const signOut = () => {
    clearToken();
    setUser(null);
    setOverview(null);
    setCases([]);
    setTransactions([]);
    setSelectedCase(null);
    setSubgraph(null);
    setAuthError("");
    setWorkspaceError("");
  };

  const inspectEntity = async (entityId: string) => {
    setWorkspaceError("");
    try {
      const sub = await fgFetch<SubgraphPayload>(`/graph/subgraph/${encodeURIComponent(entityId)}?depth=2`);
      setSubgraph(sub);
    } catch (err) {
      setWorkspaceError(err instanceof Error ? err.message : "Failed to load entity subgraph");
    }
  };

  if (!user) return <LoginView demoMode={demoMode} authError={authError} onSignIn={signIn} />;

  const canInvestigate = user.role !== "VIEWER";

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <header className="border-b border-slate-800 bg-slate-900/90 px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap items-center gap-2.5">
          <Network className="w-5 h-5 text-rose-500" />
          <span className="font-semibold text-white">FraudGraph</span>
          {overview && (
            <span className={`text-xs px-2 py-0.5 rounded border ${overview.demo_mode ? "bg-amber-950/70 border-amber-700 text-amber-300" : "bg-emerald-950/70 border-emerald-700 text-emerald-300"}`}>
              {overview.demo_mode ? "Demo Dataset" : "Live Workspace"} · {overview.neo4j_connected ? "Neo4j+NX" : "NetworkX"} · ML:{overview.ml_model_source}
            </span>
          )}
        </div>
        <div className="flex items-center gap-3 text-xs">
          <span className="text-slate-300">{user.email} ({user.role})</span>
          <button type="button" onClick={signOut} className="inline-flex items-center gap-1 px-2.5 py-1.5 border border-slate-700 rounded text-slate-300 hover:text-white">
            <LogOut className="w-3.5 h-3.5" /> Sign Out
          </button>
        </div>
      </header>

      <main className="max-w-7xl mx-auto p-6 space-y-6">
        {workspaceError && <div role="alert" className="p-3 rounded-lg border border-rose-800 bg-rose-950/60 text-xs text-rose-300">{workspaceError}</div>}
        {overview && (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
            <Stat label="Transactions" val={overview.total_transactions} />
            <Stat label="High-Risk Alerts" val={overview.high_risk_alerts} accent="text-rose-400" />
            <Stat label="Open Cases" val={overview.open_cases} accent="text-amber-400" />
            <Stat label="Confirmed Fraud" val={overview.confirmed_fraud_cases} />
            <Stat label="Graph Entities" val={`${overview.graph_nodes} / ${overview.graph_edges}`} />
          </div>
        )}

        {canInvestigate && <IngestPanel onIngested={() => loadWorkspace()} />}

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <section className="lg:col-span-5 rounded-xl border border-slate-800 bg-slate-900/70 p-4 space-y-2 max-h-[620px] overflow-y-auto">
            <div className="flex gap-1.5 mb-2">
              <button type="button" onClick={() => setQueueTab("cases")} className={`px-2.5 py-1 text-xs rounded font-medium ${queueTab === "cases" ? "bg-rose-600 text-white" : "bg-slate-950 text-slate-400"}`}>
                Cases ({cases.length})
              </button>
              <button type="button" onClick={() => setQueueTab("transactions")} className={`px-2.5 py-1 text-xs rounded font-medium ${queueTab === "transactions" ? "bg-rose-600 text-white" : "bg-slate-950 text-slate-400"}`}>
                Transactions ({transactions.length})
              </button>
            </div>
            {queueTab === "cases" ? (
              cases.map((c) => (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => { setSelectedCase(c); inspectEntity(c.transaction.source_account); }}
                  className={`w-full text-left p-3 rounded-lg border transition ${selectedCase?.id === c.id ? "border-rose-500 bg-slate-800/80" : "border-slate-800 bg-slate-950/60 hover:bg-slate-900"}`}
                >
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-mono text-rose-400 font-semibold">Score {c.transaction.anomaly_score}</span>
                    <span className="text-slate-400">{c.status}</span>
                  </div>
                  <div className="text-xs font-medium text-slate-100 mt-1 truncate">{c.title}</div>
                  <div className="text-[11px] text-slate-400 mt-0.5 num-tabular">
                    {c.transaction.currency} {c.transaction.amount.toLocaleString()} · {c.transaction.device_id}
                  </div>
                </button>
              ))
            ) : (
              <TransactionFeed transactions={transactions} minScore={minScore} onMinScoreChange={(v) => { setMinScore(v); loadWorkspace(v); }} onSelectAccount={inspectEntity} />
            )}
          </section>

          <section className="lg:col-span-7 space-y-4">
            <GraphExplorer subgraph={subgraph} onSelectEntity={inspectEntity} />
            <CaseDetailPanel fraudCase={selectedCase} analystEmail={user.email} canInvestigate={canInvestigate} onUpdated={() => loadWorkspace()} />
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
