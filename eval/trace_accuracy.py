import asyncio,json,tempfile,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

from app.pipeline import CampusSystem
from app.retrieval_hybrid import search
from seed_data import seed

async def main():
    db=tempfile.NamedTemporaryFile(suffix=".db",delete=False).name
    seed(db)
    system=CampusSystem(db)
    for line in open("eval/eval_set_v2.jsonl",encoding="utf-8"):
        row=json.loads(line)
        matches=search(db,row["tenant"],row["query"])
        result=await system.query(row["tenant"],row["query"])
        print(row["id"])
        print("  matches",[(m[0]["title"],round(m[1],3),m[2]) for m in matches])
        print("  mode",result["mode"])

asyncio.run(main())
