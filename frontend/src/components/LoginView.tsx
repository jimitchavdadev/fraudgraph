import React, { useState } from "react";
import { Network } from "lucide-react";

export function LoginView({
  demoMode,
  authError,
  onSignIn,
}: {
  demoMode: boolean;
  authError: string;
  onSignIn: (email: string, password: string) => void;
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");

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
          <input aria-label="Email" value={email} onChange={(e) => setEmail(e.target.value)} placeholder="analyst@company.com" className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-700 rounded text-white" />
          <input aria-label="Password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} placeholder="Password" className="w-full px-3 py-2 text-sm bg-slate-950 border border-slate-700 rounded text-white" />
          <button type="button" onClick={() => onSignIn(email, password)} className="w-full py-2.5 bg-rose-600 hover:bg-rose-700 text-white text-sm font-medium rounded">
            Sign In
          </button>
        </div>
        {demoMode && (
          <div className="pt-3 border-t border-slate-800 grid grid-cols-3 gap-2">
            {["lead@fraudgraph.demo", "analyst@fraudgraph.demo", "reviewer@fraudgraph.demo"].map((e) => (
              <button key={e} type="button" onClick={() => onSignIn(e, "DemoPass123!")} className="px-2 py-1.5 text-[11px] bg-slate-950 border border-slate-700 rounded text-slate-300 hover:text-white">
                {e.split("@")[0].toUpperCase()}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
