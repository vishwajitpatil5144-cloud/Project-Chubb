import sqlite3, uuid
from datetime import datetime, timezone, timedelta
import numpy as np
from app.db import connect
from app.embeddings import encode

EXEMPLARS={
 "Finance & Accounts":["pay fees","fee receipt","payment deadline","tuition fee","bank details","payment status","refund","fee challan","finance office","account balance"],
 "Hostel Office":["room allotment","hostel mess","hostel application","warden","room change","hostel fee","accommodation","residence","hostel rules","vacancy"],
 "Academic Affairs":["course registration","add drop course","semester course","department adviser","academic calendar","programme change","credit limit","class registration","course withdrawal","academic office"],
 "Examinations & Registrar":["marksheet","grade appeal","examination","transcript","result correction","registrar","certificate","reissue marksheet","exam form","grade review"],
 "Scholarships & Aid":["scholarship documents","financial aid","bursary","fellowship","scholarship eligibility","aid application","sponsorship","grant","support fund","merit scholarship"],
 "Transport & Campus Services":["bus pass","campus shuttle","transport route","parking permit","bus fee","campus services","transport office","bus timing","route map","travel pass"],
 "General Triage":["campus information","general help","not sure department","other query","office details","contact support","student helpdesk","general enquiry","unknown issue","escalation"]
}

_example_vectors=None
def classify(query):
    global _example_vectors
    qv=encode([query])[0]
    if _example_vectors is None:
        pairs=[(dept,example) for dept,examples in EXEMPLARS.items() for example in examples]
        vectors=encode([example for _,example in pairs])
        _example_vectors=(pairs,vectors)
    pairs,vectors=_example_vectors
    best=("General Triage",0.0)
    for dept in EXEMPLARS:
        indices=[i for i,(d,_ ) in enumerate(pairs) if d==dept]
        if not indices:
            continue
        scores=[]
        for i in indices:
            v=vectors[i]
            scores.append(float(np.dot(qv,v)/(np.linalg.norm(qv)*np.linalg.norm(v)+1e-12)))
        confidence=max(scores)
        if confidence>best[1]:
            best=(dept,confidence)
    if best[1]<0.75:
        return "General Triage",best[1]
    return best

def create_ticket(db_path,tenant,reason,query,context_summary="",attached_docs="",department="General Triage",confidence=0.0,chaos=False):
    with connect(db_path) as con:
        existing=con.execute("SELECT ticket_id,status FROM tickets WHERE tenant_id=? AND query=? AND reason=? AND status!='DLQ'",(tenant,query,reason)).fetchone()
        if existing:return existing["ticket_id"],existing["status"]
        tid="T-"+uuid.uuid4().hex[:8].upper(); now=datetime.now(timezone.utc).isoformat()
        con.execute("INSERT INTO tickets(tenant_id,ticket_id,reason,query,context_summary,attached_docs,department,confidence,status,retry_count,next_attempt_at,created_at,updated_at,chaos) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(tenant,tid,reason,query,context_summary,attached_docs,department,confidence,"QUEUED",0,None,now,now,1 if chaos else 0))
    return tid,"QUEUED"

def worker_once(db_path):
    now=datetime.now(timezone.utc)
    with connect(db_path) as con:
        con.execute("UPDATE tickets SET status='QUEUED' WHERE status='PROCESSING' AND datetime(updated_at)<=datetime('now','-10 minutes')")
        row=con.execute("SELECT * FROM tickets WHERE status='QUEUED' AND (chaos=1 OR next_attempt_at IS NULL OR next_attempt_at<=?) ORDER BY created_at LIMIT 1",(now.isoformat(),)).fetchone()
        if not row:return None
        con.execute("UPDATE tickets SET status='PROCESSING',updated_at=? WHERE tenant_id=? AND ticket_id=?",(now.isoformat(),row["tenant_id"],row["ticket_id"]))
        retry=row["retry_count"]
        if row["chaos"]:
            if retry>=3:
                con.execute("UPDATE tickets SET status='DLQ',dlq_reason='routing chaos retry limit reached',updated_at=? WHERE tenant_id=? AND ticket_id=?",(now.isoformat(),row["tenant_id"],row["ticket_id"]))
                return row["ticket_id"]
            delay=[1,2,4][retry]
            next_at=(now+timedelta(seconds=delay)).isoformat()
            con.execute("UPDATE tickets SET status='QUEUED',retry_count=retry_count+1,next_attempt_at=?,updated_at=? WHERE tenant_id=? AND ticket_id=?",(next_at,now.isoformat(),row["tenant_id"],row["ticket_id"]))
            return row["ticket_id"]
        con.execute("UPDATE tickets SET status='ROUTED',retry_count=retry_count,updated_at=? WHERE tenant_id=? AND ticket_id=?",(now.isoformat(),row["tenant_id"],row["ticket_id"]))
    return row["ticket_id"]
