"""The apiary list and the foreign keys it filters on (#844)."""
import importlib.util
import uuid
from pathlib import Path

from alembic.migration import MigrationContext
from alembic.operations import Operations
from sqlalchemy import create_engine, event, inspect, text

from app.database import Base
from app.models import Apiary, Hive
from tests.conftest import engine

WANTED = {"apiaries": "user_id", "hives": "apiary_id", "inspections": "hive_id"}
MIGRATION = Path(__file__).parents[1] / "alembic" / "versions" / "029_foreign_key_indexes.py"


def _queries_for_the_list(client) -> tuple[int, list]:
    seen = []

    def count(conn, cursor, statement, *args):
        seen.append(statement)

    event.listen(engine, "before_cursor_execute", count)
    try:
        response = client.get("/api/v1/apiaries")
    finally:
        event.remove(engine, "before_cursor_execute", count)
    assert response.status_code == 200
    return len(seen), response.json()["items"]


def _add_apiary_with_a_hive(client, db_session, name):
    apiary_id = client.post("/api/v1/apiaries", json={"name": name}).json()["id"]
    owner = db_session.get(Apiary, apiary_id).user_id
    db_session.add(Hive(name="h", apiary_id=apiary_id, user_id=owner, qr_token=str(uuid.uuid4())))
    db_session.commit()


def test_the_apiary_list_asks_as_often_for_four_apiaries_as_for_one(auth_client, db_session):
    _add_apiary_with_a_hive(auth_client, db_session, "one")
    for_one, _ = _queries_for_the_list(auth_client)
    for name in ("two", "three", "four"):
        _add_apiary_with_a_hive(auth_client, db_session, name)
    for_four, items = _queries_for_the_list(auth_client)
    assert [item["hive_count"] for item in items] == [1, 1, 1, 1]
    assert for_four == for_one


def test_the_models_index_the_foreign_keys():
    for table, column in WANTED.items():
        names = {index.name for index in Base.metadata.tables[table].indexes}
        assert f"ix_{table}_{column}" in names


def test_the_migration_adds_the_indexes_and_may_find_them_already_there():
    spec = importlib.util.spec_from_file_location("migration_029", MIGRATION)
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    scratch = create_engine("sqlite://")
    with scratch.begin() as connection:
        for table, column in WANTED.items():
            connection.execute(text(f"CREATE TABLE {table} ({column} VARCHAR)"))
        with Operations.context(MigrationContext.configure(connection)):
            migration.upgrade()
            migration.upgrade()
        for table, column in WANTED.items():
            assert f"ix_{table}_{column}" in {i["name"] for i in inspect(connection).get_indexes(table)}
