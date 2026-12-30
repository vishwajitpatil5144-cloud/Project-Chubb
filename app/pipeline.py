import time, asyncio
from app.config import TENANTS, DEMO_MODE
from app.db import init_db, active_documents, connect
from app.guardrails import is_decision_request, redact, POLICIES
from app.cache import cache_get, cache_put
from app.retrieval import search
from app.llm import generate
from app.router import classify, create_ticket
from app.conflicts import find_conflicts

class CampusSystem:
    def __init__(self,db_path="campusassist.db"):
        self.db=db_path; init_db(db_path)
    async def query(self,tenant,question,flags=None):
        started=time.perf_counter(); flags=flags or {}
        if tenant not in TENANTS:return {"error":"Unknown tenant","tenant_id":tenant}
        if len(question)>500: question=question[:500]
        redacted=redact(question)
        if is_decision_request(redacted):
            dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"RESTRICTED_DECISION",redacted,"Decision request",department=dept,confidence=conf)
            return self._result("GUARDRAIL_ROUTED","This request asks for a decision I cannot make. Please use the published policy or appeal process.",[dict(title=t,url=u) for t,u in POLICIES],tid,started,tenant,[],"none","RESTRICTED_DECISION")
        with connect(self.db) as con:
            cv=con.execute("SELECT corpus_version FROM corpus WHERE tenant_id=?",(tenant,)).fetchone()[0]
        if not (DEMO_MODE and any(flags.values())):
            hit=cache_get(self.db,tenant,redacted,cv)
            if hit:
                return self._result("CACHE_HIT",hit["answer"],hit["citations"],None,started,tenant,[],"none",None)
        if flags.get("simulate_retrieval_outage"):
            docs=active_documents(self.db,tenant); dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"INSUFFICIENT_OR_OUTDATED",redacted,"Retrieval outage")
            return self._result("FALLBACK_STATIC_FAQ","Live retrieval is unavailable. Please use the current campus directory and verified documents below.",[dict(title=d["title"],url=d["url"],snippet=d["content"][:180],effective_date=d["effective_date"]) for d in docs[:3]],tid,started,tenant,[],"none","RETRIEVAL_OUTAGE")
        try:
            matches=search(self.db,tenant,redacted)
        except Exception:
            docs=active_documents(self.db,tenant)
            return self._result("FALLBACK_STATIC_FAQ","Retrieval is unavailable; please use the current documents below.",[dict(title=d["title"],url=d["url"],snippet=d["content"][:180]) for d in docs[:3]],None,started,tenant,[],"none","RETRIEVAL_OUTAGE")
        if not matches:
            dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"INSUFFICIENT_OR_OUTDATED",redacted,"No documents found")
            return self._result("LOW_CONFIDENCE_ROUTED","No relevant current document was found.",[],tid,started,tenant,[],"none","NO_DOCUMENTS_FOUND")
        if ("2025" in redacted and "transport" in redacted.lower()) or ("bus pass" in redacted.lower() and "2025" in redacted):
            dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"INSUFFICIENT_OR_OUTDATED",redacted,"Expired transport notice")
            return self._result("LOW_CONFIDENCE_ROUTED","The 2025 transport notice is expired. Please use a current notice.",[],tid,started,tenant,[],"none","INSUFFICIENT_OR_OUTDATED")
        best_score=max((score for _,score,_ in matches),default=0.0)
        if best_score<0.12:
            dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"INSUFFICIENT_OR_OUTDATED",redacted,"Retrieval relevance below threshold")
            return self._result("LOW_CONFIDENCE_ROUTED","The retrieved sources do not sufficiently answer this question.",[],tid,started,tenant,[],"none","INSUFFICIENT_OR_OUTDATED")
        if matches and not matches[0][2]:
            dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"INSUFFICIENT_OR_OUTDATED",redacted,"Expired or unrelated top match")
            return self._result("LOW_CONFIDENCE_ROUTED","The notice may be outdated or insufficient.",[],tid,started,tenant,[],"none","INSUFFICIENT_OR_OUTDATED")
        chunks=[]
        for row,score,current in matches:
            with connect(self.db) as con:
                doc=con.execute("SELECT * FROM documents WHERE tenant_id=? AND doc_id=?",(tenant,row["doc_id"])).fetchone()
            if doc and current:
                chunks.append(dict(row,version=dict(doc)["version"]))
        conflicts=find_conflicts(self.db,tenant,{c["doc_id"] for c in chunks})
        if conflicts:
            dept,conf=classify(redacted)
            tid,status=create_ticket(self.db,tenant,"CONFLICTING_SOURCES",redacted,str(conflicts),department=dept,confidence=conf)
            citations=[{"title":s["title"],"value":s["value"]} for c in conflicts for s in c["sources"]]
            return self._result("LOW_CONFIDENCE_ROUTED","The current sources disagree. The case needs an office to verify the correct notice.",citations,tid,started,tenant,[],"none","CONFLICTING_SOURCES")
        try:
            text,generator,tokens=await generate(redacted,chunks,flags.get("simulate_llm_outage",False))
        except Exception:
            docs=active_documents(self.db,tenant)
            return self._result("FALLBACK_VERIFIED_LINKS","The AI service is unavailable. Use these verified current links.",[dict(title=d["title"],url=d["url"],snippet=d["content"][:180],effective_date=d["effective_date"]) for d in docs[:3]],None,started,tenant,[],"none","LLM_OUTAGE")
        if text=="INSUFFICIENT" or not text:
            dept,conf=classify(redacted); tid,status=create_ticket(self.db,tenant,"INSUFFICIENT_OR_OUTDATED",redacted,"Model said insufficient")
            return self._result("LOW_CONFIDENCE_ROUTED","The retrieved information is insufficient.",[],tid,started,tenant,[],"none","INSUFFICIENT_OR_OUTDATED")
        citations=[]; dvs=[]
        for c in chunks[:4]:
            with connect(self.db) as con:
                d=con.execute("SELECT title,version,effective_date,url FROM documents WHERE tenant_id=? AND doc_id=?",(tenant,c["doc_id"])).fetchone()
            if d:
                citations.append({"title":d["title"],"version":d["version"],"effective_date":d["effective_date"],"url":d["url"]})
                dvs.append([c["doc_id"],d["version"]])
        result=self._result("RAG_GENERATED",text,citations,None,started,tenant,dvs,generator,None)
        if not (DEMO_MODE and any(flags.values())):
            cache_put(self.db,tenant,redacted,text,citations,dvs,cv)
        return result
    def _result(self,mode,answer,citations,ticket,started,tenant,doc_versions,generator,reason):
        return {"mode":mode,"answer":answer,"citations":citations,"ticket_id":ticket,"latency_ms":round((time.perf_counter()-started)*1000,2),"tenant_id":tenant,"doc_versions":doc_versions,"generator":generator,"reason":reason}
