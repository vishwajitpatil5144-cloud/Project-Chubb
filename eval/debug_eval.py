import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.pipeline import CampusSystem
from seed_data import seed


async def main():
    db = "eval-debug.db"
    seed(db)
    system = CampusSystem(db)
    for line in open("eval/eval_set_v2.jsonl", encoding="utf-8"):
        row = json.loads(line)
        result = await system.query(row["tenant"], row["query"])
        print(row["id"], row["label"], result["mode"], result["answer"][:120])


asyncio.run(main())
