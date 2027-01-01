import json
import re
import numpy as np
import threading
from rank_bm25 import BM25Okapi
from app.db import connect, active_documents
from app.embeddings import encode
from app.config import RETRIEVAL_THRESHOLD

_index_cache={}
_search_locks={}
_search_locks_lock=threading.Lock()
_search_results={}


def cosine_similarity(a,b):
    return float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-12))


def _get_index(db_path,tenant):
    with connect(db_path) as con:
        corpus_row=con.execute("SELECT corpus_version FROM corpus WHERE tenant_id=?",(tenant,)).fetchone()
        corpus_version=corpus_row[0] if corpus_row else 0
        rows=con.execute("SELECT * FROM chunks WHERE tenant_id=?",(tenant,)).fetchall()
    active={d["doc_id"] for d in active_documents(db_path,tenant)}
    rows=[dict(r) for r in rows if r["doc_id"] in active]
    key=(db_path,tenant,corpus_version)
    cached=_index_cache.get(key)
    if cached:
        return key,rows,cached
    corpus=[re.findall(r"[a-z0-9]+",r["content"].lower()) for r in rows]
    bm25=BM25Okapi(corpus) if corpus else None
    with connect(db_path) as con:
        embeddings={r["chunk_id"]:json.loads(r["embedding"]) for r in con.execute("SELECT chunk_id,embedding FROM chunk_embeddings WHERE tenant_id=?",(tenant,)).fetchall()}
    missing=[r for r in rows if r["chunk_id"] not in embeddings]
    if missing:
        vectors=encode([r["content"] for r in missing])
        with connect(db_path) as con:
            for row,vector in zip(missing,vectors):
                embeddings[row["chunk_id"]]=vector.tolist()
                con.execute("INSERT OR REPLACE INTO chunk_embeddings(tenant_id,chunk_id,embedding) VALUES(?,?,?)",(tenant,row["chunk_id"],json.dumps(vector.tolist())))
    index={"bm25":bm25,"embeddings":embeddings}
    _index_cache[key]=(index)
    return key,rows,index

def search(db_path,tenant,query,limit=8):
    key,rows,index=_get_index(db_path,tenant)
    if not rows:
        return []
    norm=re.sub(r"[^a-z0-9]+"," ",query.lower()).strip()
    search_key=(key,norm)
    with _search_locks_lock:
        query_lock=_search_locks.setdefault(search_key,threading.Lock())
    with query_lock:
        cached=_search_results.get(search_key)
        if cached is not None:
            return cached
        query_vector=encode([query])[0]
        bm25=index["bm25"]
        bm_scores=bm25.get_scores(re.findall(r"[a-z0-9]+",query.lower())) if bm25 else []
        embeddings=index["embeddings"]
        vector_scores=[]
        bm25_scores=[]
        for i,row in enumerate(rows):
            vector=embeddings.get(row["chunk_id"])
            cosine=cosine_similarity(query_vector,np.asarray(vector,dtype=np.float32)) if vector else 0.0
            vector_scores.append((i,cosine))
            bm25_scores.append((i,float(bm_scores[i]) if i<len(bm_scores) else 0.0))
        vector_ranked=sorted(vector_scores,key=lambda item:item[1],reverse=True)
        bm_ranked=sorted(bm25_scores,key=lambda item:item[1],reverse=True)
        rrf={}
        for rank,(i,_score) in enumerate(vector_ranked,start=1):
            rrf[i]=rrf.get(i,0.0)+1.0/(60+rank)
        for rank,(i,_score) in enumerate(bm_ranked,start=1):
            rrf[i]=rrf.get(i,0.0)+1.0/(60+rank)
        ranked=sorted(rrf,key=lambda i:rrf[i],reverse=True)
        top_doc_ids=[]
        for i in ranked[:limit]:
            doc_id=rows[i]["doc_id"]
            if doc_id not in top_doc_ids:
                top_doc_ids.append(doc_id)
        forced=set()
        for i,row in enumerate(rows):
            if row["doc_id"] in top_doc_ids and row["chunk_id"].endswith(":0"):
                forced.add(i)
                if i in ranked:
                    ranked.remove(i)
                ranked.insert(0,i)
        ranked=ranked[:limit]
        results=[]
        cosine_by={i:s for i,s in vector_scores}
        bm_by={i:s for i,s in bm25_scores}
        for i in ranked:
            cosine=cosine_by[i]
            bm_score=bm_by[i]
            if (i in forced and bm_score>0) or (cosine>=RETRIEVAL_THRESHOLD and bm_score>0) or cosine>=0.45:
                results.append((rows[i],cosine,True))
        _search_results[search_key]=results
        return results
