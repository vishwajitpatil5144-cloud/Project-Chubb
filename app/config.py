import os
from datetime import date
from dotenv import load_dotenv
load_dotenv()
from app.yaml_config import campuses, rules

TENANTS = tuple(campuses().keys())
RETRIEVAL_THRESHOLD = float(rules().get("retrieval_threshold",0.01))
ROUTING_CONFIDENCE = float(rules().get("routing_confidence",0.75))
SEMANTIC_CACHE = bool(rules().get("semantic_cache",False))

LLM_TIMEOUT_SECONDS = float(os.getenv("LLM_TIMEOUT_SECONDS", "4"))
DEMO_MODE = os.getenv("DEMO_MODE", "true").lower() == "true"
DB_PATH = os.getenv("APP_DB", "campusassist.db")
CHROMA_DIR = os.getenv("CHROMA_DIR", "chroma")

DEPARTMENTS = {
    "Finance & Accounts": ("finance-north@example.edu", 4),
    "Hostel Office": ("hostel-north@example.edu", 4),
    "Academic Affairs": ("academics-north@example.edu", 8),
    "Examinations & Registrar": ("registrar-north@example.edu", 8),
    "Scholarships & Aid": ("aid-north@example.edu", 8),
    "Transport & Campus Services": ("transport-north@example.edu", 8),
    "General Triage": ("triage-north@example.edu", 24),
}

def today():
    raw=os.getenv("APP_TODAY")
    if raw:
        return date.fromisoformat(raw)
    return date.today()

def admin_token(tenant: str):
    if tenant not in campuses():
        return ""
    key=campuses()[tenant]["admin_token_env"]
    fallbacks={"campus_iit_hyderabad":"iit-hyderabad-demo-admin","campus_north":"north-demo-admin"}
    return os.getenv(key,fallbacks.get(tenant,"demo-admin-"+tenant))
