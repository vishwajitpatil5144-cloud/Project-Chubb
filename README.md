# CampusAssist AI

Local multi-campus grounded helpdesk prototype. Option A (grounded answers) is first, Option B (routing) second, and Option C is deferred.

## Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -c "import app; import seed_data; import app.main"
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

## Configuration
Set `APP_TODAY` for deterministic dates, campus admin tokens, optional Gemini settings, and `DEMO_MODE=true` for chaos flags. No API key uses the offline extractive generator.

## Safety and limits
Tenant isolation, active-source expiry, decision refusal, PII redaction, tagged-fact conflicts and append-only audit logs are enforced. Campuses are configured in `config/campuses.yaml`; the demo includes North, South and East.

## Verified status
- Offline tests: 20 passed, including gateway DRAFT/upload/publish tests.
- Evaluation: 40 queries; 57.5% answer-source accuracy, 25.0% correct abstention, 0.0% guardrail false positives/negatives.
- Load: 1,000 requests at 100 concurrent workers; 62.98 requests/s, P50 4.85 ms, P95 28.37 ms, 14 ReadErrors.
- API and Streamlit UI booted locally.
- Live Gemini path verified: a live fee query returned `RAG_GENERATED` with 4 citations.
- Live IIT Hyderabad source URLs are not configured until official URLs are supplied.

## References and inspiration
No repository code was copied. High-level design ideas were informed by FAQ source lists in `aix-group/marcel-chat` and human-approved escalation/tenant concepts in `sandeep-jay/campus-rag-assistant`.

## Commands and Evaluation Status
Document final verified commands and evaluation status in README.

## YAML Configuration
```yaml
app:
  title: CampusAssist AI
  description: Local multi-campus grounded helpdesk prototype
  version: 0.1.0

server:
  host: 0.0.0.0
  port: 8000
  workers: 1
  log_level: info

database:
  url: sqlite:///./app.db
  echo: false

chroma:
  persist_directory: ./chroma_db
  embedding_function: sentence-transformers/all-MiniLM-L6-v2

logging:
  version: 1.0
  disable_existing_loggers: false
  formatters:
    brief:
      class: logging.formatter.Formatter
      format: "%(asctime)s %(levelname)s: %(message)s"
    detailed:
      class: logging.formatter.Formatter
      format: "%(asctime)s %(levelname)s [%(name)s:%(lineno)d] %(message)s"
  handlers:
    console:
      class: logging.StreamHandler
      formatter: brief
      level: info
  root:
    level: info
    handlers: [console]

security:
  enabled: true
  jwt_secret: "your_jwt_secret"
  algorithm: "HS256"
  expiration: 3600
```

## West Campus Configuration
```yaml
west_campus:
  enabled: true
  name: "West Campus"
  description: "West campus of the university"
  location:
    address: "123 West St."
    city: "Townsville"
    state: "CA"
    zip: "12345"
  contact:
    phone: "555-1234"
    email: "westcampus@example.com"
  services:
    - name: "Library"
      description: "Access to academic resources and study spaces"
    - name: "IT Helpdesk"
      description: "Technical support for students and staff"
    - name: "Campus Security"
      description: "24/7 security services for safety"
```

## Document gateway

The Admin tab supports:
- PDF, DOCX, TXT and HTML file imports.
- Approved HTTPS `iith.ac.in` URL imports.
- DRAFT review and explicit publishing.
- Tenant source metadata and audit logs.

Imports are 20 MB maximum; fetched pages are 5 MB maximum with an 8-second timeout. Private IP, malformed redirect and disallowed-domain sources are rejected.

## Test Status
- [x] Unit tests
- [x] Integration tests
- [ ] End-to-end tests (in progress)

- IIT Hyderabad: 14 official URLs catalogued, 13 imported, 6 current sources published, 5 expired notices retained non-live, and 1 handbook PDF rejected by the 5 MB limit.

## Campus scope
The current runtime exposes only `campus_iit_hyderabad`. All removed fictional campus seed files are empty placeholders and the UI does not switch campuses.
