import React, { useState } from "react";
import { Layers, Send } from "lucide-react";
import { fgFetch } from "../api";

export function IngestPanel({ onIngested }: { onIngested: () => void }) {
  const [txId, setTxId] = useState(`FG-${Math.floor(1000 + Math.random() * 9000)}`);
  const [src, setSrc] = useState("ACCT-MULE-1");
  const [dst, setDst] = useState("ACCT-MULE-4");
  const [device, setDevice] = useState("DEV-RING-99");
  const [ip, setIp] = useState("203.0.113.77");
  const [category, setCategory] = useState("WIRE");
  const [currency, setCurrency] = useState("USD");
  const [amount, setAmount] = useState("8200");
  const [batchMode, setBatchMode] = useState(false);
  const [batchJson, setBatchJson] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");

  const submitSingle = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setStatus("");
    const parsedAmount = Number.parseFloat(amount);
    if (!Number.isFinite(parsedAmount) || parsedAmount <= 0) {
      setError("Amount must be a positive finite number.");
      return;
    }
    setSubmitting(true);
    try {
      const res = await fgFetch<{ transaction: { anomaly_score: number; risk_band: string }; case_id: string | null }>(
        "/transactions/ingest",
        {
          method: "POST",
          body: JSON.stringify({
            external_tx_id: txId.trim(),
            source_account: src.trim(),
            target_account: dst.trim(),
            device_id: device.trim(),
            ip_address: ip.trim(),
            merchant_category: category.trim(),
            currency: currency.trim().toUpperCase(),
            amount: parsedAmount,
          }),
        }
      );
      setStatus(`Scored ${res.transaction.anomaly_score} (${res.transaction.risk_band})${res.case_id ? " — Alert Case Opened" : ""}`);
      setTxId(`FG-${Math.floor(1000 + Math.random() * 9000)}`);
      onIngested();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ingest failed");
    } finally {
      setSubmitting(false);
    }
  };

  const submitBatch = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setStatus("");
    setSubmitting(true);
    try {
      const parsed = JSON.parse(batchJson);
      const transactions = Array.isArray(parsed) ? parsed : parsed.transactions;
      const res = await fgFetch<{ ingested: number; alerts_created: number }>("/transactions/batch", {
        method: "POST",
        body: JSON.stringify({ transactions }),
      });
      setStatus(`Batch ingested ${res.ingested} transactions (${res.alerts_created} alerts opened)`);
      setBatchJson("");
      onIngested();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Batch ingest failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-3">
          <h2 className="text-sm font-semibold text-white">Ingest & Score Transaction</h2>
          <button
            type="button"
            onClick={() => { setBatchMode(!batchMode); setError(""); setStatus(""); }}
            className="inline-flex items-center gap-1 px-2 py-0.5 text-[11px] rounded border border-slate-700 text-slate-300 hover:text-white"
          >
            <Layers className="w-3 h-3" /> {batchMode ? "Single Mode" : "Batch JSON"}
          </button>
        </div>
        {status && <span role="status" className="text-xs text-amber-300 font-medium">{status}</span>}
      </div>
      {error && <div role="alert" className="text-xs text-rose-400">{error}</div>}
      {batchMode ? (
        <form onSubmit={submitBatch} className="space-y-2">
          <textarea
            aria-label="Batch transactions JSON"
            rows={3}
            value={batchJson}
            onChange={(e) => setBatchJson(e.target.value)}
            placeholder='[{"external_tx_id":"FG-B1","source_account":"ACCT-1","target_account":"ACCT-2","device_id":"DEV-1","ip_address":"198.51.100.5","amount":120}]'
            className="w-full px-2.5 py-1.5 text-xs font-mono bg-slate-950 border border-slate-700 rounded text-slate-100"
          />
          <button type="submit" disabled={submitting} className="px-3 py-1.5 bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white text-xs font-medium rounded">
            {submitting ? "Submitting..." : "Submit Batch"}
          </button>
        </form>
      ) : (
        <form onSubmit={submitSingle} className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2">
          <input aria-label="Transaction ID" value={txId} onChange={(e) => setTxId(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Tx ID" />
          <input aria-label="Source account" value={src} onChange={(e) => setSrc(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Source" />
          <input aria-label="Target account" value={dst} onChange={(e) => setDst(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Target" />
          <input aria-label="Device ID" value={device} onChange={(e) => setDevice(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Device" />
          <input aria-label="IP address" value={ip} onChange={(e) => setIp(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="IP" />
          <input aria-label="Category" value={category} onChange={(e) => setCategory(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="Category" />
          <input aria-label="Currency" value={currency} onChange={(e) => setCurrency(e.target.value)} className="px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100" placeholder="USD" />
          <div className="flex gap-1.5">
            <input aria-label="Amount" type="number" step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} className="w-full px-2.5 py-1.5 text-xs bg-slate-950 border border-slate-700 rounded text-slate-100 num-tabular" />
            <button type="submit" disabled={submitting} className="px-3 py-1.5 bg-rose-600 hover:bg-rose-700 disabled:opacity-50 text-white text-xs font-medium rounded inline-flex items-center gap-1 shrink-0">
              <Send className="w-3.5 h-3.5" /> {submitting ? "..." : "Score"}
            </button>
          </div>
        </form>
      )}
    </div>
  );
}
