import React, { useState } from "react";
import { Eye, ShieldAlert, ThumbsDown, ThumbsUp, UserCheck } from "lucide-react";
import { fgFetch } from "../api";
import type { FraudCase } from "../types";

export function CaseDetailPanel({
  fraudCase,
  analystEmail,
  canInvestigate,
  onUpdated,
}: {
  fraudCase: FraudCase | null;
  analystEmail: string;
  canInvestigate: boolean;
  onUpdated: () => void;
}) {
  const [notes, setNotes] = useState("");
  const [confidence, setConfidence] = useState(0.95);
  const [submitting, setSubmitting] = useState(false);
  const [msg, setMsg] = useState("");
  const [error, setError] = useState("");

  if (!fraudCase) {
    return (
      <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-6 text-sm text-slate-400">
        Select an alert case from the queue to inspect explainable risk signals and submit feedback.
      </div>
    );
  }

  const submitVerdict = async (label: "CONFIRMED_FRAUD" | "FALSE_POSITIVE" | "SUSPICIOUS_KEEP_WATCH") => {
    setMsg("");
    setError("");
    setSubmitting(true);
    try {
      await fgFetch(`/cases/${fraudCase.id}/feedback`, {
        method: "POST",
        body: JSON.stringify({ label, confidence, notes }),
      });
      setNotes("");
      setMsg(`Recorded ${label} and recalibrated entity graph risk weights.`);
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit feedback");
    } finally {
      setSubmitting(false);
    }
  };

  const assignAndInvestigate = async () => {
    setMsg("");
    setError("");
    setSubmitting(true);
    try {
      await fgFetch(`/cases/${fraudCase.id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "INVESTIGATING", assigned_to: analystEmail, resolution_note: notes || fraudCase.resolution_note }),
      });
      setMsg(`Case assigned to ${analystEmail} (INVESTIGATING).`);
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update case");
    } finally {
      setSubmitting(false);
    }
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
            <span>· {fraudCase.transaction.merchant_category}</span>
          </div>
          <h3 className="text-base font-semibold text-white mt-1">{fraudCase.title}</h3>
          <div className="text-[11px] text-slate-400 mt-0.5">
            Opened {new Date(fraudCase.created_at).toLocaleString()}
            {fraudCase.assigned_to && ` · Assigned: ${fraudCase.assigned_to}`}
            {fraudCase.analyst_verdict && ` · Verdict: ${fraudCase.analyst_verdict}`}
          </div>
        </div>
        <span className="px-2.5 py-1 text-xs font-medium rounded bg-slate-800 text-slate-200 border border-slate-700">
          {fraudCase.status}
        </span>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs bg-slate-950/70 p-3 rounded-lg border border-slate-800">
        <div><span className="text-slate-500 block">Source</span><span className="font-mono text-slate-200">{fraudCase.transaction.source_account}</span></div>
        <div><span className="text-slate-500 block">Target</span><span className="font-mono text-slate-200">{fraudCase.transaction.target_account}</span></div>
        <div><span className="text-slate-500 block">Device</span><span className="font-mono text-amber-300">{fraudCase.transaction.device_id}</span></div>
        <div><span className="text-slate-500 block">Amount</span><span className="font-semibold text-white num-tabular">{fraudCase.transaction.currency} {fraudCase.transaction.amount.toLocaleString()}</span></div>
      </div>

      {fraudCase.resolution_note && (
        <div className="text-xs text-slate-300 bg-slate-950/50 px-3 py-2 rounded border border-slate-800">
          <span className="text-slate-500 mr-1.5">Note:</span>{fraudCase.resolution_note}
        </div>
      )}

      <div className="space-y-2">
        <div className="text-xs font-semibold uppercase tracking-wider text-slate-400">Explainable Alert Drivers</div>
        {factors.length === 0 ? (
          <div className="text-xs text-slate-500">No risk factor breakdown recorded.</div>
        ) : (
          factors.map((f) => (
            <div key={f.signal} className="flex items-center justify-between text-xs bg-slate-950/60 px-3 py-2 rounded border border-slate-800">
              <div>
                <span className="font-mono text-sky-300">{f.signal}</span>
                <span className="text-slate-400 ml-2">{f.detail}</span>
              </div>
              <span className={`font-mono font-semibold ${f.contribution < 0 ? "text-emerald-300" : "text-rose-300"}`}>
                {f.contribution >= 0 ? `+${f.contribution}` : f.contribution}
              </span>
            </div>
          ))
        )}
      </div>

      {msg && <div role="status" className="text-xs text-emerald-300">{msg}</div>}
      {error && <div role="alert" className="text-xs text-rose-400">{error}</div>}

      {canInvestigate && (
        <div className="pt-3 border-t border-slate-800 space-y-2.5">
          <div className="flex flex-wrap items-center gap-2">
            <input
              aria-label="Analyst investigation notes"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Investigation rationale for model feedback..."
              className="flex-1 min-w-[200px] px-3 py-2 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100"
            />
            <label className="flex items-center gap-1.5 text-xs text-slate-300">
              <span>Confidence</span>
              <input
                aria-label="Feedback confidence"
                type="number"
                min={0.1}
                max={1.0}
                step={0.05}
                value={confidence}
                onChange={(e) => setConfidence(Number.parseFloat(e.target.value) || 0.95)}
                className="w-16 px-2 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100 num-tabular"
              />
            </label>
          </div>
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={submitting} onClick={assignAndInvestigate} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-100 text-xs font-medium rounded border border-slate-700">
              <UserCheck className="w-3.5 h-3.5" /> Investigate
            </button>
            <button type="button" disabled={submitting} onClick={() => submitVerdict("CONFIRMED_FRAUD")} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white text-xs font-medium rounded">
              <ThumbsDown className="w-3.5 h-3.5" /> Confirm Fraud
            </button>
            <button type="button" disabled={submitting} onClick={() => submitVerdict("FALSE_POSITIVE")} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-emerald-700 hover:bg-emerald-800 disabled:opacity-50 text-white text-xs font-medium rounded">
              <ThumbsUp className="w-3.5 h-3.5" /> Mark False Positive
            </button>
            <button type="button" disabled={submitting} onClick={() => submitVerdict("SUSPICIOUS_KEEP_WATCH")} className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-amber-700 hover:bg-amber-800 disabled:opacity-50 text-white text-xs font-medium rounded">
              <Eye className="w-3.5 h-3.5" /> Keep Watch
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
