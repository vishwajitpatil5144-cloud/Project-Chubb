import json, re
from app.db import connect
from app.config import today

def normalize(q):
    return re.sub(r"[^a-z0-9]+"," ",q.lower()).strip()

def cache_get(db_path, tenant, query, corpus_version, embedding=None):
    norm=normalize(query)
    with connect(db_path) as con:
        row=con.execute("SELECT * FROM cache WHERE tenant_id=? AND query_norm=?",(tenant,norm)).fetchone()
        if not row or row["corpus_version"]!=corpus_version:
            return None
        if not row["created_at"].startswith(today().isoformat()):
            return None
        doc_versions=json.loads(row["doc_versions"])
        for dv in doc_versions:
            d=con.execute("SELECT version,status,expiry_date,effective_date FROM documents WHERE tenant_id=? AND doc_id=?",(tenant,dv[0])).fetchone()
            if not d or d["version"]!=dv[1] or d["status"]!="ACTIVE": return None
            if d["effective_date"]>today().isoformat() or d["expiry_date"]<today().isoformat(): return None
        return {"answer":row["answer"],"citations":json.loads(row["citations"])}

def cache_put(db_path, tenant, query, answer, citations, doc_versions, corpus_version):
    from datetime import datetime, timezone
    with connect(db_path) as con:
        con.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?,?,?,?,?,?)",(tenant,normalize(query),answer,json.dumps(citations),json.dumps(doc_versions),corpus_version,json.dumps([]),datetime.now(timezone.utc).isoformat()))
