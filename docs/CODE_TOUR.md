# Code Tour

- `app/config.py`: loads campus and rule settings. Judge question: “Can a third campus join?” Answer: add it to `config/campuses.yaml`, seed data and an admin-token environment variable.
- `app/db.py`: SQLite tables and append-only audit protection. Judge question: “Where is isolation enforced?” Answer: tenant IDs on documents, chunks, cache, tickets and audit operations.
- `app/ingestion.py`: chunks, stores every version and keeps future-dated updates from replacing live text.
- `app/guardrails.py`: redacts PII and blocks decision requests with clear policy routing.
- `app/cache.py`: exact tenant cache; semantic matching stays configurable and off in the demo.
- `app/retrieval_hybrid.py`: NumPy cosine retrieval merged with BM25 reciprocal-rank fusion and tenant freshness gates.
- `app/conflicts.py`: compares only tagged facts and reports contradictions instead of choosing silently.
- `app/llm.py`: offline extractive answer or async Gemini call; limits and outages return links.
- `app/pipeline.py`: enforces the query order: validate, refuse, cache, retrieve, conflict check, generate.
- `app/router.py`: classifies unresolved cases and manages ticket states.
- `app/main.py`: student and campus-admin API endpoints and access checks.
- `app/document_gateway.py`: extracts uploads and approved URL text, removes unsafe HTML, validates domains and blocks private network targets.
  - `/documents/upload`: imports a file as DRAFT.
  - `/documents/import-url`: imports an approved IIT Hyderabad webpage as DRAFT.
  - `/documents/{tenant_id}/{doc_id}/publish`: publishes a DRAFT through the existing version and cache invalidation pipeline.
