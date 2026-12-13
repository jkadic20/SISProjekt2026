import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "database.db"


def get_connection():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def init_db():
    connection = get_connection()

    try:
        with open(BASE_DIR / "schema.sql", encoding="utf-8") as file:
            connection.executescript(file.read())

        connection.commit()
    finally:
        connection.close()

def get_db():
    # Jedna veza s bazom po HTTP zahtjevu.
    from flask import g

    if "db" not in g:
        g.db = get_connection()
    return g.db


def close_db(error=None):
    from flask import g

    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def insert_note_with_quota(connection, user_id, title, content, limit):
    """Atomska provjera kvote i upis; pozivatelj potvrđuje transakciju."""
    return connection.execute(
        """INSERT INTO notes (user_id, title, content)
           SELECT ?, ?, ?
           WHERE (SELECT COUNT(*) FROM notes WHERE user_id = ?) < ?""",
        (user_id, title, content, user_id, limit)
    )
