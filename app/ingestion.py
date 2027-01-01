import hashlib
import json
from app.db import connect, bump_corpus
from app.config import today

def chunk_text(text,title):
    chunks=[]
    start=0
    while start<len(text):
        end=min(start+400,len(text))
        if end<len(text):
            cut=text.rfind(".",start,end)
            if cut>start+200:
                end=cut+1
        chunks.append(f"{title}. {text[start:end].strip()}")
        start=max(end-60,end)
    return chunks

def create_draft(db_path,doc,source=None):
    from datetime import datetime, timezone
    import uuid
    facts=json.dumps(doc.get("facts",doc.get("tagged_facts",{})),sort_keys=True)
    content_hash=hashlib.sha256((doc["content"]+facts).encode()).hexdigest()
    with connect(db_path) as con:
        live=con.execute("SELECT * FROM documents WHERE tenant_id=? AND doc_id=?",(doc["tenant_id"],doc["doc_id"])).fetchone()
        draft=con.execute("SELECT * FROM drafts WHERE tenant_id=? AND doc_id=?",(doc["tenant_id"],doc["doc_id"])).fetchone()
        highest=max([live["version"] if live else 0,draft["version"] if draft else 0])
        version=highest+1
        con.execute("INSERT OR REPLACE INTO drafts(tenant_id,doc_id,title,department,url,content,effective_date,expiry_date,version,status,owner_id,content_hash,facts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(
            doc["tenant_id"],doc["doc_id"],doc["title"],doc["department"],doc["url"],doc["content"],doc["effective_date"],doc["expiry_date"],version,"DRAFT",doc["owner_id"],content_hash,facts))
        con.execute("INSERT OR REPLACE INTO document_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(
            doc["tenant_id"],doc["doc_id"],doc["title"],doc["department"],doc["url"],doc["content"],doc["effective_date"],doc["expiry_date"],version,"DRAFT",doc["owner_id"],content_hash,facts))
        source_id=source.get("source_id") if source else "SRC-"+uuid.uuid4().hex[:12]
        con.execute("INSERT OR REPLACE INTO document_sources VALUES(?,?,?,?,?,?,?,?,?,?,?)",(
            doc["tenant_id"],source_id,doc["doc_id"],source.get("source_type","manual") if source else "manual",source.get("filename","") if source else "",source.get("mime_type","") if source else "",source.get("url",doc["url"]) if source else doc["url"],content_hash,"READY",source.get("error","") if source else "",datetime.now(timezone.utc).isoformat()))
    return True,version,source_id

