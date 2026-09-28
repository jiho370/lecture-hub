"""SQLite connections and packaged, transactional schema migrations."""

from __future__ import annotations

import re
import sqlite3
from importlib import resources
from pathlib import Path

from lecturehub.core.ids import new_ulid

_MIGRATION_NAME = re.compile(r"(\d{4})_.+\.sql\Z")


def _register_functions(connection: sqlite3.Connection) -> None:
    """Install functions used by additive migrations and automatic row IDs."""
    connection.create_function("new_ulid", 0, new_ulid)


def connect(path: str | Path) -> sqlite3.Connection:
    """Open a database with foreign keys, WAL, and named-column access.

    The parent directory must already exist. ``:memory:`` is also accepted
    for callers that do not need persistence (SQLite uses its memory journal).
    """
    connection = sqlite3.connect(path, timeout=30)
    try:
        _register_functions(connection)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA recursive_triggers = ON")
        connection.execute("PRAGMA journal_mode = WAL")
    except BaseException:
        connection.close()
        raise
    return connection


def _statements(script: str):
    """Split complete SQL statements, preserving trigger bodies and literals."""
    start = 0
    for end, character in enumerate(script):
        if character == ";" and sqlite3.complete_statement(script[start : end + 1]):
            yield script[start : end + 1]
            start = end + 1
    if script[start:].strip():
        yield script[start:]


def migrate(connection: sqlite3.Connection) -> list[int]:
    """Apply pending packaged SQL files atomically and return their versions.

    Requires an idle connection: migration must never commit a caller's work.
    An immediate transaction serializes concurrent initializers, and migration
    DDL and version records roll back together if any statement fails.
    """
    if connection.in_transaction:
        raise ValueError("Migrations require a connection with no active transaction")
    _register_functions(connection)
    directory = resources.files("lecturehub.core").joinpath("migrations")
    migrations = {}
    for file in directory.iterdir():
        match = _MIGRATION_NAME.fullmatch(file.name)
        if not match or not file.is_file():
            continue
        version = int(match.group(1))
        if version < 1 or version in migrations:
            raise ValueError(f"Invalid or duplicate migration version: {file.name}")
        migrations[version] = file

    connection.execute("BEGIN IMMEDIATE")
    try:
        connection.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY)")
        applied = {row[0] for row in connection.execute("SELECT version FROM schema_version")}
        unknown = applied - migrations.keys()
        if unknown:
            raise ValueError(f"Database has unavailable migration versions: {sorted(unknown)}")
        pending = sorted(migrations.keys() - applied)
        if applied and pending and min(pending) < max(applied):
            raise ValueError("An unapplied migration precedes the current schema version")
        for version in pending:
            for statement in _statements(migrations[version].read_text(encoding="utf-8-sig")):
                connection.execute(statement)
            connection.execute("INSERT INTO schema_version(version) VALUES (?)", (version,))
        connection.commit()
        return pending
    except BaseException:
        connection.rollback()
        raise


def init_db(path: str | Path) -> None:
    """Create the database parent directory and apply pending migrations."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    connection = connect(path)
    try:
        migrate(connection)
    finally:
        connection.close()
