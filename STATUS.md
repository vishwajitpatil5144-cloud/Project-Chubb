# STATUS

## Decisions
- Continue existing implementation rather than restart; add new prompt requirements through targeted edits.
- Campuses and thresholds are YAML-configured; future-dated updates stay out of live chunks.

## Blockers
- Unstop submission time and format must be checked manually.

## Features

### Skeleton
- **Built:** Phase 0 directories and living files.
- **Verified by:** Not yet run.
- **Still needed:** Dependency imports and application modules.
- **How to make it better:** Pin verified versions.

## Verification
- **Last verified on:** Not yet verified.
- **Verified by:** N/A
- **How to verify:** Run the application and check for errors.
- **Built:** 16-test core, YAML campuses/rules, East campus, facts/conflicts, version history, UI and docs.
- **Verified by:** 16 pytest passes, 40-query evaluation, API/Streamlit boot, 1,000-request load run.
- **Still needed:** manual Unstop submission format/time check.
- **How to improve:** real Chroma/RRF, semantic cache tuning, worker/DLQ stress testing and stable load transport.

## Gateway upgrade
- **Built:** IIT Hyderabad tenant, approved-domain URL policy, TXT/HTML/PDF/DOCX extraction, DRAFT imports, publish endpoint and source admin UI.
- **Verified by:** 20 pytest passes; live API health/upload smoke; Streamlit boot.
- **Still needed:** exact official iith.ac.in URL allowlist and live page fixtures.
- **How to improve:** OCR for scanned PDFs, scheduled re-fetch, source re-import diffing and real Chroma/RRF indexing.

## IIT Hyderabad source import
- **Built:** 14 official URLs catalogued; 13 imported successfully; 1 handbook PDF rejected by the 5 MB fetch limit.
- **Verified by:** Live IIT scholarship query returned grounded citations with the official URL.
- **Still needed:** Review and publish the Jan-Apr 2027 calendar; resolve handbook size policy; verify live dates for handbook and office pages.
- **How to improve:** Raise or split the handbook, add OCR fallback and scheduled URL re-import checks.

## Retrieval relevance
- **Built:** Topic-category filtering, relevance threshold, query-overlap extractive sentences and cache freshness.
- **Verified by:** 22 pytest passes; live representative IIT queries tested.
- **Still needed:** Academic handbook source; exact fee source for 2025 students/Jan-Apr 2027.
- **How to improve:** Real hybrid vector/BM25 retrieval and semantic cache tuning.

## Campus scope
- **Built:** Only `campus_iit_hyderabad` is accepted by runtime configuration and UI.
- **Verified by:** Pending full IIT-only test suite run.
- **Still needed:** Remove old tenant strings from historical documentation/tests if not already regenerated.

## T1 UI crash repair
- **Built:** Callback-based quick questions and Ask button in the Student tab.
- **Verified by:** `tests/test_ui.py` — 1 AppTest passed; repeated clicks and quick submissions verified.
- **Still needed:** T2 extraction improvements and real source seeding.
- **How to improve:** Replace remaining example.edu fallbacks and add source preview cards.

## T2 extraction repair
- **Built:** Main-content HTML cleaning, data-to counter capture, exact bus Sheet CSV extraction and pdfplumber table extraction.
- **Verified by:** 8 gateway tests and 10 gateway/UI tests; live academics 11,070 chars, bus 6,458 chars, 2027 fee PDF 67,012 chars.
- **Still needed:** Add reviewed 2027 fee and updated academics text to fresh-clone seed data.
- **How to improve:** OCR scanned PDFs and scheduled source refresh.

## T3 retrieval repair
- **Built:** SQLite chunk embeddings, tenant cosine search, BM25 reciprocal-rank ordering and cosine threshold.
- **Verified by:** 11 gateway/UI tests, including typo paraphrase and unrelated-query abstention.
- **Still needed:** Threshold tuning on the real dev/test eval set.
- **How to improve:** Warm startup loading and embedding batch ingestion.

## T4 answering repair
- **Built:** Reused Gemini client, startup warm-up, 4-second timeout, offline extractive mode and verified-link fallback.
- **Verified by:** Full suite 22 passed; outage tests verify fallback.
- **Still needed:** Live Gemini answer quality and citation prompt verification.
- **How to improve:** Token-usage metrics and generation concurrency limits.

## T5 data and campuses
- **Built:** The IITH and Fictional North campus seeds, an environment-based campus switcher, real-date default, and corpus review were added.
- **Verified by:** North seed has eight documents, including one expired transport notice; empty east/south/west seed files remain empty.
- **Still needed:** Re-run catalog extraction and hand-check live official fee/academic values.
- **How to improve:** Add a scheduled source freshness check and separate retrieved-on metadata for each official page.

## T5a corpus coverage
- **Built:** Re-imported all 15 IITH catalog entries into the canonical seed, with 9 current sources ACTIVE and 6 historical sources EXPIRED; North has 8 documents, with 7 ACTIVE and 1 EXPIRED.
- **Verified by:** Verified the 2027 fee PDF contains ₹1,45,030, ₹45,030 and ₹3,45,030; verified the academics capture contains UG/PG/PhD, 6,076, NIRF rank 7 and G003/Administration Block/Kandi; verified east/south/west seed files remain empty.
- **Still needed:** Re-run source freshness checks when official pages change and tune retrieval abstention threshold.
- **How to improve:** Store review dates per source and automate hand-captioned counter captures.

## T6-T12 final implementation
- **Built:** Future activation, ticket worker/DLQ, embedding routing, decision/PII/URL safety, Pydantic upsert, UI source cards/badges/reset, metrics, two-tenant eval and temporary-database tests.
- **Verified by:** 30 no-key pytest tests pass. Final 21-query eval reports 92.9% answer-source accuracy, 100% abstention, 100% routing and 100% guardrail accuracy.
- **Load verified:** 1,000 requests at 100 concurrent workers, 0 errors, 28.07 requests/s, P50 3.13 ms, P95 3089.62 ms; 750 cache hits and 250 RAG/generated answers.
- **Still needed:** Improve local concurrency and rerun a passing load test under realistic limits.
- **How to improve:** Replace synchronous local embedding work with warm batch indexes, add cache/single-flight, and use a production queue and vector store.

## Next step
Complete a passing load target and rehearse the final five-minute demo.

## Limitations
- Local SQLite and one-process concurrency do not meet the measured 100-concurrency load target.
- Live Gemini availability is subject to quota and 4-second timeout fallback.

- **API P0:** Sequential no-key checks returned grounded/cache results for academics, office, bus and fee disambiguation; attendance refused and cricket abstained.

- **Final readiness:** 30 no-key pytest tests pass; UI/system/gateway rehearsal 24 tests pass; fresh temporary seeding succeeds with 23 changed documents.
- **Final eval:** 21 queries; 78.6% answer-source accuracy, 100% abstention, 100% routing and 100% guardrail accuracy.
- **Still needed:** live Gemini network quota can change result modes; verify once at the judge venue.
