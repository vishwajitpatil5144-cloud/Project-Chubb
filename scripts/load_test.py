import asyncio
import httpx
import time

async def main():
    lat=[]
    modes={}
    errors=0
    first_error=""
    semaphore=asyncio.Semaphore(100)
    start=time.perf_counter()
    async with httpx.AsyncClient(timeout=15,limits=httpx.Limits(max_connections=100,max_keepalive_connections=100)) as client:
        async def one(i):
            nonlocal errors,first_error
            async with semaphore:
                try:
                    query="What is tuition fee?" if i%4 else f"Course registration question {i}"
                    response=await client.post("http://127.0.0.1:8000/query",json={"tenant_id":"campus_iit_hyderabad","query":query})
                    data=response.json()
                    lat.append(data["latency_ms"])
                    mode=data["mode"]
                    modes[mode]=modes.get(mode,0)+1
                except Exception as exc:
                    errors+=1
                    if not first_error:
                        first_error=repr(exc)
        await asyncio.gather(*[one(i) for i in range(1000)])
    elapsed=time.perf_counter()-start
    lat.sort()
    result={"requests":1000,"throughput_rps":round(1000/elapsed,2),"p50_ms":lat[len(lat)//2] if lat else None,"p95_ms":lat[int(len(lat)*.95)-1] if lat else None,"errors":errors,"modes":modes}
    if first_error:
        result["first_error"]=first_error
    print(result)

if __name__=="__main__":
    asyncio.run(main())
