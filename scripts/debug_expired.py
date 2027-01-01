import asyncio, os, tempfile, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ["GEMINI_API_KEY"]=""
from seed_data import seed
from app.ingestion import upsert_document
from app.pipeline import CampusSystem

async def main():
    db=tempfile.mktemp(suffix=".db")
    seed(db)
    upsert_document(db,{"tenant_id":"campus_iit_hyderabad","doc_id":"old-welcome","title":"IITH Welcome Booklet 2022","department":"General Triage","url":"https://iith.ac.in/welcome","content":"The old welcome booklet has expired.","effective_date":"2022-01-01","expiry_date":"2022-12-31","owner_id":"iit-hyderabad-admin","status":"EXPIRED","facts":{}})
    system=CampusSystem(db)
    from app.retrieval_hybrid import search
    print("matches",search(db,"campus_iit_hyderabad","What does the 2022 welcome booklet say?"))
    print(await system.query("campus_iit_hyderabad","What does the 2022 welcome booklet say?"))

if __name__=="__main__":
    asyncio.run(main())
