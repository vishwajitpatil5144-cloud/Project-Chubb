import asyncio, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.db import init_db
from app.ingestion import upsert_document
from app.pipeline import CampusSystem
from app.retrieval import search

async def main():
    db=tempfile.mktemp(suffix='.db')
    init_db(db)
    upsert_document(db,{"tenant_id":"campus_iit_hyderabad","doc_id":"iith-hostel","title":"IITH Hostel Rules","department":"Hostel Office","url":"https://iith.ac.in/hostel","content":"Hostel accommodation is required for students. Visitors must enter the visitors' book.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit-hyderabad-admin","status":"ACTIVE","facts":{}})
    print(search(db,'campus_iit_hyderabad','What is hostel accommodation rule'))
    print(await CampusSystem(db).query('campus_iit_hyderabad','What is hostel accommodation rule'))

asyncio.run(main())
