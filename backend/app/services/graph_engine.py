from collections import deque
import threading
import networkx as nx
from sqlalchemy.orm import Session
from app.models.fraud import EntityRecord, TransactionEvent
from app.services.neo4j_sync import Neo4jSync


class FraudGraphEngine:
    """Thread-safe NetworkX graph engine synchronized with optional Neo4j Bolt storage."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self.graph = nx.MultiDiGraph()
        self._pagerank_cache: dict[str, float] = {}
        self.neo4j = Neo4jSync()

    @property
    def neo4j_connected(self) -> bool:
        return self.neo4j.connected

    def init_neo4j(self) -> None:
        self.neo4j.init()

    def close(self) -> None:
        with self._lock:
            self.neo4j.close()

    def counts(self) -> tuple[int, int]:
        with self._lock:
            return self.graph.number_of_nodes(), self.graph.number_of_edges()

    def rebuild_from_db(self, db: Session) -> None:
        entities = db.query(EntityRecord).all()
        txs = db.query(TransactionEvent).all()
        with self._lock:
            self.graph.clear()
            for ent in entities:
                self.graph.add_node(
                    ent.id, type=ent.entity_type, label=ent.label,
                    cluster_id=ent.cluster_id, risk_modifier=ent.risk_modifier,
                )
            for tx in txs:
                self._add_tx_edges(tx)
            self._recompute_pagerank()
        self.neo4j.sync_batch(txs)

    def upsert_transaction_graph(self, *, tx: TransactionEvent, entities: list[EntityRecord]) -> None:
        with self._lock:
            for ent in entities:
                self.graph.add_node(
                    ent.id, type=ent.entity_type, label=ent.label,
                    cluster_id=ent.cluster_id, risk_modifier=ent.risk_modifier,
                )
            self._add_tx_edges(tx)
        self.neo4j.sync_batch([tx])

    def _add_tx_edges(self, tx: TransactionEvent) -> None:
        self.graph.add_edge(
            tx.source_account, tx.target_account,
            relation="TRANSFERRED_TO", weight=float(tx.amount), tx_id=tx.external_tx_id,
        )
        self.graph.add_edge(tx.source_account, tx.device_id, relation="USED_DEVICE", weight=1.0)
        self.graph.add_edge(tx.source_account, tx.ip_address, relation="FROM_IP", weight=1.0)

    def _recompute_pagerank(self) -> None:
        t_edges = [(u, v) for u, v, d in self.graph.edges(data=True) if d.get("relation") == "TRANSFERRED_TO"]
        self._pagerank_cache = nx.pagerank(nx.DiGraph(t_edges), alpha=0.85) if t_edges else {}

    def _has_short_transfer_cycle(self, account_id: str, target_id: str, max_return_hops: int = 2) -> bool:
        """Return True when target_id can reach account_id in <=2 transfer hops (<=3-hop total cycle)."""
        if target_id == account_id:
            return True
        if target_id not in self.graph or account_id not in self.graph:
            return False
        visited = {target_id}
        queue: deque[tuple[str, int]] = deque([(target_id, 0)])
        while queue:
            node, dist = queue.popleft()
            if dist >= max_return_hops:
                continue
            for _, nxt, data in self.graph.out_edges(node, data=True):
                if data.get("relation") != "TRANSFERRED_TO":
                    continue
                if nxt == account_id:
                    return True
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append((nxt, dist + 1))
        return False

    def account_graph_signals(self, account_id: str, target_id: str, device_id: str, ip_id: str) -> dict:
        with self._lock:
            undirected = self.graph.to_undirected(as_view=True)
            comp_size = len(nx.node_connected_component(undirected, account_id)) if account_id in undirected else 1
            device_accounts = {
                u for u, _, d in self.graph.in_edges(device_id, data=True) if d.get("relation") == "USED_DEVICE"
            } if device_id in self.graph else set()
            ip_accounts = {
                u for u, _, d in self.graph.in_edges(ip_id, data=True) if d.get("relation") == "FROM_IP"
            } if ip_id in self.graph else set()
            has_cycle = self._has_short_transfer_cycle(account_id, target_id, max_return_hops=2)
            pr_val = float(self._pagerank_cache.get(account_id, 0.0))
        return {
            "component_size": comp_size,
            "shared_device_accounts": len(device_accounts),
            "shared_ip_accounts": len(ip_accounts),
            "has_transfer_cycle": has_cycle,
            "pagerank": round(pr_val, 4),
        }

    def extract_subgraph(self, center_id: str, depth: int = 2) -> dict:
        neo4j_neighbors = self.neo4j.count_neighbors(center_id, depth)
        with self._lock:
            if center_id not in self.graph:
                return {"center_id": center_id, "nodes": [], "edges": [], "metrics": {"neo4j_connected": self.neo4j_connected}}
            undirected = self.graph.to_undirected(as_view=True)
            ego = nx.ego_graph(undirected, center_id, radius=depth)
            sub_nodes = [
                {
                    "id": nid,
                    "type": self.graph.nodes[nid].get("type", "ACCOUNT"),
                    "label": self.graph.nodes[nid].get("label", nid),
                    "cluster_id": self.graph.nodes[nid].get("cluster_id", nid),
                    "risk_modifier": float(self.graph.nodes[nid].get("risk_modifier", 0.0)),
                }
                for nid in list(ego.nodes)[:45]
            ]
            allowed = {n["id"] for n in sub_nodes}
            sub_edges = [
                {
                    "source": u, "target": v,
                    "relation": data.get("relation", "LINKED"),
                    "weight": float(data.get("weight", 1.0)),
                    "label": data.get("tx_id", data.get("relation", "")),
                }
                for u, v, data in self.graph.edges(data=True)
                if u in allowed and v in allowed
            ]
        return {
            "center_id": center_id,
            "nodes": sub_nodes,
            "edges": sub_edges[:90],
            "metrics": {
                "node_count": len(sub_nodes),
                "edge_count": len(sub_edges[:90]),
                "truncated": len(ego.nodes) > 45 or len(sub_edges) > 90,
                "neo4j_connected": self.neo4j_connected,
                "neo4j_neighbor_count": neo4j_neighbors,
                "engine": "neo4j+networkx" if neo4j_neighbors is not None else "networkx",
            },
        }


graph_engine = FraudGraphEngine()
