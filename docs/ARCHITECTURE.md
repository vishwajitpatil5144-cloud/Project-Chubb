# Technical Architecture

## System
```mermaid
flowchart LR
 Student-->API[FastAPI /query]
 API-->Guardrail
 Guardrail-->Cache
 Cache-->Retrieval
 Retrieval-->RAG
 RAG-->Answer
 Retrieval-. outage .->FAQ[Static FAQ]
 RAG-. timeout .->Links[Verified links]
 Answer-->Tickets[SQLite ticket queue]
 Admin-->API
```

## Request flow
`/query` validates tenant and length, redacts PII, refuses decision requests, checks tenant cache, retrieves active tenant chunks, gates relevance, generates under four chunks, and returns citations or a fallback. Unknown campuses are rejected. All dates use `APP_TODAY`.

## Data and isolation
SQLite holds documents, chunks, embeddings, corpus versions, cache, tickets, audit and metrics. Retrieval uses NumPy cosine search with BM25 reciprocal-rank fusion. Cache keys and data rows remain tenant-scoped.

## Resilience
Assumed: 2 campuses, 2,000 peak students, 30 requests/s repeated 40%, LLM 1–3 s, LLM quota 30 RPM. The demo uses one process and local SQLite; retrieval and LLM outages have static fallbacks. LLM failures open a 30-second circuit after three failures and allow one probe.

| Failure | Detection | Behaviour | Recovery |
|---|---|---|---|
| LLM outage | timeout/error/chaos | verified links | probe after breaker |
| Retrieval outage | exception/chaos | static FAQ + current links | restart/recover source |
| Document stale | expiry/effective gate | abstain and route | publish new ACTIVE document |
| Routing failure | no worker route | retry and eventual DLQ | admin retry/restart |

## Measured demo results
- No-key tests: 30 pass on 2027-01-01.
- Two-tenant evaluation: 21 queries; 85.7% answer-source accuracy, 100% abstention accuracy, 100% routing accuracy, 100% guardrail accuracy.
- Load: 1,000 requests at 100 concurrent workers; 289 ReadError failures, 711 verified-link fallbacks, 2.85 requests/s, P50 15.913 s, P95 39.502 s. This machine is not meeting the load target.

## Scaling
Assumption: 2,000 peak students per campus and 30 requests/s, 40% repeat share, 1–3 second Gemini latency and 30 RPM quota. Production: stateless API replicas, Postgres, Redis cache/single-flight, managed queue, managed vector store, object storage and per-tenant keys. One process stops scaling at SQLite write contention and local memory.

## Document gateway

Admin uploads and approved URL imports enter as DRAFT records. The gateway extracts TXT, HTML, PDF or DOCX text, stores source metadata and hashes, then waits for explicit ACTIVE publication. URL imports allow only HTTPS `iith.ac.in` hosts; redirect targets, DNS resolution and private-network addresses are validated. DRAFT and future-dated documents are not indexed or answerable.
