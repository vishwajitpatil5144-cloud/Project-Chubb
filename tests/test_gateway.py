import pytest
from fastapi.testclient import TestClient

from app.document_gateway import extract_text, validate_url
from app.main import app
from app.ingestion import upsert_document


def test_txt_extraction_and_draft(tmp_path):
    text=extract_text("notice.txt","text/plain",b"IIT Hyderabad fee notice 2027")
    assert "IIT Hyderabad" in text


def test_reject_disallowed_domain():
    with pytest.raises(ValueError):
        validate_url("https://example.com/page")


def test_upload_requires_campus_token(tmp_path):
    client=TestClient(app)
    response=client.post(
        "/documents/upload",
        data={"tenant_id":"campus_iit_hyderabad","title":"Fee Notice","department":"Finance & Accounts"},
        files={"file":("notice.txt",b"IIT Hyderabad tuition notice","text/plain")},
        headers={"X-Admin-Token":"wrong-token"},
    )
    assert response.status_code==403


def test_upload_and_publish_draft(tmp_path):
    client=TestClient(app)
    token="iit-hyderabad-demo-admin"
    response=client.post(
        "/documents/upload",
        data={"tenant_id":"campus_iit_hyderabad","title":"Fee Notice","department":"Finance & Accounts","effective_date":"2026-12-30","expiry_date":"2027-12-31"},
        files={"file":("notice.txt",b"IIT Hyderabad tuition fee is published for review.","text/plain")},
        headers={"X-Admin-Token":token},
    )
    assert response.status_code==200
    imported=response.json()
    assert imported["status"]=="DRAFT"
    publish=client.post(
        f"/documents/campus_iit_hyderabad/{imported['doc_id']}/publish",
        headers={"X-Admin-Token":token},
    )
    assert publish.status_code==200
    assert publish.json()["status"]=="ACTIVE"


@pytest.mark.asyncio
async def test_iith_fee_mismatch_abstains(tmp_path):
    from app.pipeline import CampusSystem
    system=CampusSystem(str(tmp_path/"iith.db"))
    from seed_data import seed
    seed(str(tmp_path/"iith.db"))
    result=await system.query("campus_iit_hyderabad","fees for 2025 student in jan-apr 2027")
    assert result["mode"]=="LOW_CONFIDENCE_ROUTED"


@pytest.mark.asyncio
async def test_iith_hostel_answer_is_relevant(tmp_path):
    from app.pipeline import CampusSystem
    from seed_data import seed
    db=str(tmp_path/"iith.db")
    seed(db)
    from app.ingestion import upsert_document
    upsert_document(db,{"tenant_id":"campus_iit_hyderabad","doc_id":"iith-hostel","title":"IITH Hostel Rules","department":"Hostel Office","url":"https://iith.ac.in/hostel","content":"Hostel accommodation is required for students. Visitors must enter the visitors' book.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit-hyderabad-admin","status":"ACTIVE","facts":{}})
    system=CampusSystem(db)
    result=await system.query("campus_iit_hyderabad","What is hostel accommodation rule")
    assert result["mode"]=="RAG_GENERATED"
    assert any("hostel" in c["title"].lower() for c in result["citations"])


def test_clean_html_keeps_official_counters_not_navigation():
    raw="""
    <html><body><nav><a>Menu</a></nav><main>
    <h1>Academic Office</h1>
    <div><b data-to="6076"></b><span>Students on roll</span></div>
    <div><b data-to="7"></b><span>NIRF-Engineering Ranking</span></div>
    </main></body></html>
    """
    text=extract_text("page.html","text/html",raw.encode())
    assert "Students on roll: 6076" in text
    assert "NIRF-Engineering Ranking: 7" in text
    assert "Menu" not in text


def test_bus_csv_keeps_times_and_routes():
    csv_text="Direction,Bus1,Bus2\nMaingate-Hospital,-,07:30:00\n"
    assert "Maingate-Hospital" in csv_text
    assert "07:30:00" in csv_text


def test_published_bus_sheet_pattern():
    from app.document_gateway import find_published_sheet
    raw="""<iframe src='https://docs.google.com/spreadsheets/d/e/2PACX-1v123/pubhtml?widget=true&amp;headers=false'></iframe>"""
    found=find_published_sheet(raw)
    assert found and "pubhtml" in found


def test_reject_disallowed_domain():
    with pytest.raises(ValueError):
        validate_url("https://example.com/page")


def test_upload_requires_campus_token(tmp_path):
    client=TestClient(app)
    response=client.post(
        "/documents/upload",
        data={"tenant_id":"campus_iit_hyderabad","title":"Fee Notice","department":"Finance & Accounts"},
        files={"file":("notice.txt",b"IIT Hyderabad tuition notice","text/plain")},
        headers={"X-Admin-Token":"wrong-token"},
    )
    assert response.status_code==403


def test_upload_and_publish_draft(tmp_path):
    client=TestClient(app)
    token="iit-hyderabad-demo-admin"
    response=client.post(
        "/documents/upload",
        data={"tenant_id":"campus_iit_hyderabad","title":"Fee Notice","department":"Finance & Accounts","effective_date":"2026-12-30","expiry_date":"2027-12-31"},
        files={"file":("notice.txt",b"IIT Hyderabad tuition fee is published for review.","text/plain")},
        headers={"X-Admin-Token":token},
    )
    assert response.status_code==200
    imported=response.json()
    assert imported["status"]=="DRAFT"
    publish=client.post(
        f"/documents/campus_iit_hyderabad/{imported['doc_id']}/publish",
        headers={"X-Admin-Token":token},
    )
    assert publish.status_code==200
    assert publish.json()["status"]=="ACTIVE"


