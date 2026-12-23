"""SQLite persistence for the local Cilvette library."""

import json
import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

DATABASE_FILE = "resumes.sqlite"
DATABASE_VERSION = 1


def data_root():
    return Path(os.getenv("CILVETTE_DATA") or "data")


@contextmanager
def database():
    root = data_root()
    root.mkdir(exist_ok=True)
    connection = sqlite3.connect(root / DATABASE_FILE)
    connection.row_factory = sqlite3.Row
    try:
        with connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version > DATABASE_VERSION:
                raise RuntimeError("Newer Cilvette database. Use the matching image.")
            if version == 0:
                connection.execute("BEGIN IMMEDIATE")
                connection.execute("""CREATE TABLE IF NOT EXISTS resumes (
                    id TEXT PRIMARY KEY, document TEXT NOT NULL, revision INTEGER NOT NULL,
                    updated TEXT NOT NULL)""")
                connection.execute("CREATE TABLE IF NOT EXISTS presets (name TEXT PRIMARY KEY, body TEXT NOT NULL)")
                connection.execute("PRAGMA user_version = 1")
            yield connection
    finally:
        connection.close()


def check_database():
    with database() as db:
        db.execute("SELECT id, document, revision, updated FROM resumes LIMIT 0")
        db.execute("SELECT name, body FROM presets LIMIT 0")


def list_resumes():
    with database() as db:
        return [dict(row) for row in db.execute("""
            SELECT id, revision, updated, json_extract(document,'$.name') AS name,
            json_extract(document,'$.content.basics.name') AS candidate
            FROM resumes ORDER BY updated DESC""")]


def read_resume(key: str) -> tuple[int, str] | None:
    with database() as db:
        row = db.execute("SELECT revision, document FROM resumes WHERE id=?", (key,)).fetchone()
    if row is None:
        return None
    return row["revision"], row["document"]


def save_resume(key: str, body: str, expected_revision: int) -> int | None:
    with database() as db:
        if expected_revision == 0:
            result = db.execute("""INSERT OR IGNORE INTO resumes
                VALUES (?,?,1,strftime('%Y-%m-%dT%H:%M:%fZ','now'))""", (key, body))
        else:
            result = db.execute("""UPDATE resumes SET document=?, revision=revision+1,
                updated=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=? AND revision=?""",
                                (body, key, expected_revision))
        next_revision = expected_revision + 1
        if result.rowcount:
            return next_revision
        row = db.execute("SELECT document, revision FROM resumes WHERE id=?", (key,)).fetchone()
        if row and row["document"] == body and row["revision"] == next_revision:
            return next_revision
        return None


def delete_resume(key: str, expected_revision: int) -> bool:
    with database() as db:
        result = db.execute("DELETE FROM resumes WHERE id=? AND revision=?", (key, expected_revision))
        return bool(result.rowcount)


def list_presets():
    with database() as db:
        return [json.loads(row["body"]) for row in db.execute("SELECT body FROM presets ORDER BY name")]


def create_preset(name: str, body: str) -> bool:
    with database() as db:
        try:
            db.execute("INSERT INTO presets VALUES (?,?)", (name, body))
        except sqlite3.IntegrityError:
            return False
    return True
