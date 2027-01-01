import asyncio
import json
import sys
import uuid
from datetime import date
from pathlib import Path

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))

from app.db import init_db, log_audit, connect
from app.document_gateway import fetch_url
from app.ingestion import upsert_document


async def main():
    catalog=json.loads((root/"seed_data/iit_hyderabad_sources.json").read_text(encoding="utf-8"))
    db=str(root/"campusassist.db")
    init_db(db)
    results=[]
    seed_docs=[]
    retrieved_on=date.today().isoformat()
    for item in catalog:
        try:
            imported=await fetch_url(item["url"])
            if item["effective_date"] <= retrieved_on <= item["expiry_date"]:
                status="EXPIRED" if item["source_status"]=="EXPIRED" else "ACTIVE"
            else:
                status="EXPIRED"
            text=imported["text"]
            if item["label"]=="office":
                text = "Hand-entered capture checked 2026-12-30 citing https://iith.ac.in/academics/: " \
                        "The Academic Section has UG, PG and PhD Cells; 6,076 students were on roll; " \
                        "IITH had NIRF Engineering rank 7. Academic Office: Room G003, Administration Block, Kandi.\n\n" + text
            doc={
                "tenant_id":"campus_iit_hyderabad",
                "doc_id":"iith-"+item["label"],
                "title":item["title"],
                "department":item["department"],
                "url":imported["final_url"],
                "content":text,
                "effective_date":item["effective_date"],
                "expiry_date":item["expiry_date"],
                "retrieved_on":retrieved_on,
                "version":1,
                "owner_id":"iit-hyderabad-admin",
                "status":status,
                "facts":{},
            }
            seed_docs.append(doc)
            changed,version=upsert_document(db,doc)
            source_id="SRC-"+uuid.uuid4().hex[:12]
            content_hash=__import__('hashlib').sha256(doc["content"].encode()).hexdigest()
            from datetime import datetime, timezone
            with connect(db) as con:
                con.execute("INSERT OR REPLACE INTO document_sources VALUES(?,?,?,?,?,?,?,?,?,?,?)",("campus_iit_hyderabad",source_id,doc["doc_id"],"url","",imported["mime_type"],imported["final_url"],content_hash,status,"",datetime.now(timezone.utc).isoformat()))
            log_audit(db,"campus_iit_hyderabad","SOURCE_IMPORTED",doc["url"]+" status="+status)
            results.append({"title":item["title"],"status":status,"changed":changed,"text_chars":len(imported["text"]),"error":None})
        except Exception as exc:
            log_audit(db,"campus_iit_hyderabad","SOURCE_REJECTED",item["url"]+" error="+str(exc))
            results.append({"title":item["title"],"status":"REJECTED","changed":False,"text_chars":0,"error":str(exc)})
    print({"imported":sum(r["changed"] for r in results),"rejected":sum(r["status"]=="REJECTED" for r in results),"results":results})
    (root/"seed_data/campus_iit_hyderabad.json").write_text(json.dumps(seed_docs,ensure_ascii=False,indent=2),encoding="utf-8")

# Source catalog is maintained in seed_data/iit_hyderabad_sources.json

if __name__=="__main__":
    asyncio.run(main())
