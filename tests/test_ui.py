"""Streamlit AppTest: every button survives two clicks, and quick questions submit."""
from pathlib import Path
from unittest.mock import MagicMock, patch

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parents[1] / "ui.py"
QUICK_QUESTIONS = [
    "How do I apply for an IITH scholarship?",
    "What is the IITH bus schedule?",
    "What are the IITH hostel rules?",
    "Where is the IITH Academic Office?",
    "What documents are needed for a certificate?",
]
OTHER_BUTTONS = ["Live metrics", "Import as DRAFT", "Import website as DRAFT"]


def _response(payload):
    resp = MagicMock()
    resp.status_code = 200
    resp.text = "ok"
    resp.json.return_value = payload
    return resp


def _fake_get(url, **kwargs):
    if "/metrics/" in url:
        return _response({"queries": 0})
    return _response([])


def _query_body():
    return {
        "mode": "RAG_GENERATED",
        "answer": "stub",
        "latency_ms": 3,
        "generator": "test",
        "tenant_id": "campus_iit_hyderabad",
        "citations": [],
    }


def _click_twice(at, label):
    for _ in range(2):
        button = next(b for b in at.button if b.label == label)
        at = button.click().run()
        assert not at.exception, at.exception
    return at


def test_every_button_works_twice_and_quick_questions_submit():
    posts = []

    def fake_post(url, **kwargs):
        posts.append((url, kwargs.get("json") or kwargs.get("data")))
        return _response(_query_body())

    with patch("httpx.get", _fake_get), patch("httpx.post", fake_post):
        at = AppTest.from_file(str(APP), default_timeout=30)
        at.run()
        assert not at.exception
        student = next(tab for tab in at.tabs if tab.label == "Student Helpdesk")
        student_labels = [b.label for b in student.button]
        assert student_labels[0] == "Ask"
        assert student_labels[1:] == QUICK_QUESTIONS
        assert "Ask" not in [b.label for b in at.sidebar.button]

        at.text_input(key="question").set_value("Where is the library?").run()
        at = _click_twice(at, "Ask")
        for label in QUICK_QUESTIONS:
            at = _click_twice(at, label)
        for label in OTHER_BUTTONS:
            at = _click_twice(at, label)

    queries = [
        body.get("query")
        for url, body in posts
        if isinstance(body, dict) and str(url).endswith("/query")
    ]
    assert queries.count("Where is the library?") == 2
    for label in QUICK_QUESTIONS:
        assert queries.count(label) == 2
