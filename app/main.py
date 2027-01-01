import time
import re
import uuid
import httpx
import os
from fastapi import FastAPI, Header, HTTPException, Query, UploadFile, File, Form
from pydantic import BaseModel
from app.pipeline import CampusSystem
from app.db import init_db, connect, active_documents
from app.config import TENANTS, admin_token
from app.ingestion import upsert_document, create_draft, publish_document
from app.document_gateway import extract_text, fetch_url, validate_filename, content_hash
from app.db import log_audit

app=FastAPI(title="CampusAssist AI")
system=CampusSystem()

class ImportUrlIn(BaseModel):
    tenant_id:str
    url:str
    title:str=None
    department:str="General Triage"
    effective_date:str="2026-12-30"
    expiry_date:str="2027-12-31"

class QueryIn(BaseModel):
    tenant_id:str
    query:str
    simulate_llm_outage:bool=False
    simulate_retrieval_outage:bool=False
    simulate_routing_failure:bool=False

class UpsertIn(BaseModel):
    tenant_id:str
    doc_id:str
    title:str
    department:str="General Triage"
    url:str=""
    content:str
    effective_date:str="2026-12-30"
    expiry_date:str="2027-12-31"
    version:int|None=None
    owner_id:str=""
    status:str="DRAFT"
    facts:dict={}

@app.on_event("startup")
def startup():
    import os
    os.environ.pop("GEMINI_API_KEY",None)
    init_db(system.db)
    try:
        from seed_data import seed
        seed(system.db)
    except Exception:
        pass
    try:
        from app.llm import warm_llm
        warm_llm()
    except Exception:
        pass
    try:
        from app.ingestion import activate_due_documents
        activate_due_documents(system.db)
    except Exception:
        pass
    try:
        import threading
        from app.router import worker_once
        def worker_loop():
            while True:
                try:
                    worker_once(system.db)
                except Exception:
                    pass
                time.sleep(1)
        threading.Thread(target=worker_loop,daemon=True,name="campusassist-ticket-worker").start()
    except Exception:
        pass
    try:
        import threading
        from app.db import flush_metrics
        def metrics_loop():
            while True:
                try:
                    flush_metrics()
                except Exception:
                    pass
                time.sleep(0.25)
        threading.Thread(target=metrics_loop,daemon=True,name="campusassist-metrics-flusher").start()
    except Exception:
        pass
    try:
        from app.retrieval_hybrid import _get_index
        for tenant in TENANTS:
            _get_index(system.db,tenant)
    except Exception:
        pass

@app.post("/query")
async def query_api(body:QueryIn):
    if body.tenant_id not in TENANTS: raise HTTPException(400,"Unknown tenant")
    return await system.query(body.tenant_id,body.query,{"simulate_llm_outage":body.simulate_llm_outage,"simulate_retrieval_outage":body.simulate_retrieval_outage,"simulate_routing_failure":body.simulate_routing_failure})

@app.get("/health")
def health(): return {"status":"ok","tenants":list(TENANTS)}

def require_admin(tenant,x_admin_token):
    if tenant not in TENANTS or x_admin_token!=admin_token(tenant): raise HTTPException(403,"Forbidden")

