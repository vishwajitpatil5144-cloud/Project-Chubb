import pytest
from fastapi.testclient import TestClient

from app.document_gateway import validate_url
from app.guardrails import is_decision_request, redact
from app.main import app
from app.router import classify, worker_once, create_ticket


def test_informational_eligibility_is_not_a_decision():
    assert not is_decision_request("What are the eligibility criteria for a scholarship?")
    assert is_decision_request("Am I allowed to get a fee waiver?")


def test_roll_number_redaction():
    assert "[ROLL]" in redact("My roll number is CS23BTECH11001")


def test_google_sites_path_restricted():
    validate_url("https://sites.google.com/iith.ac.in/hcu/rules-regulations")
    with pytest.raises(ValueError):
        validate_url("https://sites.google.com/view/unrelated")


def test_routing_below_confidence_goes_general_triage():
    department,confidence=classify("quantum toaster repair policy")
    assert department=="General Triage"
    assert confidence<0.75


def test_chaos_ticket_reaches_dlq(tmp_path):
    from app.db import init_db
    db=str(tmp_path/"tickets.db")
    init_db(db)
    ticket,status=create_ticket(db,"campus_iit_hyderabad","INSUFFICIENT_OR_OUTDATED","unknown",chaos=True)
    for _ in range(4):
        worker_once(db)
    from app.db import connect
    with connect(db) as con:
        row=con.execute("SELECT status,dlq_reason FROM tickets WHERE ticket_id=?",(ticket,)).fetchone()
    assert row["status"]=="DLQ"


def test_upsert_requires_pydantic_fields():
    client=TestClient(app)
    response=client.post("/documents/upsert",json={"tenant_id":"campus_iit_hyderabad","title":"missing fields"},headers={"X-Admin-Token":"iit-hyderabad-demo-admin"})
    assert response.status_code==422
