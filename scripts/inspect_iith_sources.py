import re
import httpx

urls=[
 "https://www.iith.ac.in/bus_schedule/",
 "https://iith.ac.in/academics/",
]
for url in urls:
    response=httpx.get(url,follow_redirects=True,timeout=20)
    print("URL",url,"STATUS",response.status_code,"LEN",len(response.text))
    sheets=sorted(set(re.findall(r"https://docs\.google\.com/[^\"< ]+",response.text)))
    print("SHEETS",sheets[:10])
    for term in ("6076","6,076","NIRF","students on roll","three verticals","UG","PG","PhD"):
        matches=re.findall(r".{0,80}"+re.escape(term)+r".{0,120}",response.text,re.I)
        if matches:
            print(term,matches[:3])
