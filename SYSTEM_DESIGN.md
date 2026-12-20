# System Design — FraudGraph

```
React + Vite UI (:3102) ──► FastAPI (:8102) ──► PostgreSQL 16 (Transactions, Cases, Entities, Feedback)
                                  │
                                  ├──► NetworkX + Neo4j Bolt (:7687) (Entity Graph & Cycles)
                                  ├──► scikit-learn IsolationForest (Behavioral + Graph Scoring)
                                  └──► Kafka Producer (:9092, optional)
```
