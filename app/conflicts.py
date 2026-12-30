import json
from app.db import connect, active_documents
from app.config import today

def find_conflicts(db_path, tenant, retrieved_doc_ids):
    """Compare only tagged facts from current documents."""
    current=active_documents(db_path,tenant)
    selected={d["doc_id"]:d for d in current if d["doc_id"] in retrieved_doc_ids}
    facts={}
    for doc in selected.values():
        raw=doc.get("facts") or "{}"
        values=json.loads(raw) if isinstance(raw,str) else raw
        for key,value in values.items():
            facts.setdefault(key,set()).add((str(value),doc["doc_id"],doc["title"],doc["department"]))
    conflicts=[]
    for key,values in facts.items():
        distinct={v[0] for v in values}
        if len(distinct)>1:
            conflicts.append({"key":key,"sources":[{"value":v[0],"doc_id":v[1],"title":v[2],"department":v[3]} for v in values]})
    return conflicts
