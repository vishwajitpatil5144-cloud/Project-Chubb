import httpx

questions = [
"Which three verticals does the Academic Section have?",
"How many students are enrolled in IITH?",
"What is the NIRF ranking of IITH?",
"Where is the acadamic office?",
"What is the IITH bus schedule?",
"Fees for a student enrolled in 2025, Jan-Apr 2027?",
"Am I eligible to waive my attendance shortage?",
"Who won the cricket match yesterday?",
]

with httpx.Client(timeout=60) as client:
    for question in questions:
        response = client.post("http://127.0.0.1:8000/query", json={"tenant_id":"campus_iit_hyderabad","query":question})
        data = response.json()
        print(data["mode"], data["answer"][:180].replace("\n", " "), bool(data.get("ticket_id")))
