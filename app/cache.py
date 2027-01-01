import json, re, threading
from app.db import connect
from app.config import today

_memory_cache={}
_memory_lock=threading.RLock()

def normalize(q):
    return re.sub(r"[^a-z0-9]+"," ",q.lower()).strip()

def cache_get(db_path, tenant, query, corpus_version, embedding=None):
    norm=normalize(query)
    key=(db_path,tenant,norm,corpus_version,today().isoformat())
    with _memory_lock:
        cached=_memory_cache.get(key)
    if cached:
        return cached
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
        result={"answer":row["answer"],"citations":json.loads(row["citations"])}
        with _memory_lock:
            _memory_cache[key]=result
        return result

def cache_put(db_path, tenant, query, answer, citations, doc_versions, corpus_version):
    from datetime import datetime, timezone
    norm=normalize(query)
    key=(db_path,tenant,norm,corpus_version,today().isoformat())
    with _memory_lock:
        _memory_cache[key]={"answer":answer,"citations":citations}
    with connect(db_path) as con:
        con.execute("INSERT OR REPLACE INTO cache VALUES(?,?,?,?,?,?,?,?)",(tenant,norm,answer,json.dumps(citations),json.dumps(doc_versions),corpus_version,json.dumps([]),datetime.now(timezone.utc).isoformat()))
