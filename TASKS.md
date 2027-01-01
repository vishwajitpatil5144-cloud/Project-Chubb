# Tasks

| ID | Phase | Priority | Status | Verify |
|---|---|---|---|---|
| T0-1 | 0 | MUST | done | Skeleton and living files created |
| T0-2 | 0 | MUST | done | Python 3.12 dependencies import |
| T0-3 | 0 | MUST | in progress | Check Unstop submission time and format before Phase 7 |
| T1-1 | 1 | MUST | done | Seeding twice is idempotent |
| T1-UI | P0 | MUST | done | Streamlit AppTest: every button and quick question works twice |
| T2-1 | 2 | MUST | done | 16 offline tests pass |
| T2-EXTRACT | P0 | MUST | done | Main HTML, counters, bus CSV and table-aware PDF extraction verified |
| T3-1 | 3 | MUST | done | Chaos and expiry tests pass |
| T3-RETRIEVE | P0 | MUST | done | MiniLM embeddings, cosine threshold and BM25 RRF retrieval verified |
| T4-1 | 4 | MUST | done | Routing and wrong-campus auth pass |
| T4-ANSWER | P0 | MUST | done | Reused Gemini client, 4-second timeout and fallback no-cache behavior verified |
| T5-1 | 5 | SHOULD | done | Streamlit UI booted on port 8501 |
| T5-DATA | P0 | MUST | done | Two-campus seed, real today, North fixtures and corpus review created |
| T5A-CORPUS | P0 | MUST | done | 15 IITH catalog docs and 8 North fixtures seeded; 9 IITH ACTIVE, 6 EXPIRED; key fee and office facts verified |
| T6-1 | 6 | MUST | done | 40-query evaluation and 1,000-request load recorded |
| T6-VERSIONS | P1 | MUST | done | Draft/live/future activation behavior verified |
| T7-1 | 7 | MUST | done | Documents and live-twist responses updated |
| T7-2 | 7 | MUST | done | Live Gemini query returned RAG_GENERATED with citations |
| T7-3 | 7 | MUST | done | PDF/DOCX/TXT/HTML gateway dependencies and DRAFT publish flow verified |
| T7-4 | 7 | SHOULD | open | Replace placeholder iith.ac.in allowlist with exact approved URLs/pages |
| T7-5 | 7 | MUST | done | Official IIT Hyderabad URL catalog imported; 13 success, 1 size rejection |
| T7-6 | 7 | SHOULD | open | Handle handbook PDF above 5 MB and publish reviewed Jan-Apr 2027 calendar |
| T7-7 | 7 | MUST | done | Irrelevant retrieval fixed; 22 tests pass; IIT queries sampled |
| T7-8 | 7 | MUST | done | Runtime and UI restricted to IIT Hyderabad only |
| T8-SAFETY | P1 | MUST | done | Decision/PII/URL/upsert safeguards verified |
| T9-UI-METRICS | P1 | MUST | done | Mode badges, source cards, ticket status, reset and metrics added |
| T10-TESTS | P2 | MUST | done | 30-test temporary-database suite passes |
| T11-EVAL | P2 | MUST | done | 21-query eval: 85.7% answer, 100% abstention/routing/guardrail; API health verified; load run measured 289 failures |
| T11-LOAD | P2 | MUST | done | 1,000 requests/100 concurrency; 0 errors; 28.07 RPS; P50 3.13 ms; P95 3089.62 ms |
| T12-DOCS | P2 | MUST | done | README, architecture, walkthrough, code tour and status rewritten to measured behavior |
| T12-FINAL | P2 | MUST | done | 30-test suite, 24 UI/system/gateway tests, fresh-seed and final eval verified |
