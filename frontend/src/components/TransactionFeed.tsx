import React from "react";
import type { TransactionRecord } from "../types";

export function TransactionFeed({
  transactions,
  minScore,
  onMinScoreChange,
  onSelectAccount,
}: {
  transactions: TransactionRecord[];
  minScore: number;
  onMinScoreChange: (val: number) => void;
  onSelectAccount: (accountId: string) => void;
}) {
  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between gap-2 pb-1">
        <span className="text-xs text-slate-400">Showing {transactions.length} scored transactions</span>
        <label className="flex items-center gap-1.5 text-xs text-slate-400">
          <span>Min Score</span>
          <select
            aria-label="Minimum transaction score"
            value={minScore}
            onChange={(e) => onMinScoreChange(Number(e.target.value))}
            className="px-2 py-1 bg-slate-950 border border-slate-700 rounded text-slate-200 text-xs"
          >
            <option value={0}>All (0+)</option>
            <option value={30}>Medium+ (30+)</option>
            <option value={55}>High+ (55+)</option>
            <option value={75}>Critical (75+)</option>
          </select>
        </label>
      </div>
      {transactions.map((tx) => (
        <button
          key={tx.id}
          type="button"
          onClick={() => onSelectAccount(tx.source_account)}
          className="w-full text-left p-2.5 rounded-lg border border-slate-800 bg-slate-950/60 hover:bg-slate-900 transition"
        >
          <div className="flex items-center justify-between text-xs">
            <span className="font-mono text-slate-200">{tx.external_tx_id}</span>
            <span className="font-mono text-sky-400">{tx.anomaly_score} ({tx.risk_band})</span>
          </div>
          <div className="text-[11px] text-slate-400 mt-0.5 num-tabular">
            {tx.source_account} → {tx.target_account} · {tx.currency} {tx.amount.toLocaleString()}
          </div>
        </button>
      ))}
    </div>
  );
}
