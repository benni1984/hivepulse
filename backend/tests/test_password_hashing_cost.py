"""The cheap password hashing of the test suite must never reach the app (conftest.py, #797)."""
from pathlib import Path

from passlib.context import CryptContext

APP = Path(__file__).resolve().parents[1] / "app"


def test_the_app_sets_no_rounds_of_its_own():
    assert not [p.name for p in APP.rglob("*.py") if "bcrypt__" in p.read_text(encoding="utf-8")]


def test_the_default_the_app_gets_is_slow_enough():
    hashed = CryptContext(schemes=["bcrypt"]).hash("x")

    assert int(hashed.split("$")[2]) >= 12
