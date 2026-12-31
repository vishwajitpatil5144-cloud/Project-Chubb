import asyncio
import traceback
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.document_gateway import fetch_url

async def main():
    try:
        result=await fetch_url("https://www.iith.ac.in/bus_schedule/")
        print(len(result["text"]),result["text"][:100])
    except Exception:
        traceback.print_exc()

if __name__=="__main__":
    asyncio.run(main())
