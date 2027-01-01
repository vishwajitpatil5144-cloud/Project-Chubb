# CampusAssist AI

Local multi-campus grounded helpdesk prototype. Option A (grounded answers) is first, Option B (routing) second, and Option C is deferred.

## Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import app; import seed_data; import app.main"
python -c "from seed_data import seed; print(seed('campusassist.db'))"
```

## Run
```powershell
uvicorn app.main:app --reload
streamlit run ui.py
```

## Test
```powershell
pytest -q --tb=short
```

## Verified status
- Offline tests: 30 pass with no Gemini key on 2027-01-01.
- Two-tenant evaluation: 21 queries; 78.6% answer-source accuracy, 100% abstention accuracy, 100% routing accuracy, 100% guardrail accuracy.
- Final rehearsal: 30 tests pass, UI/system/gateway subset 24 tests pass, and fresh temporary database seeding creates 23 documents.
- Live Gemini P0 run: academic, office, bus and safety paths exercised; 4-second outages use verified-link fallback.
- Corpus: 15 IITH catalog documents and 8 Fictional North documents.
- Load test: 1,000 requests at 100 concurrent workers; 0 errors, 28.07 requests/s, P50 3.13 ms, P95 3089.62 ms; 750 cache hits and 250 generated answers.
- Running API P0: 5 informational queries returned `RAG_GENERATED`/cache, attendance refusal returned `GUARDRAIL_ROUTED`, cricket returned abstention, and fee returned a `RAG_GENERATED` disambiguation response after the real fee index was repaired.

## Configuration
Set `APP_TODAY` for deterministic dates, campus admin tokens, and Gemini settings. No API key uses the offline extractive generator. No JWT or external vector database is required.

## Safety and limits
Tenant isolation, active-source expiry, decision refusal, PII redaction, URL validation and append-only audit logs are enforced. The runtime exposes IIT Hyderabad and the fictional North Campus.

## Document gateway
The Admin tab supports PDF, DOCX, TXT and HTML uploads, approved HTTPS URL imports, DRAFT review and explicit publishing.

## Campus scope
The runtime exposes `campus_iit_hyderabad` and `campus_north`. East, South and West seed files remain empty; only North contains fictional demo data.
