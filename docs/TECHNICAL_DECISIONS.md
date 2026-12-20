# Technical Decisions — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## Recorded Architectural & Implementation Decisions
# Architecture Decisions — FraudGraph

## ADR-001: Hybrid Neo4j + NetworkX Graph Engine
- **Context**: Graph queries require both persistent Cypher storage in Neo4j and rapid in-memory centrality/cycle analytics in Python without external database round-trips per scoring step.
- **Decision**: Maintain a synchronized NetworkX `MultiDiGraph` alongside the `neo4j` v5/v6 Bolt driver, ensuring resilient execution even when Neo4j is not yet provisioned in local tests.

## ADR-002: Explainable Hybrid Scoring (IsolationForest + Graph Signals)
- **Context**: Pure black-box ML scores are rejected by financial compliance teams.
- **Decision**: Combine `scikit-learn` `IsolationForest` normality scores with explicit graph signals (`SHARED_DEVICE_CLUSTER`, `SHARED_IP_ORIGIN`, `CIRCULAR_FLOW_DETECTED`, `VELOCITY_BURST`) and return itemized point contributions.

- Local Docker networking uses `docker-compose.host.yml` alongside `docker-compose.yml` on hosts where bridge `veth` creation is restricted.
