import asyncio,tempfile,sys,os
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ["GEMINI_API_KEY"]=""
from seed_data import seed
from app.pipeline import CampusSystem

async def main():
    db=tempfile.NamedTemporaryFile(suffix=".db",delete=False).name
    seed(db)
    system=CampusSystem(db)
    for query in ["What is the IITH bus schedule?","Fees for a student enrolled in 2025, Jan-Apr 2027?"]:
        print(await system.query("campus_iit_hyderabad",query))

asyncio.run(main())
