import re
from rank_bm25 import BM25Okapi
from app.db import connect, active_documents

STOP={"what","is","the","for","and","to","of","in","at","how","do","i","an","a","with","from","can","are","does","apply","fee","fees","student","students","semester"}
CATEGORY_DOCS={
 "fee":("fees","fee","tuition","payment","semester"),
 "hostel":("hostel","accommodation","dining","room","warden"),
 "scholarship":("scholarship","aid","fund","fellowship","nsp"),
 "transport":("transport","bus","schedule","shuttle"),
 "certificate":("certificate","marksheet","transcript","document","registrar"),
 "registration":("registration","attendance","calendar","academic","course","handbook"),
 "forms":("forms","office","contact"),
}

def search(db_path, tenant, query, limit=4):
    q=query.lower()
    with connect(db_path) as con:
        rows=con.execute("SELECT * FROM chunks WHERE tenant_id=?",(tenant,)).fetchall()
    if not rows:
        return []
    active={d["doc_id"] for d in active_documents(db_path,tenant)}
    category=None
    for name,terms in CATEGORY_DOCS.items():
        if any(term in q for term in terms):
            category=name
            break
    if not category:
        return []

    allowed_categories={
        "fee":("iith-fee","fee","fees","tuition"),
        "hostel":("iith-hostel","hostel","accommodation"),
        "scholarship":("iith-scholarship","scholarship","aid"),
        "transport":("iith-transport","transport","bus"),
        "certificate":("iith-certificate","certificate","marksheet","registrar"),
        "registration":("iith-calendar","iith-academic","calendar","registration","attendance"),
        "forms":("iith-office","iith-forms","office","forms","contact"),
    }
    if category:
        hints=allowed_categories[category]
        rows=[r for r in rows if r["doc_id"] in active and (r["doc_id"] in hints or any(h in r["doc_id"] for h in hints) or any(h in r["title"].lower() for h in hints))]
    else:
        rows=[r for r in rows if r["doc_id"] in active]
    if not rows:
        return []

    qterms={t for t in re.findall(r"[a-z0-9]+",q) if t not in STOP and len(t)>2}
    corpus=[re.findall(r"[a-z0-9]+",r["content"].lower()) for r in rows]
    bm25=BM25Okapi(corpus)
    bm_scores=bm25.get_scores(re.findall(r"[a-z0-9]+",q))
    ranked=[]
    for row,bm in zip(rows,bm_scores):
        cterms={t for t in re.findall(r"[a-z0-9]+",row["content"].lower()) if t not in STOP and len(t)>2}
        overlap=len(qterms & cterms)/max(len(qterms),1)
        title_overlap=sum(term in row["title"].lower() for term in qterms)/max(len(qterms),1)
        score=min(1.0,overlap*0.65+title_overlap*0.35+float(bm)/100.0)
        ranked.append((dict(row),score,row["doc_id"] in active))
    ranked.sort(key=lambda x:x[1],reverse=True)
    ranked=ranked[:limit]
    if not ranked or ranked[0][1]<0.12:
        return []
    return ranked
