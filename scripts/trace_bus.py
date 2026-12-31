import asyncio
import httpx
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.document_gateway import find_published_sheet,validate_url

async def main():
    url="https://www.iith.ac.in/bus_schedule/"
    async with httpx.AsyncClient(follow_redirects=True,timeout=8) as client:
        response=await client.get(url)
        print("initial",response.status_code,response.url,response.history)
        sheet=find_published_sheet(response.text)
        print("sheet",sheet)
        validate_url(sheet)
        csv_url=sheet.split("/pubhtml",1)[0]+"/pub?output=csv"
        print("csv",csv_url)
        validate_url(csv_url)
        csv_response=await client.get(csv_url)
        print("csv-result",csv_response.status_code,csv_response.url,csv_response.headers.get("content-type"),len(csv_response.text))

if __name__=="__main__":
    asyncio.run(main())
