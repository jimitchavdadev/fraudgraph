export interface AnalystUser {
  email: string;
  full_name: string;
  role: "LEAD_ANALYST" | "ANALYST" | "VIEWER";
}

export interface OverviewStats {
  total_transactions: number;
  high_risk_alerts: number;
  open_cases: number;
  confirmed_fraud_cases: number;
  graph_nodes: number;
  graph_edges: number;
  neo4j_connected: boolean;
  demo_mode: boolean;
  ml_model_source: string;
}

export interface ExplainableFactor {
  signal: string;
  contribution: number;
  detail: string;
}

export interface TransactionRecord {
  id: string;
  external_tx_id: string;
  source_account: string;
  target_account: string;
  device_id: string;
  ip_address: string;
  merchant_category: string;
  amount: number;
  currency: string;
  occurred_at: string;
  anomaly_score: number;
  risk_band: "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";
  explanation: {
    ml_component?: number;
    ml_model_source?: string;
    graph_signals?: Record<string, unknown>;
    factors?: ExplainableFactor[];
  };
  is_demo: boolean;
}

export interface FraudCase {
  id: string;
  title: string;
  status: "OPEN" | "INVESTIGATING" | "CONFIRMED_FRAUD" | "FALSE_POSITIVE";
  priority: string;
  assigned_to: string | null;
  analyst_verdict: string | null;
  resolution_note: string;
  created_at: string;
  transaction: TransactionRecord;
}

export interface SubgraphPayload {
  center_id: string;
  nodes: Array<{ id: string; type: string; label: string; cluster_id: string; risk_modifier: number }>;
  edges: Array<{ source: string; target: string; relation: string; weight: number; label: string }>;
  metrics: {
    node_count: number;
    edge_count: number;
    truncated?: boolean;
    neo4j_connected: boolean;
    engine?: string;
  };
}