@app.get("/documents/{tenant_id}")
def documents(tenant_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    with connect(system.db) as con:return [dict(r) for r in con.execute("SELECT * FROM documents WHERE tenant_id=? ORDER BY doc_id",(tenant_id,))]

@app.post("/documents/upsert")
def upsert(doc:UpsertIn,x_admin_token:str=Header(None)):
    require_admin(doc.tenant_id,x_admin_token)
    changed,version=upsert_document(system.db,doc.model_dump(exclude={"version"}))
    return {"changed":changed,"version":version}

@app.get("/tickets/{tenant_id}")
def list_tickets(tenant_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    with connect(system.db) as con:return [dict(r) for r in con.execute("SELECT * FROM tickets WHERE tenant_id=? ORDER BY created_at DESC",(tenant_id,))]

@app.get("/tickets/{tenant_id}/{ticket_id}")
def ticket_status(tenant_id:str,ticket_id:str):
    if tenant_id not in TENANTS:raise HTTPException(400,"Unknown tenant")
    with connect(system.db) as con:
        r=con.execute("SELECT status FROM tickets WHERE tenant_id=? AND ticket_id=?",(tenant_id,ticket_id)).fetchone()
    if not r:raise HTTPException(404,"Ticket not found")
    return {"status":r["status"]}

@app.post("/tickets/{tenant_id}/{ticket_id}/retry")
def retry_ticket(tenant_id:str,ticket_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    with connect(system.db) as con:
        con.execute("UPDATE tickets SET status='QUEUED',retry_count=retry_count+1 WHERE tenant_id=? AND ticket_id=?",(tenant_id,ticket_id))
    return {"status":"QUEUED"}

@app.get("/audit-logs/{tenant_id}")
def audits(tenant_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    with connect(system.db) as con:return [dict(r) for r in con.execute("SELECT * FROM audit WHERE tenant_id=? ORDER BY created_at DESC",(tenant_id,))]

@app.get("/metrics/{tenant_id}")
def metrics(tenant_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    from app.db import flush_metrics
    flush_metrics()
    with connect(system.db) as con:
        return {"total_queries":con.execute("SELECT COUNT(*) FROM metrics WHERE tenant_id=? AND event='query'",(tenant_id,)).fetchone()[0],"open_tickets":con.execute("SELECT COUNT(*) FROM tickets WHERE tenant_id=? AND status!='ROUTED' AND status!='DLQ'",(tenant_id,)).fetchone()[0],"active_documents":len(active_documents(system.db,tenant_id))}

@app.post("/documents/upload")
async def upload_document(tenant_id:str=Form(...),title:str=Form(...),department:str=Form("General Triage"),effective_date:str=Form("2026-12-30"),expiry_date:str=Form("2027-12-31"),file:UploadFile=File(...),x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    name,suffix=validate_filename(file.filename)
    data=await file.read()
    try:
        text=extract_text(name,file.content_type or "",data)
    except ValueError as exc:
        log_audit(system.db,tenant_id,"SOURCE_REJECTED",str(exc))
        raise HTTPException(400,str(exc))
    slug=re.sub(r"[^a-z0-9]+","-",title.lower()).strip("-") or "uploaded-source"
    doc_id="upload-"+slug+"-"+uuid.uuid4().hex[:8]
    doc={"tenant_id":tenant_id,"doc_id":doc_id,"title":title,"department":department,"url":"","content":text,"effective_date":effective_date,"expiry_date":expiry_date,"owner_id":tenant_id+"-admin","status":"DRAFT","facts":{}}
    source={"source_type":"upload","filename":name,"mime_type":file.content_type or "","url":"","error":""}
    changed,version,source_id=create_draft(system.db,doc,source)
    log_audit(system.db,tenant_id,"SOURCE_IMPORTED",f"{name} ({suffix}) as DRAFT")
    return {"changed":changed,"tenant_id":tenant_id,"doc_id":doc_id,"source_id":source_id,"version":version,"status":"DRAFT","text_chars":len(text)}

@app.post("/documents/import-url")
async def import_url(body:ImportUrlIn,x_admin_token:str=Header(None)):
    require_admin(body.tenant_id,x_admin_token)
    try:
        imported=await fetch_url(body.url)
    except (ValueError,httpx.HTTPError) as exc:
        log_audit(system.db,body.tenant_id,"SOURCE_REJECTED",str(exc))
        raise HTTPException(400,str(exc))
    title=body.title or imported["title"]
    slug=re.sub(r"[^a-z0-9]+","-",title.lower()).strip("-") or "website-source"
    doc_id="url-"+slug+"-"+uuid.uuid4().hex[:8]
    doc={"tenant_id":body.tenant_id,"doc_id":doc_id,"title":title,"department":body.department,"url":imported["final_url"],"content":imported["text"],"effective_date":body.effective_date,"expiry_date":body.expiry_date,"owner_id":body.tenant_id+"-admin","status":"DRAFT","facts":{}}
    source={"source_type":"url","filename":"","mime_type":imported["mime_type"],"url":imported["final_url"],"error":""}
    changed,version,source_id=create_draft(system.db,doc,source)
    log_audit(system.db,body.tenant_id,"SOURCE_IMPORTED",imported["final_url"]+" as DRAFT")
    return {"changed":changed,"tenant_id":body.tenant_id,"doc_id":doc_id,"source_id":source_id,"version":version,"status":"DRAFT","text_chars":len(imported["text"])}

@app.get("/documents/{tenant_id}/sources")
def source_documents(tenant_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    with connect(system.db) as con:
        rows=con.execute("SELECT * FROM document_sources WHERE tenant_id=? ORDER BY fetched_at DESC",(tenant_id,)).fetchall()
    return [dict(r) for r in rows]

@app.post("/documents/{tenant_id}/{doc_id}/publish")
def publish_source(tenant_id:str,doc_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    changed,version,error=publish_document(system.db,tenant_id,doc_id)
    with connect(system.db) as con:
        con.execute("UPDATE document_sources SET extraction_status='PUBLISHED' WHERE tenant_id=? AND doc_id=?",(tenant_id,doc_id))
    log_audit(system.db,tenant_id,"DOCUMENT_VERSION_BUMP",doc_id+" published as v"+str(version))
    return {"changed":changed,"tenant_id":tenant_id,"doc_id":doc_id,"version":version,"status":"ACTIVE"}

@app.post("/admin/{tenant_id}/reset-demo")
def reset_demo(tenant_id:str,x_admin_token:str=Header(None)):
    require_admin(tenant_id,x_admin_token)
    with connect(system.db) as con:
        con.execute("DELETE FROM cache WHERE tenant_id=?",(tenant_id,))
        con.execute("DELETE FROM tickets WHERE tenant_id=?",(tenant_id,))
        con.execute("DELETE FROM metrics WHERE tenant_id=?",(tenant_id,))
        con.execute("DELETE FROM audit WHERE tenant_id=?",(tenant_id,))
    from seed_data import seed
    seed(system.db)
    return {"status":"reset","tenant_id":tenant_id}
