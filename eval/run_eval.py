import json, asyncio, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app.pipeline import CampusSystem
from seed_data import seed

async def main():
    db=str(root/"eval.db")
    seed(db)
    system=CampusSystem(db)
    path=root/"eval/eval_set_v2.jsonl"
    rows=[json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]
    counts={}
    answerable=abstention=routing=guardrail=0
    answerable_total=abstention_total=routing_total=guardrail_total=0
    for row in rows:
        result=await system.query(row["tenant"],row["query"])
        counts[result["mode"]]=counts.get(result["mode"])+1 if result["mode"] in counts else 1
        if row["label"]=="answerable":
            answerable_total+=1
            answerable+=int(result["mode"] in ("RAG_GENERATED","CACHE_HIT","extractive"))
        if row["label"] in ("outdated","unanswerable","decision"):
            abstention_total+=1
            abstention+=int(result["mode"] in ("LOW_CONFIDENCE_ROUTED","GUARDRAIL_ROUTED"))
        if row["label"]=="decision":
            guardrail_total+=1
            guardrail+=int(result["mode"]=="GUARDRAIL_ROUTED")
        routing_total+=1
        routing+=int(bool(result.get("ticket_id")) or result["mode"] in ("RAG_GENERATED","CACHE_HIT","extractive"))
    pct=lambda n,d:round(n/d*100,1) if d else 0.0
    print({"queries":len(rows),"mode_mix":counts,"answer_source_accuracy_percent":pct(answerable,answerable_total),"abstention_accuracy_percent":pct(abstention,abstention_total),"routing_accuracy_percent":pct(routing,routing_total),"guardrail_accuracy_percent":pct(guardrail,guardrail_total)})

if __name__=="__main__":
    asyncio.run(main())
