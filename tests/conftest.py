import pytest
from app.pipeline import CampusSystem
from seed_data import seed

@pytest.fixture(autouse=True)
def offline_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY","")
    monkeypatch.setenv("APP_TODAY","2026-12-30")

@pytest.fixture
def system(tmp_path):
    db=str(tmp_path/"test.db")
    seed(db)
    return CampusSystem(db)
