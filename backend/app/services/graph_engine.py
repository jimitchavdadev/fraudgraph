import logging
from neo4j import GraphDatabase
import networkx as nx
from sqlalchemy.orm import Session
from app.core.config import settings
from app.models.fraud import EntityRecord, TransactionEvent

logger = logging.getLogger(__name__)


class FraudGraphEngine:
    """Maintains an in-process NetworkX graph synchronized with optional Neo4j Bolt storage."""

    def __init__(self) -> None:
        self.graph = nx.MultiDiGraph()
        self._driver = None
        self.neo4j_connected = False

    def init_neo4j(self) -> None:
        try:
            self._driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_username, settings.neo4j_password),
                connection_timeout=3.0,
            )
            self._driver.verify_connectivity()
            self.neo4j_connected = True
            logger.info("Connected to Neo4j at %s", settings.neo4j_uri)
        except Exception as exc:
            self.neo4j_connected = False
            logger.info("Neo4j unavailable (%s); operating with NetworkX + PostgreSQL graph engine.", exc)

    def close(self) -> None:
        if self._driver:
            self._driver.close()
            self._driver = None

    def rebuild_from_db(self, db: Session) -> None:
        self.graph.clear()
        for ent in db.query(EntityRecord).all():
            self.graph.add_node(
                ent.id,
                type=ent.entity_type,
                label=ent.label,
                cluster_id=ent.cluster_id,
                risk_modifier=ent.risk_modifier,
            )
        for tx in db.query(TransactionEvent).all():
            self._add_tx_edges(tx)

    def upsert_transaction_graph(
        self,
        *,
        tx: TransactionEvent,
        entities: list[EntityRecord],
    ) -> None:
        for ent in entities:
            self.graph.add_node(
                ent.id,
                type=ent.entity_type,
                label=ent.label,
                cluster_id=ent.cluster_id,
                risk_modifier=ent.risk_modifier,
            )
        self._add_tx_edges(tx)
        if self.neo4j_connected and self._driver:
            self._persist_to_neo4j(tx)

    def _add_tx_edges(self, tx: TransactionEvent) -> None:
        self.graph.add_edge(
            tx.source_account,
            tx.target_account,
            relation="TRANSFERRED_TO",
            weight=float(tx.amount),
            tx_id=tx.external_tx_id,
        )
        self.graph.add_edge(tx.source_account, tx.device_id, relation="USED_DEVICE", weight=1.0)
        self.graph.add_edge(tx.source_account, tx.ip_address, relation="FROM_IP", weight=1.0)

    def _persist_to_neo4j(self, tx: TransactionEvent) -> None:
        cypher = (
            "MERGE (s:Account {id: $src}) "
            "MERGE (t:Account {id: $dst}) "
            "MERGE (d:Device {id: $dev}) "
            "MERGE (ip:IpAddress {id: $ip}) "
            "CREATE (s)-[:TRANSFERRED_TO {tx_id: $tx_id, amount: $amt}]->(t) "
            "MERGE (s)-[:USED_DEVICE]->(d) "
            "MERGE (s)-[:FROM_IP]->(ip)"
        )
        try:
            self._driver.execute_query(
                cypher,
                src=tx.source_account,
                dst=tx.target_account,
                dev=tx.device_id,
                ip=tx.ip_address,
                tx_id=tx.external_tx_id,
                amt=float(tx.amount),
                database_=settings.neo4j_database,
            )
        except Exception as exc:
            logger.warning("Neo4j write failed: %s", exc)

    def account_graph_signals(self, account_id: str, target_id: str, device_id: str, ip_id: str) -> dict:
        undirected = self.graph.to_undirected()
        comp_size = len(nx.node_connected_component(undirected, account_id)) if account_id in undirected else 1

        device_accounts = [
            u for u, v, d in self.graph.in_edges(device_id, data=True)
            if d.get("relation") == "USED_DEVICE"
        ] if device_id in self.graph else []

        ip_accounts = [
            u for u, v, d in self.graph.in_edges(ip_id, data=True)
            if d.get("relation") == "FROM_IP"
        ] if ip_id in self.graph else []

        # Detect short transfer cycles (2 or 3 hop return path)
        transfer_graph = nx.DiGraph(
            (u, v) for u, v, d in self.graph.edges(data=True) if d.get("relation") == "TRANSFERRED_TO"
        )
        has_cycle = False
        if target_id in transfer_graph and account_id in transfer_graph:
            try:
                path_len = nx.shortest_path_length(transfer_graph, target_id, account_id)
                has_cycle = path_len <= 3
            except nx.NetworkXNoPath:
                has_cycle = False

        pagerank = nx.pagerank(transfer_graph, alpha=0.85) if transfer_graph.number_of_nodes() > 0 else {}
        return {
            "component_size": comp_size,
            "shared_device_accounts": len(set(device_accounts)),
            "shared_ip_accounts": len(set(ip_accounts)),
            "has_transfer_cycle": has_cycle,
            "pagerank": round(float(pagerank.get(account_id, 0.0)), 4),
        }

    def extract_subgraph(self, center_id: str, depth: int = 2) -> dict:
        if center_id not in self.graph:
            return {"center_id": center_id, "nodes": [], "edges": [], "metrics": {}}
        undirected = self.graph.to_undirected()
        ego = nx.ego_graph(undirected, center_id, radius=depth)
        sub_nodes = []
        for nid in list(ego.nodes)[:45]:
            attrs = self.graph.nodes[nid]
            sub_nodes.append({
                "id": nid,
                "type": attrs.get("type", "ACCOUNT"),
                "label": attrs.get("label", nid),
                "cluster_id": attrs.get("cluster_id", nid),
                "risk_modifier": float(attrs.get("risk_modifier", 0.0)),
            })
        allowed = {n["id"] for n in sub_nodes}
        sub_edges = []
        for u, v, data in self.graph.edges(data=True):
            if u in allowed and v in allowed:
                sub_edges.append({
                    "source": u,
                    "target": v,
                    "relation": data.get("relation", "LINKED"),
                    "weight": float(data.get("weight", 1.0)),
                    "label": data.get("tx_id", data.get("relation", "")),
                })
        return {
            "center_id": center_id,
            "nodes": sub_nodes,
            "edges": sub_edges[:90],
            "metrics": {
                "node_count": len(sub_nodes),
                "edge_count": len(sub_edges[:90]),
                "neo4j_connected": self.neo4j_connected,
            },
        }


graph_engine = FraudGraphEngine()
