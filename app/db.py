import sqlite3
import queue
import threading
import time
from contextlib import contextmanager
from app.config import DB_PATH, today, TENANTS

_metric_queue=queue.Queue()
_metric_lock=threading.Lock()

def record_metric(db_path,tenant,event,value=1.0):
    from datetime import datetime, timezone
    _metric_queue.put((db_path,tenant,event,float(value),datetime.now(timezone.utc).isoformat()))

def flush_metrics(max_items=1000):
    items=[]
    for _ in range(max_items):
        try:
            items.append(_metric_queue.get_nowait())
        except queue.Empty:
            break
    if not items:
        return
    groups={}
    for db_path,tenant,event,value,created in items:
        groups.setdefault(db_path,[]).append((tenant,event,value,created))
    for db_path,rows in groups.items():
        with _metric_lock:
            with connect(db_path) as con:
                con.executemany("INSERT INTO metrics(tenant_id,event,value,created_at) VALUES(?,?,?,?)",rows)

@contextmanager
def connect(db_path=DB_PATH):
    con = sqlite3.connect(db_path, timeout=30, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA busy_timeout=30000")
    try:
        yield con
        con.commit()
    except Exception:
        con.rollback()
        raise
    finally:
        con.close()

def init_db(db_path=DB_PATH):
    with connect(db_path) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS documents(tenant_id TEXT,doc_id TEXT,title TEXT,department TEXT,url TEXT,content TEXT,effective_date TEXT,expiry_date TEXT,version INTEGER,status TEXT,owner_id TEXT,content_hash TEXT,facts TEXT,PRIMARY KEY(tenant_id,doc_id));
        CREATE TABLE IF NOT EXISTS document_versions(tenant_id TEXT,doc_id TEXT,title TEXT,department TEXT,url TEXT,content TEXT,effective_date TEXT,expiry_date TEXT,version INTEGER,status TEXT,owner_id TEXT,content_hash TEXT,facts TEXT,PRIMARY KEY(tenant_id,doc_id,version));
        CREATE TABLE IF NOT EXISTS corpus(tenant_id TEXT PRIMARY KEY,corpus_version INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE IF NOT EXISTS chunks(tenant_id TEXT,chunk_id TEXT,doc_id TEXT,title TEXT,content TEXT,PRIMARY KEY(tenant_id,chunk_id));
        CREATE TABLE IF NOT EXISTS chunk_embeddings(tenant_id TEXT,chunk_id TEXT,embedding TEXT,PRIMARY KEY(tenant_id,chunk_id));
        CREATE TABLE IF NOT EXISTS cache(tenant_id TEXT,query_norm TEXT,answer TEXT,citations TEXT,doc_versions TEXT,corpus_version INTEGER,embedding TEXT,created_at TEXT,PRIMARY KEY(tenant_id,query_norm));
        CREATE TABLE IF NOT EXISTS tickets(tenant_id TEXT,ticket_id TEXT,reason TEXT,query TEXT,context_summary TEXT,attached_docs TEXT,department TEXT,confidence REAL,status TEXT,retry_count INTEGER DEFAULT 0,next_attempt_at TEXT,created_at TEXT,updated_at TEXT,PRIMARY KEY(tenant_id,ticket_id));
        CREATE TABLE IF NOT EXISTS audit(tenant_id TEXT,action TEXT,details TEXT,created_at TEXT);
        CREATE TABLE IF NOT EXISTS metrics(tenant_id TEXT,event TEXT,value REAL,created_at TEXT);
        CREATE TABLE IF NOT EXISTS state(key TEXT PRIMARY KEY,value TEXT);
        CREATE TABLE IF NOT EXISTS document_sources(tenant_id TEXT,source_id TEXT,doc_id TEXT,source_type TEXT,original_filename TEXT,mime_type TEXT,source_url TEXT,content_hash TEXT,extraction_status TEXT,extraction_error TEXT,fetched_at TEXT,PRIMARY KEY(tenant_id,source_id));
        CREATE TABLE IF NOT EXISTS drafts(tenant_id TEXT,doc_id TEXT,title TEXT,department TEXT,url TEXT,content TEXT,effective_date TEXT,expiry_date TEXT,version INTEGER,status TEXT,owner_id TEXT,content_hash TEXT,facts TEXT,PRIMARY KEY(tenant_id,doc_id));
        CREATE TRIGGER IF NOT EXISTS audit_no_update BEFORE UPDATE ON audit BEGIN SELECT RAISE(ABORT,'audit append-only'); END;
        CREATE TRIGGER IF NOT EXISTS audit_no_delete BEFORE DELETE ON audit BEGIN SELECT RAISE(ABORT,'audit append-only'); END;
        """)
        cols={r[1] for r in con.execute("PRAGMA table_info(documents)")}
        if "facts" not in cols:
            con.execute("ALTER TABLE documents ADD COLUMN facts TEXT")
        chunk_cols={r[1] for r in con.execute("PRAGMA table_info(chunks)")}
        if "version" not in chunk_cols:
            con.execute("ALTER TABLE chunks ADD COLUMN version INTEGER DEFAULT 1")
        ticket_cols={r[1] for r in con.execute("PRAGMA table_info(tickets)")}
        if "chaos" not in ticket_cols:
            con.execute("ALTER TABLE tickets ADD COLUMN chaos INTEGER DEFAULT 0")
        if "dlq_reason" not in ticket_cols:
            con.execute("ALTER TABLE tickets ADD COLUMN dlq_reason TEXT")
        for tenant in TENANTS:
            con.execute("INSERT OR IGNORE INTO corpus VALUES(?,1)",(tenant,))

def log_audit(db_path, tenant, action, details=""):
    from datetime import datetime, timezone
    with connect(db_path) as con:
        con.execute("INSERT INTO audit VALUES(?,?,?,?)",(tenant,action,details,datetime.now(timezone.utc).isoformat()))

def bump_corpus(db_path, tenant, action="DOCUMENT_VERSION_BUMP"):
    from datetime import datetime, timezone
    now=datetime.now(timezone.utc).isoformat()
    with connect(db_path) as con:
        con.execute("UPDATE corpus SET corpus_version=corpus_version+1 WHERE tenant_id=?",(tenant,))
        con.execute("DELETE FROM cache WHERE tenant_id=?",(tenant,))
        con.execute("INSERT INTO audit VALUES(?,?,?,?)",(tenant,action,"",now))
        con.execute("INSERT INTO audit VALUES(?,?,?,?)",(tenant,"CACHE_INVALIDATE","",now))

def active_documents(db_path, tenant):
    d=today().isoformat()
    with connect(db_path) as con:
        rows=con.execute("SELECT * FROM documents WHERE tenant_id=? AND status='ACTIVE' AND effective_date<=? AND expiry_date>=? ORDER BY title",(tenant,d,d)).fetchall()
    return [dict(r) for r in rows]
