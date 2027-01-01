import sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from seed_data import seed
from app.db import connect

db=tempfile.mktemp(suffix=".db")
seed(db)
with connect(db) as con:
    rows=con.execute("SELECT doc_id,chunk_id,title FROM chunks WHERE tenant_id=? ORDER BY doc_id",("campus_iit_hyderabad",)).fetchall()
print(sorted(set(r["doc_id"] for r in rows)))
print([r["doc_id"] for r in rows if "fee" in r["title"].lower()])
