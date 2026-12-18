import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from vitacraft.api import health
from vitacraft.storage import database
from vitacraft.recovery import transfer


class RecoveryTests(unittest.TestCase):
    def test_upgrade_and_recovery(self):
        with TemporaryDirectory() as tmp, patch.dict(os.environ, VITACRAFT_DATA=tmp + "/source"):
            root = Path(tmp).resolve() / "source"
            with database() as db:
                db.execute("INSERT INTO presets VALUES ('test','{}')")
                db.execute("PRAGMA user_version=0")
            health()
            restored = root.parent / "target"
            restored.mkdir()
            archive = root.parent / "backup.zip"
            transfer("backup", root, archive)
            transfer("restore", restored, archive)
            with self.assertRaises(ValueError):
                transfer("restore", restored, archive)
            with patch.dict(os.environ, VITACRAFT_DATA=str(restored)), database() as db:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone()[0], 1)
                self.assertEqual(db.execute("SELECT name FROM presets").fetchone()[0], "test")
            archive.write_bytes(b"corrupt")
            with self.assertRaisesRegex(ValueError, "checksum"):
                transfer("restore", restored, archive)
            with database() as db:
                db.execute("PRAGMA user_version=2")
            with self.assertRaises(RuntimeError):
                health()
