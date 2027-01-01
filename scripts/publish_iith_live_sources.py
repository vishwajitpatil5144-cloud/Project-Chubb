import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))

from app.db import init_db, connect, log_audit
from app.ingestion import publish_document

DOC_IDS=[
    "iith-office",
    "iith-forms",
    "iith-certificates",
    "iith-hostel",
    "iith-scholarships",
    "iith-transport",
    "iith-fees-2027-jan-jun",
]

def main():
    db=str(root/"campusassist.db")
    init_db(db)
    results=[]
    for doc_id in DOC_IDS:
        changed,version,error=publish_document(db,"campus_iit_hyderabad",doc_id)
        if not error:
            with connect(db) as con:
                con.execute("UPDATE document_sources SET extraction_status='PUBLISHED' WHERE tenant_id=? AND doc_id=?",("campus_iit_hyderabad",doc_id))
            log_audit(db,"campus_iit_hyderabad","SOURCE_PUBLISHED",doc_id+" v"+str(version))
        results.append({"doc_id":doc_id,"changed":changed,"version":version,"error":error})
    print({"published":sum(r["changed"] for r in results),"results":results})

if __name__=="__main__":
    main()
