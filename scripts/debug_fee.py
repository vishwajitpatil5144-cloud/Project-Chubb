import asyncio
import os
import sys
import tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
os.environ["GEMINI_API_KEY"]=""
from seed_data import seed
from app.pipeline import CampusSystem

async def main():
    db=tempfile.mktemp(suffix=".db")
    seed(db)
    result=await CampusSystem(db).query("campus_iit_hyderabad","fees for 2025 student in jan-apr 2027")
    print(result["mode"],result["reason"],result["answer"][:400])

if __name__=="__main__":
    asyncio.run(main())
