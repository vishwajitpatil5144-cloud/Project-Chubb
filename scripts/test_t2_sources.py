import asyncio
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from app.document_gateway import fetch_url

URLS=[
    "https://iith.ac.in/academics/",
    "https://www.iith.ac.in/bus_schedule/",
    "https://iith.ac.in/academics/assets/files/fee/2027/Fee_Structure_Jan-Jun_2027_Semester_v2.pdf",
]

async def main():
    for url in URLS:
        try:
            result=await fetch_url(url)
            print(url, "chars",len(result["text"]), "title",result["title"])
            print(result["text"][:220].replace("\n"," "))
        except Exception as exc:
            print(url,type(exc).__name__,str(exc))

if __name__=="__main__":
    asyncio.run(main())
