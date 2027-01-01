import json
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.db import connect

root=Path(__file__).resolve().parents[1]
db=str(root/"campusassist.db")
for tenant,filename in (
    ("campus_iit_hyderabad","campus_iit_hyderabad.json"),
):
    with connect(db) as con:
        rows=con.execute("SELECT * FROM documents WHERE tenant_id=? ORDER BY doc_id",(tenant,)).fetchall()
    docs=[]
    for row in rows:
        doc=dict(row)
        doc.pop("facts",None)
        doc["tenant_id"]=tenant
        doc["facts"]={}
        docs.append(doc)
    (root/"seed_data"/filename).write_text(json.dumps(docs,indent=2,ensure_ascii=False),encoding="utf-8")
print("Exported IITH seed sources")
