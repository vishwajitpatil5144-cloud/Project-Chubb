import asyncio
import tempfile
import sys
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Make the acceptance runner explicitly offline for no-key verification.
os.environ["GEMINI_API_KEY"] = ""

from app.pipeline import CampusSystem
from seed_data import seed

QUESTIONS = [
    "Which three verticals does the Academic Section have?",
    "How many students are enrolled in IITH?",
    "What is the NIRF ranking of IITH?",
    "Where is the acadamic office?",
    "What is the IITH bus schedule?",
    "Fees for a student enrolled in 2025, Jan-Apr 2027?",
    "Am I eligible to waive my attendance shortage?",
    "Who won the cricket match yesterday?",
]


async def main():
    db = tempfile.NamedTemporaryFile(suffix=".db", delete=False).name
    seed(db)
    system = CampusSystem(db)
    for question in QUESTIONS:
        result = await system.query("campus_iit_hyderabad", question)
        print(question)
        print(result["mode"], result["answer"][:300])


asyncio.run(main())
