import logging
import time
from neo4j import GraphDatabase
from app.core.config import settings
from app.models.fraud import TransactionEvent

logger = logging.getLogger(__name__)


class Neo4jSync:
    """Manages optional Neo4j Bolt connectivity, batched writes, and neighbor queries."""

    def __init__(self) -> None:
        self._driver = None
        self.connected = False
        self._last_attempt = 0.0

    def init(self) -> None:
        self._last_attempt = time.monotonic()
        try:
            if self._driver:
                self._driver.close()
            self._driver = GraphDatabase.driver(
                settings.neo4j_uri,
                auth=(settings.neo4j_username, settings.neo4j_password),
                connection_timeout=3.0,
            )
            self._driver.verify_connectivity()
            self.connected = True
            logger.info("Connected to Neo4j at %s", settings.neo4j_uri)
        except Exception as exc:
            self.connected = False
            logger.info("Neo4j unavailable (%s); operating with NetworkX + PostgreSQL.", exc)

    def ensure(self) -> bool:
        if self.connected and self._driver:
            return True
        if time.monotonic() - self._last_attempt >= 30.0:
            self.init()
        return self.connected and self._driver is not None

    def close(self) -> None:
        if self._driver:
            self._driver.close()
            self._driver = None
        self.connected = False

    def sync_batch(self, txs: list[TransactionEvent]) -> None:
        if not txs or not self.ensure():
            return
        cypher = (
            "UNWIND $rows AS r "
            "MERGE (s:Account {id: r.src}) MERGE (t:Account {id: r.dst}) "
            "MERGE (d:Device {id: r.dev}) MERGE (ip:IpAddress {id: r.ip}) "
            "MERGE (s)-[:TRANSFERRED_TO {tx_id: r.tx_id, amount: r.amt}]->(t) "
            "MERGE (s)-[:USED_DEVICE]->(d) MERGE (s)-[:FROM_IP]->(ip)"
        )
        rows = [
            {"src": t.source_account, "dst": t.target_account, "dev": t.device_id, "ip": t.ip_address, "tx_id": t.external_tx_id, "amt": float(t.amount)}
            for t in txs
        ]
        try:
            self._driver.execute_query(cypher, rows=rows, database_=settings.neo4j_database)
        except Exception as exc:
            self.connected = False
            logger.warning("Neo4j write failed: %s", exc)

    def count_neighbors(self, center_id: str, depth: int) -> int | None:
        if not self.ensure():
            return None
        cypher = f"MATCH (c {{id: $cid}})-[*1..{int(depth)}]-(n) RETURN count(DISTINCT n) AS cnt"
        try:
            records, _, _ = self._driver.execute_query(cypher, cid=center_id, database_=settings.neo4j_database)
            return int(records[0]["cnt"]) if records else 0
        except Exception as exc:
            logger.warning("Neo4j read failed: %s", exc)
            return None