def upsert_document(db_path,doc):
    facts=json.dumps(doc.get("facts",doc.get("tagged_facts",{})),sort_keys=True)
    content_hash=hashlib.sha256((doc["content"]+facts).encode()).hexdigest()
    with connect(db_path) as con:
        old=con.execute("SELECT * FROM documents WHERE tenant_id=? AND doc_id=?",(doc["tenant_id"],doc["doc_id"])).fetchone()
        version=(old["version"]+1) if old else 1
        if old:
            old_facts=old["facts"] if "facts" in old.keys() and old["facts"] else "{}"
            if old["content_hash"]==content_hash and old_facts==facts and old["status"]==doc["status"]:
                chunk_count=con.execute("SELECT COUNT(*) FROM chunks WHERE tenant_id=? AND doc_id=?",(doc["tenant_id"],doc["doc_id"])).fetchone()[0]
                if doc["status"]=="ACTIVE" and chunk_count==0:
                    for i,chunk in enumerate(chunk_text(doc["content"],doc["title"])):
                        cid=f"{doc['doc_id']}:v{old['version']}:{i}"
                        con.execute("INSERT OR REPLACE INTO chunks(tenant_id,chunk_id,doc_id,title,content,version) VALUES(?,?,?,?,?,?)",(doc["tenant_id"],cid,doc["doc_id"],doc["title"],chunk,old["version"]))
                        from app.embeddings import encode
                        vector=encode([chunk])[0]
                        con.execute("INSERT OR REPLACE INTO chunk_embeddings(tenant_id,chunk_id,embedding) VALUES(?,?,?)",(doc["tenant_id"],cid,json.dumps(vector.tolist())))
                return False,old["version"]
        con.execute("INSERT OR REPLACE INTO document_versions VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(
            doc["tenant_id"],doc["doc_id"],doc["title"],doc["department"],doc["url"],doc["content"],doc["effective_date"],doc["expiry_date"],version,doc["status"],doc["owner_id"],content_hash,facts))
        d=today().isoformat()
        effective=doc["effective_date"]<=d and doc["expiry_date"]>=d
        if doc["status"]=="EXPIRED":
            con.execute("INSERT OR REPLACE INTO documents(tenant_id,doc_id,title,department,url,content,effective_date,expiry_date,version,status,owner_id,content_hash,facts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(
                doc["tenant_id"],doc["doc_id"],doc["title"],doc["department"],doc["url"],doc["content"],doc["effective_date"],doc["expiry_date"],version,doc["status"],doc["owner_id"],content_hash,facts))
        if not effective and old and old["status"]=="ACTIVE":
            pass
        elif not effective:
            con.execute("INSERT OR REPLACE INTO documents(tenant_id,doc_id,title,department,url,content,effective_date,expiry_date,version,status,owner_id,content_hash,facts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(
                doc["tenant_id"],doc["doc_id"],doc["title"],doc["department"],doc["url"],doc["content"],doc["effective_date"],doc["expiry_date"],version,doc["status"],doc["owner_id"],content_hash,facts))
        if effective:
            con.execute("INSERT OR REPLACE INTO documents(tenant_id,doc_id,title,department,url,content,effective_date,expiry_date,version,status,owner_id,content_hash,facts) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(
                doc["tenant_id"],doc["doc_id"],doc["title"],doc["department"],doc["url"],doc["content"],doc["effective_date"],doc["expiry_date"],version,doc["status"],doc["owner_id"],content_hash,facts))
            con.execute("DELETE FROM chunk_embeddings WHERE tenant_id=? AND chunk_id IN (SELECT chunk_id FROM chunks WHERE tenant_id=? AND doc_id=?)",(doc["tenant_id"],doc["tenant_id"],doc["doc_id"]))
            con.execute("DELETE FROM chunks WHERE tenant_id=? AND doc_id=?",(doc["tenant_id"],doc["doc_id"]))
            if doc["status"]=="ACTIVE":
                for i,chunk in enumerate(chunk_text(doc["content"],doc["title"])):
                    cid=f"{doc['doc_id']}:v{version}:{i}"
                    con.execute("INSERT INTO chunks(tenant_id,chunk_id,doc_id,title,content,version) VALUES(?,?,?,?,?,?)",(
                        doc["tenant_id"],cid,doc["doc_id"],doc["title"],chunk,version))
                    from app.embeddings import encode
                    vector=encode([chunk])[0]
                    con.execute("INSERT OR REPLACE INTO chunk_embeddings(tenant_id,chunk_id,embedding) VALUES(?,?,?)",(
                        doc["tenant_id"],cid,json.dumps(vector.tolist())))
    bump_corpus(db_path,doc["tenant_id"])
    return True,version

def publish_document(db_path,tenant,doc_id):
    with connect(db_path) as con:
        draft=con.execute("SELECT * FROM drafts WHERE tenant_id=? AND doc_id=? AND status='DRAFT'",(tenant,doc_id)).fetchone()
    if not draft:
        return False,None,"DRAFT not found"
    doc=dict(draft)
    doc["status"]="ACTIVE"
    try:
        doc["facts"] = json.loads(doc.get("facts") or "{}")
    except Exception:
        doc["facts"]={}
    changed,version=upsert_document(db_path,doc)
    with connect(db_path) as con:
        con.execute("DELETE FROM drafts WHERE tenant_id=? AND doc_id=?",(tenant,doc_id))
    return True,version,None

def activate_due_documents(db_path):
    d=today().isoformat()
    with connect(db_path) as con:
        rows=con.execute("SELECT * FROM document_versions WHERE status='ACTIVE' AND effective_date<=? AND expiry_date>=? ORDER BY tenant_id,doc_id,version DESC",(d,d)).fetchall()
    seen=set()
    for row in rows:
        key=(row["tenant_id"],row["doc_id"])
        if key in seen:
            continue
        seen.add(key)
        doc=dict(row)
        try:
            doc["facts"] = json.loads(doc.get("facts") or "{}")
        except Exception:
            doc["facts"]={}
        with connect(db_path) as con:
            live=con.execute("SELECT * FROM documents WHERE tenant_id=? AND doc_id=?",key).fetchone()
            if live and live["content_hash"]==doc["content_hash"] and live["status"]=="ACTIVE":
                continue
        upsert_document(db_path,doc)
