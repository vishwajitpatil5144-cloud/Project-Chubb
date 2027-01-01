import json
import re
import numpy as np
from rank_bm25 import BM25Okapi
from app.db import connect, active_documents
from app.embeddings import encode
from app.config import RETRIEVAL_THRESHOLD


def cosine_similarity(a,b):
    return float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-12))


def search(db_path,tenant,query,limit=8):
    qtokens=set(re.findall(r"[a-z0-9]+",query.lower()))
    with connect(db_path) as con:
        rows=con.execute("SELECT * FROM chunks WHERE tenant_id=?",(tenant,)).fetchall()
    active={d["doc_id"] for d in active_documents(db_path,tenant)}
    rows=[r for r in rows if r["doc_id"] in active]
    if not rows:
        return []

    query_vector=encode([query])[0]
    corpus=[re.findall(r"[a-z0-9]+",r["content"].lower()) for r in rows]
    bm25=BM25Okapi(corpus)
    bm_scores=bm25.get_scores(re.findall(r"[a-z0-9]+",query.lower()))

    with connect(db_path) as con:
        embeddings={r["chunk_id"]:json.loads(r["embedding"]) for r in con.execute("SELECT chunk_id,embedding FROM chunk_embeddings WHERE tenant_id=?",(tenant,)).fetchall()}
    missing=[row for row in rows if row["chunk_id"] not in embeddings]
    if missing:
        vectors=encode([row["content"] for row in missing])
        with connect(db_path) as con:
            for row,vector in zip(missing,vectors):
                embeddings[row["chunk_id"]]=vector.tolist()
                con.execute("INSERT OR REPLACE INTO chunk_embeddings(tenant_id,chunk_id,embedding) VALUES(?,?,?)",(tenant,row["chunk_id"],json.dumps(vector.tolist())))

    vector_scores=[]
    bm25_scores=[]
    for index,row in enumerate(rows):
        vector=embeddings.get(row["chunk_id"])
        cosine=cosine_similarity(query_vector,np.asarray(vector,dtype=np.float32)) if vector else 0.0
        vector_scores.append((index,cosine))
        bm25_scores.append((index,float(bm_scores[index])))

    vector_ranked=sorted(vector_scores,key=lambda item:item[1],reverse=True)
    bm_ranked=sorted(bm25_scores,key=lambda item:item[1],reverse=True)
    rrf={}
    for rank,(index,_score) in enumerate(vector_ranked,start=1):
        rrf[index]=rrf.get(index,0.0)+1.0/(60+rank)
    for rank,(index,_score) in enumerate(bm_ranked,start=1):
        rrf[index]=rrf.get(index,0.0)+1.0/(60+rank)

    ranked=sorted(rrf,key=lambda index:rrf[index],reverse=True)
    top_doc_ids=[]
    for index in ranked[:limit]:
        doc_id=rows[index]["doc_id"]
        if doc_id not in top_doc_ids:
            top_doc_ids.append(doc_id)
    forced_chunk_indices=set()
    for index,row in enumerate(rows):
        if row["doc_id"] in top_doc_ids and row["chunk_id"].endswith(":0"):
            forced_chunk_indices.add(index)
            if index in ranked:
                ranked.remove(index)
            ranked.insert(0,index)
    ranked=ranked[:limit]
    cosine_by_index={index:score for index,score in vector_scores}
    bm_by_index={index:score for index,score in bm25_scores}
    results=[]
    for index in ranked:
        cosine=cosine_by_index[index]
        bm_score=bm_by_index[index]
        if (index in forced_chunk_indices and cosine>=RETRIEVAL_THRESHOLD) or (cosine>=RETRIEVAL_THRESHOLD and bm_score>0) or cosine>=0.45:
            results.append((dict(rows[index]),cosine,True))

    return results
