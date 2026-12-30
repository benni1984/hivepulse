"""The API runs next to its database (#842).

Vercel's default region is Washington (iad1), and the database is in the EU: without this line
every query crosses the Atlantic, and nothing fails to say so.
"""
import json
from pathlib import Path

VERCEL_JSON = Path(__file__).resolve().parents[2] / "vercel.json"


def test_functions_run_in_frankfurt():
    config = json.loads(VERCEL_JSON.read_text(encoding="utf-8"))

    assert config.get("regions") == ["fra1"]
