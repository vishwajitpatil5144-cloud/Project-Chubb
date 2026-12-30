import asyncio
import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db import connect
from app.pipeline import CampusSystem

os.environ["GEMINI_API_KEY"] = ""


def clear_cache():
    with connect("campusassist.db") as con:
        con.execute(
            "DELETE FROM cache WHERE tenant_id=?", ("campus_iit_hyderabad",)
        )


async def main():
    clear_cache()
    system = CampusSystem("campusassist.db")
    questions = [
        "What is the fees for student enrolled in 2025 for sem jan-apr 2027",
        "What is hostel accommodation rule",
        "How do I apply for scholarship",
        "What is the bus schedule",
        "What documents are needed for certificate",
        "What is academic attendance rule",
    ]
    for question in questions:
        result = await system.query("campus_iit_hyderabad", question)
        print(
            question,
            "=>",
            result["mode"],
            result["reason"],
            result["answer"][:220],
        )


if __name__ == "__main__":
    asyncio.run(main())
