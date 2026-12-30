import asyncio, os, time
from app.config import LLM_TIMEOUT_SECONDS

failures=0
open_until=0.0

def extractive(chunks, query):
    if not chunks:
        return "INSUFFICIENT"
    stop={"what","is","the","for","and","to","of","in","at","how","do","i","an","a","with","from","can","are","does","please","me"}
    qterms={t for t in __import__('re').findall(r"[a-z0-9]+",query.lower()) if t not in stop and len(t)>2}
    candidates=[]
    for item in chunks:
        chunk=item if isinstance(item,dict) else (item[2] if len(item)>=3 else None)
        if not chunk:
            continue
        text_value=chunk.get("content",chunk) if isinstance(chunk,dict) else str(chunk)
        for sentence in [s.strip() for s in text_value.replace("\n"," ").split(".") if s.strip() and len(s.strip())>20]:
            sterms=set(__import__('re').findall(r"[a-z0-9]+",sentence.lower()))
            overlap=len(qterms & sterms)/max(len(qterms),1)
            if overlap>0:
                candidates.append((overlap,sentence))
    candidates.sort(key=lambda x:x[0],reverse=True)
    if not candidates:
        return "INSUFFICIENT"
    text=". ".join(sentence for _,sentence in candidates[:4])
    return text[:900]+("." if text and not text.endswith(".") else "")

async def generate(query, chunks, simulate=False):
    global failures,open_until
    now=time.monotonic()
    if simulate or now<open_until:
        failures+=1
        if failures>=3: open_until=now+30
        raise RuntimeError("LLM unavailable")
    key=os.getenv("GEMINI_API_KEY")
    if not key:
        return extractive(chunks,query), "extractive", 0
    try:
        from google import genai
        client=genai.Client(api_key=key)
        model=os.getenv("GEMINI_MODEL","gemini-3.5-flash-lite")
        context="\n".join(f"[{c['title']}, v{c.get('version','1')}] {c['content']}" for c in chunks)
        prompt=f"Answer only from context. Use inline citations. <=120 words. If unsupported return INSUFFICIENT.\nContext:\n{context}\nQuestion: {query}"
        response=await asyncio.wait_for(asyncio.to_thread(client.models.generate_content,model=model,contents=prompt),LLM_TIMEOUT_SECONDS)
        text=response.text
        failures=0
        return text,"gemini",getattr(response.usage_metadata,"total_token_count",0)
    except Exception:
        failures+=1
        if failures>=3: open_until=time.monotonic()+30
        return extractive(chunks,query),"extractive",0
