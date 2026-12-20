import React, { useState } from "react";
import { Send } from "lucide-react";
import { fgFetch } from "../api";

export function IngestPanel({ onIngested }: { onIngested: () => void }) {
  const [txId, setTxId] = useState(`FG-${Math.floor(1000 + Math.random() * 9000)}`);
  const [src, setSrc] = useState("ACCT-MULE-1");
  const [dst, setDst] = useState("ACCT-MULE-4");
  const [device, setDevice] = useState("DEV-RING-99");
  const [ip, setIp] = useState("203.0.113.77");
  const [amount, setAmount] = useState("8200");
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setStatus("");
    try {
      const res = await fgFetch<{ transaction: { anomaly_score: number; risk_band: string }; case_id: string | null }>(
        "/transactions/ingest",
        {
          method: "POST",
          body: JSON.stringify({
            external_tx_id: txId,
            source_account: src,
            target_account: dst,
            device_id: device,
            ip_address: ip,
            amount: Number.parseFloat(amount),
          }),
        }
      );
      setStatus(
        `Scored ${res.transaction.anomaly_score} (${res.transaction.risk_band})${res.case_id ? " — Alert Case Opened" : ""}`
      );
      setTxId(`FG-${Math.floor(1000 + Math.random() * 9000)}`);
      onIngested();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ingest failed");
    }
  };

  return (
    <form onSubmit={submit} className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-3">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-white">Ingest & Score Transaction</h2>
        {status && <span className="text-xs text-amber-300 font-medium">{status}</span>}
      </div>
      {error && <div role="alert" className="text-xs text-rose-400">{error}</div>}
      <div className="grid grid-cols-2 sm:grid-cols-6 gap-2.5">
        <input aria-label="Transaction ID" value={txId} onChange={(e) => setTxId(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Tx ID" />
        <input aria-label="Source account" value={src} onChange={(e) => setSrc(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Source" />
        <input aria-label="Target account" value={dst} onChange={(e) => setDst(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Target" />
        <input aria-label="Device ID" value={device} onChange={(e) => setDevice(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Device" />
        <input aria-label="IP address" value={ip} onChange={(e) => setIp(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="IP" />
        <div className="flex gap-1.5">
          <input aria-label="Amount" type="number" step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} className="w-full px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100 num-tabular" />
          <button type="submit" className="px-3 py-1.5 bg-rose-600 hover:bg-rose-700 text-white text-xs font-medium rounded inline-flex items-center gap-1 shrink-0">
            <Send className="w-3.5 h-3.5" /> Score
          </button>
        </div>
      </div>
    </form>
  );
}
