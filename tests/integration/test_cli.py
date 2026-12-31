"""Commands of app/cli.py (REQ-NFR-23)."""

from sqlalchemy import func, select

from app import cli
from app.db import metadata


def test_req_nfr_23_wipe_data_empties_every_table(chain, db):  # type: ignore[no-untyped-def]
    chain["owner"].post(f"/api/debates/{chain['id']}/close")  # also fills results and result_nodes
    assert cli.wipe_data(db) == 0
    with db.read() as conn:
        for table in metadata.sorted_tables:
            assert conn.execute(select(func.count()).select_from(table)).scalar_one() == 0, table.name
