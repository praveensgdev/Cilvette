"""Cold backups. Run with the app stopped and a private external directory mounted."""
import argparse
import hashlib
import os
from contextlib import closing
from pathlib import Path
import shutil
import sqlite3
from zipfile import ZipFile

from .storage import DATABASE_FILE, DATABASE_VERSION


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check(root):
    db = root / DATABASE_FILE
    if not db.is_file():
        raise ValueError("No VitaCraft database in volume")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro", uri=True)) as conn:
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("SQLite integrity check failed")
        if conn.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("Broken foreign key")
        if conn.execute("PRAGMA user_version").fetchone()[0] > DATABASE_VERSION:
            raise ValueError("Use a newer VitaCraft image")
        conn.execute("SELECT id, revision, updated, document FROM resumes LIMIT 0")
        conn.execute("SELECT body FROM presets LIMIT 0")
    for path in (root / "fonts").glob("vc-*"):
        if path.suffix in {".json", ".font"}:
            if "vc-" + digest(path.with_suffix(".font")) != path.stem:
                raise ValueError("Private font checksum failed")


def transfer(action, root, archive):
    if archive.resolve().is_relative_to(root):
        raise ValueError("Store the archive outside the volume")
    checksum = archive.with_name(archive.name + ".sha256")
    if action == "backup":
        check(root)
        if checksum.exists():
            raise FileExistsError(checksum)
        with ZipFile(archive, "x") as out:
            for path in root.rglob("*"):
                if path.is_symlink():
                    raise ValueError("Unexpected link in data volume")
                out.write(path, path.relative_to(root))
        with checksum.open("x") as stream:
            stream.write(digest(archive) + "\n")
        return

    if digest(archive) != checksum.read_text().strip():
        raise ValueError("Archive checksum failed")
    if any(root.iterdir()):
        raise ValueError("Restore requires an empty volume")
    with ZipFile(archive) as source:
        for entry in source.infolist():
            dest = (root / entry.filename).resolve()
            if not dest.is_relative_to(root) or dest == root:
                raise ValueError("Invalid backup path")
            if entry.is_dir():
                dest.mkdir(parents=True, exist_ok=True)
                continue
            dest.parent.mkdir(parents=True, exist_ok=True)
            with source.open(entry) as data, dest.open("xb") as target:
                shutil.copyfileobj(data, target)
    check(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["backup", "restore"])
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    transfer(args.action, Path(os.environ["VITACRAFT_DATA"]).resolve(), args.archive)
    print("Completed", args.action)
