import streamlit as st
import httpx
import os

API="http://127.0.0.1:8000"
st.set_page_config(page_title="CampusAssist",layout="wide")
st.sidebar.title("CampusAssist")
tenant=st.sidebar.selectbox("Campus",["campus_iit_hyderabad","campus_north"],format_func=lambda value:"IIT Hyderabad" if value=="campus_iit_hyderabad" else "Fictional North Campus")
llm=st.sidebar.toggle("Simulate LLM outage",False)
retrieval=st.sidebar.toggle("Simulate retrieval outage",False)
routing=st.sidebar.toggle("Simulate routing failure",False)

if tenant=="campus_iit_hyderabad":
    token=os.getenv("ADMIN_TOKEN_CAMPUS_IIT_HYDERABAD","iit-hyderabad-demo-admin")
else:
    token=os.getenv("ADMIN_TOKEN_CAMPUS_NORTH","north-demo-admin")
QUICK_QUESTIONS=[
    "How do I apply for an IITH scholarship?",
    "What is the IITH bus schedule?",
    "What are the IITH hostel rules?",
    "Where is the IITH Academic Office?",
    "What documents are needed for a certificate?",
]

def queue_quick(label):
    # Callbacks run before widgets, so the text box may take this value.
    st.session_state.question=label
    st.session_state.pending_submit=True

def queue_typed():
    st.session_state.pending_submit=True

if st.sidebar.button("Live metrics"):
    r=httpx.get(f"{API}/metrics/{tenant}",headers={"X-Admin-Token":token},timeout=5)
    st.sidebar.json(r.json())

st.title("IIT Hyderabad CampusAssist" if tenant=="campus_iit_hyderabad" else "Fictional North Campus CampusAssist")
tab_student,tab_admin,tab_queue,tab_load=st.tabs(["Student Helpdesk","Admin","Queue & Audit","Load Simulator"])
with tab_student:
    st.subheader("Student Helpdesk")
    q=st.text_input("Ask a campus question",key="question")
    st.button("Ask",on_click=queue_typed)
    for label in QUICK_QUESTIONS:
        st.button(label,on_click=queue_quick,args=(label,))
    if st.session_state.pop("pending_submit",False) and q:
        r=httpx.post(f"{API}/query",json={"tenant_id":tenant,"query":q,"simulate_llm_outage":llm,"simulate_retrieval_outage":retrieval,"simulate_routing_failure":routing},timeout=10)
        data=r.json()
        mode=data["mode"]
        badge={"RAG_GENERATED":"🟢 GROUNDED","CACHE_HIT":"🟦 CACHED","extractive":"🟡 EXTRACTIVE","FALLBACK_VERIFIED_LINKS":"🟠 VERIFIED LINKS","LOW_CONFIDENCE_ROUTED":"🔴 ROUTED","GUARDRAIL_ROUTED":"🟣 SAFETY"}.get(mode,"⚪ "+mode)
        st.markdown(f"**{badge}**")
        st.write(data["answer"])
        st.caption(f"{data['latency_ms']} ms · {data['generator']} · Tenant: {data['tenant_id']}")
        if data.get("ticket_id"):
            status_r=httpx.get(f"{API}/tickets/{tenant}/{data['ticket_id']}",timeout=5)
            ticket_status=status_r.json().get("status","UNKNOWN") if status_r.status_code==200 else "UNKNOWN"
            st.warning(f"Ticket {data['ticket_id']}: {ticket_status}")
        for c in data.get("citations",[]):
            if isinstance(c,dict):
                title=c.get("title","Policy")
                url=c.get("url")
                version=c.get("version")
                effective=c.get("effective_date")
                meta=" · ".join(x for x in [f"v{version}" if version else None,effective] if x)
                if url:
                    st.markdown(f"[**{title}**]({url})" + (f" — {meta}" if meta else ""))
                else:
                    st.markdown(f"**{title}**" + (f" — {meta}" if meta else ""))
with tab_admin:
    st.subheader("Document Gateway")
    col_reset,col_metrics=st.columns(2)
    with col_reset:
        if st.button("Reset demo data"):
            response=httpx.post(f"{API}/admin/{tenant}/reset-demo",headers={"X-Admin-Token":token},timeout=10)
            st.success(response.json().get("status","reset") if response.status_code==200 else response.text)
    with st.form("upload_source"):
        title=st.text_input("Document title")
        department=st.selectbox("Department",["Finance & Accounts","Hostel Office","Academic Affairs","Examinations & Registrar","Scholarships & Aid","Transport & Campus Services","General Triage"])
        effective=st.text_input("Effective date","2026-12-30")
        expiry=st.text_input("Expiry date","2027-12-31")
        upload=st.file_uploader("PDF, DOCX, TXT or HTML",type=["pdf","docx","txt","html","htm"])
        submitted=st.form_submit_button("Import as DRAFT")
    if submitted:
        if not title or not upload:
            st.error("Title and a source file are required")
        else:
            files={"file":(upload.name,upload.getvalue(),upload.type)}
            data={"tenant_id":tenant,"title":title,"department":department,"effective_date":effective,"expiry_date":expiry}
            response=httpx.post(f"{API}/documents/upload",data=data,files=files,headers={"X-Admin-Token":token},timeout=30)
            if response.status_code==200:
                st.success("Imported as DRAFT")
                st.json(response.json())
            else:
                st.error(response.text)
    with st.form("import_url"):
        url=st.text_input("Approved HTTPS URL")
        url_title=st.text_input("Source title (optional)")
        import_submitted=st.form_submit_button("Import website as DRAFT")
    if import_submitted:
        payload={"tenant_id":tenant,"url":url,"title":url_title or None,"department":"General Triage","effective_date":"2026-12-30","expiry_date":"2027-12-31"}
        response=httpx.post(f"{API}/documents/import-url",json=payload,headers={"X-Admin-Token":token},timeout=15)
        if response.status_code==200:
            st.success("Website imported as DRAFT")
            st.json(response.json())
        else:
            st.error(response.text)
    response=httpx.get(f"{API}/documents/{tenant}/sources",headers={"X-Admin-Token":token},timeout=5)
    if response.status_code==200:
        sources=response.json()
        st.dataframe(sources,use_container_width=True)
        if sources:
            doc_id=st.selectbox("Draft document to publish",[s["doc_id"] for s in sources])
            if st.button("Publish selected DRAFT"):
                published=httpx.post(f"{API}/documents/{tenant}/{doc_id}/publish",headers={"X-Admin-Token":token},timeout=10)
                st.write(published.json() if published.status_code==200 else published.text)
with tab_queue:
    st.subheader("Queue and Audit")
    tickets=httpx.get(f"{API}/tickets/{tenant}",headers={"X-Admin-Token":token},timeout=5)
    audits=httpx.get(f"{API}/audit-logs/{tenant}",headers={"X-Admin-Token":token},timeout=5)
    st.dataframe(tickets.json() if tickets.status_code==200 else [],use_container_width=True)
    st.subheader("Audit log")
    st.dataframe(audits.json() if audits.status_code==200 else [],use_container_width=True)
with tab_load:
    st.subheader("Load Simulator")
    st.caption("Run scripts/load_test.py for the 1,000-request, 100-concurrency load test.")
st.caption("Unofficial student prototype. Not endorsed by IIT Hyderabad.")
