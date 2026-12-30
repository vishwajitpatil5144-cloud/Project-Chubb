# Product Decisions

## Scoring
The team uses 1–5 scores; higher is better. Ratings: student impact, risk, 4-week feasibility, data readiness, resilience value.

| Option | Impact | Risk | Effort | Data | Resilience | Total |
|---|---:|---:|---:|---:|---:|---:|
| A grounded answers | 5 | 4 | 5 | 5 | 5 | 24 |
| B routing | 4 | 4 | 4 | 4 | 4 | 20 |
| C recommender | 3 | 2 | 2 | 2 | 2 | 11 |

**Chosen order: A, then B, defer C.** A directly answers the highest-volume need and is measurable by source accuracy and abstention. B is the safety net for unresolved cases and makes the support process complete. C requires consent and privacy controls and stronger behavioural evaluation.

## Four-week plan
- Engineer-weeks 1–2: data, ingestion, guardrails, cache and grounded RAG.
- Engineer-weeks 2–3: resilience and routing worker.
- Engineer-week 4: UI, evaluation, load test and judges' walkthrough.

## Success metrics
Source accuracy, correct abstention, guardrail false positives/negatives, routing accuracy, P95 latency, cache hit rate, fallback count and DLQ count.

## Risks
Document ownership and stale/duplicate content can create incorrect results. Misrouting remains possible; low-confidence cases go to General Triage. Resilience must preserve quick read-only fallbacks.

The order changes if document governance is not deliverable (delay A), or if unresolved demand is already the dominant measured cost (accelerate B). C should not start before consent and privacy review.
