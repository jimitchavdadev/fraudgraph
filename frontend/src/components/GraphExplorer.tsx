import React from "react";
import type { SubgraphPayload } from "../types";

const NODE_COLORS: Record<string, string> = {
  ACCOUNT: "#38bdf8",
  DEVICE: "#f59e0b",
  IP: "#a855f7",
};

export function GraphExplorer({
  subgraph,
  onSelectEntity,
}: {
  subgraph: SubgraphPayload | null;
  onSelectEntity: (entityId: string) => void;
}) {
  if (!subgraph || subgraph.nodes.length === 0) {
    return (
      <div className="h-72 flex items-center justify-center rounded-xl border border-slate-800 bg-slate-900/60 text-sm text-slate-400">
        Select a case or entity to inspect its connected relationship graph.
      </div>
    );
  }

  const width = 640;
  const height = 320;
  const cx = width / 2;
  const cy = height / 2;

  const coords: Record<string, { x: number; y: number }> = {};
  const others = subgraph.nodes.filter((n) => n.id !== subgraph.center_id);
  coords[subgraph.center_id] = { x: cx, y: cy };
  const innerCap = Math.min(12, others.length);
  others.forEach((n, idx) => {
    const isInner = idx < innerCap;
    const ringCount = isInner ? innerCap : Math.max(1, others.length - innerCap);
    const ringIdx = isInner ? idx : idx - innerCap;
    const angle = (2 * Math.PI * ringIdx) / ringCount + (isInner ? 0 : Math.PI / ringCount);
    const r = isInner ? 86 : 132;
    coords[n.id] = {
      x: cx + Math.cos(angle) * r * (n.type === "ACCOUNT" ? 1.15 : 0.95),
      y: cy + Math.sin(angle) * r * 0.85,
    };
  });

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-4 space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-400">
        <span>
          Subgraph Center: <strong className="text-slate-100 font-mono">{subgraph.center_id}</strong>
        </span>
        <div className="flex flex-wrap items-center gap-3">
          <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-sky-400" />Account</span>
          <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-amber-500" />Device</span>
          <span className="inline-flex items-center gap-1"><span className="w-2.5 h-2.5 rounded-full bg-purple-500" />IP</span>
          <span className="text-slate-500">
            ({subgraph.metrics.node_count} nodes · {subgraph.metrics.edge_count} edges
            {subgraph.metrics.truncated ? " · truncated" : ""}
            {subgraph.metrics.engine ? ` · ${subgraph.metrics.engine}` : ""})
          </span>
        </div>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`Entity relationship graph centered on ${subgraph.center_id}`}
        className="w-full h-72 bg-slate-950/70 rounded-lg border border-slate-800"
      >
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="16" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1 L 10 5 L 0 9 z" fill="#64748b" />
          </marker>
        </defs>
        {subgraph.edges.map((e, i) => {
          const p1 = coords[e.source];
          const p2 = coords[e.target];
          if (!p1 || !p2) return null;
          const isTransfer = e.relation === "TRANSFERRED_TO";
          return (
            <line
              key={i}
              x1={p1.x}
              y1={p1.y}
              x2={p2.x}
              y2={p2.y}
              stroke={isTransfer ? "#f43f5e" : "#475569"}
              strokeWidth={isTransfer ? 2 : 1.2}
              strokeDasharray={isTransfer ? undefined : "4 3"}
              markerEnd={isTransfer ? "url(#arrow)" : undefined}
            />
          );
        })}
        {subgraph.nodes.map((node) => {
          const pos = coords[node.id];
          if (!pos) return null;
          const color = NODE_COLORS[node.type] || "#94a3b8";
          const isCenter = node.id === subgraph.center_id;
          return (
            <g key={node.id} onClick={() => onSelectEntity(node.id)} className="cursor-pointer">
              <circle
                cx={pos.x}
                cy={pos.y}
                r={isCenter ? 15 : 10}
                fill={color}
                stroke={node.risk_modifier > 0 ? "#ef4444" : "#0f172a"}
                strokeWidth={node.risk_modifier > 0 ? 3 : 2}
              />
              <text
                x={pos.x}
                y={pos.y + (isCenter ? 26 : 20)}
                textAnchor="middle"
                fill="#e2e8f0"
                fontSize="9.5"
                fontFamily="monospace"
              >
                {node.id}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
