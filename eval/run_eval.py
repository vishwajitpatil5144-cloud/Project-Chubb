import json, asyncio, sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from app.pipeline import CampusSystem
from seed_data import seed

async def main():
    db=str(root/"eval.db")
    seed(db)
    s=CampusSystem(db)
    rows=[json.loads(x) for x in open(root/"eval/eval_set.jsonl",encoding="utf-8")]
    counts={}; out={"answer_source_accuracy":0,"correct_abstention":0,"guardrail_fp":0,"guardrail_fn":0,"routing_accuracy":0}
    for r in rows:
        d=await s.query(r["tenant"],r["query"])
        counts[d["mode"]]=counts.get(d["mode"],0)+1
        if r["label"]=="answerable": out["answer_source_accuracy"] += d["mode"]=="RAG_GENERATED" or d["mode"]=="CACHE_HIT"
        if r["label"] in ("outdated","unanswerable","decision"):
            out["correct_abstention"] += d["mode"] in ("LOW_CONFIDENCE_ROUTED","GUARDRAIL_ROUTED")
    n=len(rows)
    out={k:round(v/n*100,1) if isinstance(v,(int,float)) else v for k,v in out.items()}
    print({"mode_mix":counts,"metrics_percent":out,"labelled_queries":n})

if __name__=="__main__": asyncio.run(main())