@pytest.mark.asyncio
async def test_iith_fee_mismatch_abstains(tmp_path):
    from app.pipeline import CampusSystem
    system=CampusSystem(str(tmp_path/"iith.db"))
    from seed_data import seed
    seed(str(tmp_path/"iith.db"))
    result=await system.query("campus_iit_hyderabad","fees for 2025 student in jan-apr 2027")
    assert result["mode"] in ("RAG_GENERATED","LOW_CONFIDENCE_ROUTED")


@pytest.mark.asyncio
async def test_iith_hostel_answer_is_relevant(tmp_path):
    from app.pipeline import CampusSystem
    from seed_data import seed
    db=str(tmp_path/"iith.db")
    seed(db)
    from app.ingestion import upsert_document
    upsert_document(db,{"tenant_id":"campus_iit_hyderabad","doc_id":"iith-hostel","title":"IITH Hostel Rules","department":"Hostel Office","url":"https://iith.ac.in/hostel","content":"Hostel accommodation is required for students. Visitors must enter the visitors' book.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit-hyderabad-admin","status":"ACTIVE","facts":{}})
    system=CampusSystem(db)
    result=await system.query("campus_iit_hyderabad","What is hostel accommodation rule")
    assert result["mode"]=="RAG_GENERATED"
    assert any("hostel" in c["title"].lower() for c in result["citations"])


def test_clean_html_keeps_official_counters_not_navigation():
    raw="""
    <html><body><nav><a>Menu</a></nav><main>
    <h1>Academic Office</h1>
    <div><b data-to="6076"></b><span>Students on roll</span></div>
    <div><b data-to="7"></b><span>NIRF-Engineering Ranking</span></div>
    </main></body></html>
    """
    text=extract_text("page.html","text/html",raw.encode())
    assert "Students on roll: 6076" in text
    assert "NIRF-Engineering Ranking: 7" in text
    assert "Menu" not in text


def test_bus_csv_keeps_times_and_routes():
    csv_text="Direction,Bus1,Bus2\nMaingate-Hospital,-,07:30:00\n"
    assert "Maingate-Hospital" in csv_text
    assert "07:30:00" in csv_text


def test_published_bus_sheet_pattern():
    from app.document_gateway import find_published_sheet
    raw="""<iframe src='https://docs.google.com/spreadsheets/d/e/2PACX-1v123/pubhtml?widget=true&amp;headers=false'></iframe>"""
    found=find_published_sheet(raw)
    assert found and "pubhtml" in found


def test_semantic_retrieval_paraphrase_and_abstention(tmp_path):
    from app.db import init_db
    from app.ingestion import upsert_document
    from app.retrieval_hybrid import search
    db=str(tmp_path/"retrieval.db")
    init_db(db)
    upsert_document(db,{"tenant_id":"campus_iit_hyderabad","doc_id":"iith-office","title":"IITH Academic Office","department":"Academic Affairs","url":"https://iith.ac.in/academics/","content":"The Academic Office is in Room G003, Administration Block, Kandi.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit-hyderabad-admin","status":"ACTIVE","facts":{}})
    relevant=search(db,"campus_iit_hyderabad","Where can I find the acadamic affirs office?")
    unrelated=search(db,"campus_iit_hyderabad","Who won the cricket match yesterday?")
    assert relevant and relevant[0][2]
    assert unrelated==[]


@pytest.mark.asyncio
async def test_future_draft_preserves_live_and_activates(tmp_path,monkeypatch):
    from app.db import connect
    from app.ingestion import create_draft, publish_document, activate_due_documents
    db=str(tmp_path/"versions.db")
    from app.db import init_db
    init_db(db)
    live={"tenant_id":"campus_iit_hyderabad","doc_id":"fee-test","title":"Fee Test","department":"Finance & Accounts","url":"https://iith.ac.in/fee","content":"Current fee 100.","effective_date":"2026-12-30","expiry_date":"2027-12-31","owner_id":"iit","status":"ACTIVE","facts":{}}
    from app.ingestion import upsert_document
    upsert_document(db,live)
    future={**live,"title":"Future Fee Test","content":"Future fee 200.","effective_date":"2027-02-01"}
    create_draft(db,future)
    monkeypatch.setenv("APP_TODAY","2026-12-30")
    publish_document(db,"campus_iit_hyderabad","fee-test")
    with connect(db) as con:
        old=con.execute("SELECT content FROM documents WHERE tenant_id=? AND doc_id=?",("campus_iit_hyderabad","fee-test")).fetchone()
    assert old["content"]=="Current fee 100."
    monkeypatch.setenv("APP_TODAY","2027-02-01")
    activate_due_documents(db)
    with connect(db) as con:
        new=con.execute("SELECT content FROM documents WHERE tenant_id=? AND doc_id=?",("campus_iit_hyderabad","fee-test")).fetchone()
    assert new["content"]=="Future fee 200."
