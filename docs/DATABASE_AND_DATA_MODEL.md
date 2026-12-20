# Database and Data Model — FraudGraph: Financial Fraud Intelligence (F02)

**Verification Status:** `IMPLEMENTED AND VERIFIED`

## 1. Database Technology
- Infrastructure images: apache/kafka:3.9.0, neo4j:5.26-community, postgres:16-alpine

## 2. Detected Entities / Tables
- `analyst_users`
- `entities`
- `transactions`
- `fraud_cases`
- `analyst_feedback`

## 3. Entity Relationship Diagram
```mermaid
erDiagram
    analyst_users {
        int id PK
    }
    entities {
        int id PK
    }
    transactions {
        int id PK
    }
    fraud_cases {
        int id PK
    }
    analyst_feedback {
        int id PK
    }
```

## 4. Migrations & Seed Data
- Schema creation and seed data are executed during service startup or via project migration commands documented in `DEVELOPMENT_AND_SETUP.md`.
