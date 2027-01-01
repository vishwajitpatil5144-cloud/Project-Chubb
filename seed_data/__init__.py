import json, pathlib
from app.db import init_db
from app.ingestion import upsert_document

def seed(db_path="campusassist.db"):
    init_db(db_path)
    root=pathlib.Path(__file__).parent
    changed=0
    for file in sorted(root.glob("campus_*.json")):
        for doc in json.loads(file.read_text(encoding="utf-8")):
            doc.setdefault("retrieved_on","2027-01-01")
            was_changed,_=upsert_document(db_path,doc)
            changed += was_changed
    return changed
