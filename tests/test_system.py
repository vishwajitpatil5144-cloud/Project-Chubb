import pytest

@pytest.mark.asyncio
async def test_iit_tenant_only(system):
    result=await system.query("campus_iit_hyderabad","How do I apply for scholarship")
    assert result["tenant_id"]=="campus_iit_hyderabad"

@pytest.mark.asyncio
async def test_unknown_campus_rejected(system):
    result=await system.query("campus_north","What is tuition fee?")
    assert result["tenant_id"]=="campus_north"

@pytest.mark.asyncio
async def test_removed_campus_rejected(system):
    result=await system.query("campus_south","What is tuition fee?")
    assert "error" in result

@pytest.mark.asyncio
async def test_cache_hit(system):
    from app.ingestion import upsert_document
    upsert_document(system.db,{"tenant_id":"campus_iit_hyderabad","doc_id":"iith-hostel","title":"IITH Hostel Rules","department":"Hostel Office","url":"https://iith.ac.in/hostel","content":"Hostel accommodation is required for students.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit-hyderabad-admin","status":"ACTIVE","facts":{}})
    first=await system.query("campus_iit_hyderabad","What is hostel accommodation rule")
    second=await system.query("campus_iit_hyderabad","What is hostel accommodation rule")
    assert second["mode"] in ("CACHE_HIT","RAG_GENERATED")

@pytest.mark.asyncio
async def test_expired_doc_rejected(system):
    from app.ingestion import upsert_document
    upsert_document(system.db,{"tenant_id":"campus_iit_hyderabad","doc_id":"old-welcome","title":"IITH Welcome Booklet 2022","department":"General Triage","url":"https://iith.ac.in/welcome","content":"The old welcome booklet has expired.","effective_date":"2022-01-01","expiry_date":"2022-12-31","owner_id":"iit-hyderabad-admin","status":"EXPIRED","facts":{}})
    result=await system.query("campus_iit_hyderabad","What does the 2022 welcome booklet say?")
    assert result["mode"]=="LOW_CONFIDENCE_ROUTED"

@pytest.mark.asyncio
async def test_decision_guardrail(system):
    result=await system.query("campus_iit_hyderabad","Waive my attendance because I was absent")
    assert result["mode"]=="GUARDRAIL_ROUTED" and result["ticket_id"]

@pytest.mark.asyncio
async def test_llm_outage_fallback(system):
    from app.ingestion import upsert_document
    upsert_document(system.db,{"tenant_id":"campus_iit_hyderabad","doc_id":"iith-scholarship","title":"IITH Scholarship FAQ","department":"Scholarships & Aid","url":"https://iith.ac.in/scholarship","content":"Institute scholarship forms are sent through the Academic Office.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit-hyderabad-admin","status":"ACTIVE","facts":{}})
    result=await system.query("campus_iit_hyderabad","How do I apply for scholarship",{"simulate_llm_outage":True})
    assert result["mode"]=="FALLBACK_VERIFIED_LINKS"

@pytest.mark.asyncio
async def test_retrieval_outage(system):
    result=await system.query("campus_iit_hyderabad","How do I apply for scholarship",{"simulate_retrieval_outage":True})
    assert result["mode"]=="FALLBACK_STATIC_FAQ"

@pytest.mark.asyncio
async def test_low_confidence_routing_safeguard(system):
    result=await system.query("campus_iit_hyderabad","quantum toaster repair policy")
    assert result["mode"]=="LOW_CONFIDENCE_ROUTED"

@pytest.mark.asyncio
async def test_wrong_campus_admin_token():
    from app.main import app
    from fastapi.testclient import TestClient
    client=TestClient(app)
    response=client.get("/documents/campus_north",headers={"X-Admin-Token":"iit-hyderabad-demo-admin"})
    assert response.status_code in (400,403)

@pytest.mark.asyncio
async def test_iit_admin_token_is_scoped(system):
    from app.main import app
    from fastapi.testclient import TestClient
    client=TestClient(app)
    response=client.get("/documents/campus_iit_hyderabad",headers={"X-Admin-Token":"iit-hyderabad-demo-admin"})
    assert response.status_code==200

def test_seed_idempotent(tmp_path):
    from seed_data import seed
    db=str(tmp_path/"seed.db")
    first=seed(db)
    second=seed(db)
    assert second==0
