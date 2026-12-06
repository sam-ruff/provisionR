"""Unit tests for database module."""

import os

import pytest
from sqlalchemy import inspect

from provisionR import database
from provisionR.models import DBGlobalConfig, DBMachinePasswords


class TestDatabase:
    """Tests for engine configuration, init_db and get_db."""

    def test_engine_uses_configured_sqlite_file(self):
        """The engine points at PROVISIONR_DB_PATH, not an in-memory database."""
        assert database.engine.dialect.name == "sqlite"
        assert database.engine.url.database == os.environ["PROVISIONR_DB_PATH"]

    def test_init_db_creates_model_tables(self):
        """init_db creates the tables for every persisted model."""
        database.Base.metadata.drop_all(bind=database.engine)

        database.init_db()

        tables = set(inspect(database.engine).get_table_names())
        assert {"global_config", "machine_passwords"} <= tables

    def test_get_db_yields_session_and_closes_it(self, monkeypatch):
        """get_db closes the session once the request finishes, even on error."""
        closed = []
        session = database.SessionLocal()
        monkeypatch.setattr(session, "close", lambda: closed.append(True))
        monkeypatch.setattr(database, "SessionLocal", lambda: session)

        generator = database.get_db()
        assert next(generator) is session
        with pytest.raises(RuntimeError):
            generator.throw(RuntimeError("route failed"))

        assert closed == [True]

    def test_committed_rows_are_visible_to_new_sessions(self):
        """Rows committed in one session persist with their column defaults."""
        with database.SessionLocal() as session:
            session.add(DBGlobalConfig())
            session.add(
                DBMachinePasswords(
                    mac="aa:bb:cc:dd:ee:ff",
                    uuid="uuid-1",
                    serial="serial-1",
                    root_password="r",
                    user_password="u",
                    luks_password="l",
                )
            )
            session.commit()

        with database.SessionLocal() as session:
            config = session.query(DBGlobalConfig).one()
            machine = session.query(DBMachinePasswords).one()

        assert config.target_os == "Rocky9"
        assert config.generate_passwords is True
        assert config.values == "{}"
        assert config.updated_at is not None
        assert machine.mac == "aa:bb:cc:dd:ee:ff"
        assert machine.created_at is not None
