import React, { useState } from "react";
import { ShieldAlert, ThumbsDown, ThumbsUp } from "lucide-react";
import { fgFetch } from "../api";
import type { FraudCase } from "../types";

export function CaseDetailPanel({
  fraudCase,
  canInvestigate,
  onUpdated,
}: {
  fraudCase: FraudCase | null;
  canInvestigate: boolean;
  onUpdated: () => void;
}) {
  const [notes, setNotes] = useState("");
  const [msg, setMsg] = useState("");

  if (!fraudCase) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-400">
        Select an alert case from the queue to inspect explainable risk signals and submit feedback.
      </div>
    );
  }

  const submitVerdict = async (label: "CONFIRMED_FRAUD" | "FALSE_POSITIVE") => {
    setMsg("");
    await fgFetch(`/cases/${fraudCase.id}/feedback`, {
      method: "POST",
      body: JSON.stringify({ label, confidence: 0.95, notes }),
    });
    setNotes("");
    setMsg(`Recorded ${label} and recalibrated entity graph risk weights.`);
    onUpdated();
  };

  const factors = fraudCase.transaction.explanation.factors || [];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5 space-y-4">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div>
          <div className="flex items-center gap-2 text-xs font-mono text-rose-400">
            <ShieldAlert className="w-4 h-4" />
            <span>{fraudCase.transaction.external_tx_id}</span>
            <span>· Score {fraudCase.transaction.anomaly_score}</span>
          </div>
          <h3 className="text-base font-semibold text-white mt-1">{fraudCase.title}</h3>
        </div>
        <span className="px-2.5 py-1 text-xs font-medium rounded bg-slate-800 text-slate-200 border border-slate-700">
          {fraudCase.status}
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-950/70 p-3 rounded-lg border border-slate-800">
        <div><span className="text-slate-500 block">Source</span><span className="font-mono text-slate-200">{fraudCase.transaction.source_account}</span></div>
        <div><span className="text-slate-500 block">Target</span><span className="font-mono text-slate-200">{fraudCase.transaction.target_account}</span></div>
        <div><span className="text-slate-500 block">Device</span><span className="font-mono text-amber-300">{fraudCase.transaction.device_id}</span></div>
        <div><span className="text-slate-500 block">Amount</span><span className="font-semibold text-white num-tabular">${fraudCase.transaction.amount.toLocaleString()}</span></div>
      </div>

      <div className="space-y-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">
          Explainable Alert Drivers
        </div>
        {factors.map((f) => (
          <div key={f.signal} className="flex items-center justify-between text-xs bg-slate-950/60 px-3 py-2 rounded border border-slate-800">
            <div>
              <span className="font-mono text-sky-300">{f.signal}</span>
              <span className="text-slate-400 ml-2">{f.detail}</span>
            </div>
            <span className="font-mono font-semibold text-rose-300">+{f.contribution}</span>
          </div>
        ))}
      </div>

      {msg && <div role="status" className="text-xs text-emerald-300">{msg}</div>}

      {canInvestigate && (
        <div className="pt-3 border-t border-slate-800 space-y-2.5">
          <input
            aria-label="Analyst investigation notes"
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Investigation rationale for model feedback..."
            className="w-full px-3 py-2 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100"
          />
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => submitVerdict("CONFIRMED_FRAUD")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-rose-600 hover:bg-rose-700 text-white text-xs font-medium rounded"
            >
              <ThumbsDown className="w-3.5 h-3.5" /> Confirm Fraud
            </button>
            <button
              type="button"
              onClick={() => submitVerdict("FALSE_POSITIVE")}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-700 hover:bg-emerald-800 text-white text-xs font-medium rounded"
            >
              <ThumbsUp className="w-3.5 h-3.5" /> Mark False Positive
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
