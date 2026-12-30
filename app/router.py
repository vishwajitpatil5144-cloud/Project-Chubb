import sqlite3, uuid
from datetime import datetime, timezone, timedelta
from app.db import connect

EXEMPLARS={
 "Finance & Accounts":["pay fees","fee receipt","payment deadline","tuition fee","bank details","payment status","refund","fee challan","finance office","account balance"],
 "Hostel Office":["room allotment","hostel mess","hostel application","warden","room change","hostel fee","accommodation","residence","hostel rules","vacancy"],
 "Academic Affairs":["course registration","add drop course","semester course","department adviser","academic calendar","programme change","credit limit","class registration","course withdrawal","academic office"],
 "Examinations & Registrar":["marksheet","grade appeal","examination","transcript","result correction","registrar","certificate","reissue marksheet","exam form","grade review"],
 "Scholarships & Aid":["scholarship documents","financial aid","bursary","fellowship","scholarship eligibility","aid application","sponsorship","grant","support fund","merit scholarship"],
 "Transport & Campus Services":["bus pass","campus shuttle","transport route","parking permit","bus fee","campus services","transport office","bus timing","route map","travel pass"],
 "General Triage":["campus information","general help","not sure department","other query","office details","contact support","student helpdesk","general enquiry","unknown issue","escalation"]
}

def classify(query):
    q=set(query.lower().split())
    best=("General Triage",0.0)
    for dept,examples in EXEMPLARS.items():
        overlap=max(len(q & set(e.split()))/max(len(set(e.split())),1) for e in examples)
        if overlap>best[1]: best=(dept,overlap)
    confidence=min(.99,.5+.5*best[1])
    if confidence<.75: return "General Triage",confidence
    return best[0],confidence

def create_ticket(db_path,tenant,reason,query,context_summary="",attached_docs="",department="General Triage",confidence=0.0):
    with connect(db_path) as con:
        existing=con.execute("SELECT ticket_id,status FROM tickets WHERE tenant_id=? AND query=? AND reason=? AND status!='DLQ'",(tenant,query,reason)).fetchone()
        if existing:return existing["ticket_id"],existing["status"]
        tid="T-"+uuid.uuid4().hex[:8].upper(); now=datetime.now(timezone.utc).isoformat()
        con.execute("INSERT INTO tickets VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",(tenant,tid,reason,query,context_summary,attached_docs,department,confidence,"QUEUED",0,None,now,now))
    return tid,"QUEUED"

def worker_once(db_path):
    now=datetime.now(timezone.utc)
    with connect(db_path) as con:
        con.execute("UPDATE tickets SET status='QUEUED' WHERE status='PROCESSING' AND datetime(updated_at)<=datetime('now','-10 minutes')")
        row=con.execute("SELECT * FROM tickets WHERE status='QUEUED' AND (next_attempt_at IS NULL OR next_attempt_at<=?) ORDER BY created_at LIMIT 1",(now.isoformat(),)).fetchone()
        if not row:return None
        con.execute("UPDATE tickets SET status='PROCESSING',updated_at=? WHERE tenant_id=? AND ticket_id=?",(now.isoformat(),row["tenant_id"],row["ticket_id"]))
        con.execute("UPDATE tickets SET status='ROUTED',retry_count=retry_count,updated_at=? WHERE tenant_id=? AND ticket_id=?",(now.isoformat(),row["tenant_id"],row["ticket_id"]))
    return row["ticket_id"]
