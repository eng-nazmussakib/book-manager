"""
Database helpers.

We use Python's built-in sqlite3 module (no ORM) so the SQL stays easy to read.
One connection is opened per request and stored on Flask's `g` object,
then closed automatically when the request ends.
"""
import sqlite3

from flask import current_app, g

# Table definition. is_borrowed is stored as 0/1 because SQLite has no boolean type.
SCHEMA = """
CREATE TABLE IF NOT EXISTS members (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT    NOT NULL,
    phone           INTEGER,
    borrow_count    INTEGER default 0,
);


CREATE TABLE IF NOT EXISTS books (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    title           TEXT    NOT NULL,
    author          TEXT    NOT NULL,
    category        TEXT,
    published_year  INTEGER NOT NULL,
    is_borrowed     INTEGER NOT NULL DEFAULT 0,
    member_id       INTEGER references(members.id),
    created_at      TEXT    NOT NULL
);
"""


def get_db():
    """Return the SQLite connection for the current request (create it if needed)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        # Rows behave like dicts, e.g. row["title"]
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(exception=None):
    """Close the connection at the end of the request (registered as a teardown hook)."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the books table if it does not exist yet."""
    db = get_db()
    db.executescript(SCHEMA)
    db.commit()


def row_to_dict(row):
    """Convert a database row into the JSON shape the API returns."""
    return {
        "id": row["id"],
        "title": row["title"],
        "author": row["author"],
        "category": row["category"],
        "published_year": row["published_year"],
        "is_borrowed": bool(row["is_borrowed"]),
        "member_id": row["member_id"],
        "created_at": row["created_at"],
    }
