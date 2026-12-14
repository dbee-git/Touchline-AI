import hashlib
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from downloads import download

class ModelFiles(unittest.TestCase):
    def test_resume_and_cache(self):
        with TemporaryDirectory() as folder, patch("downloads.subprocess.run") as run:
            path = Path(folder) / "model.gguf"
            tmp = path.with_suffix(".partial")
            tmp.write_bytes(b"a")
            digest = hashlib.sha256(b"abc").hexdigest()
            run.side_effect = lambda args: tmp.write_bytes(tmp.read_bytes()+b"bc")
            download("https://example.org", path, digest)
            download("https://example.org", path, digest)
            run.assert_called_once()
            self.assertIn("-C", run.call_args.args[0])
            self.assertEqual(path.read_bytes(), b"abc")

    def test_reject_wrong_checksum(self):
        with TemporaryDirectory() as folder, patch("downloads.subprocess.run") as run:
            path = Path(folder) / "model.gguf"
            path.with_suffix(".partial").write_bytes(b"wrong")
            run.return_value.returncode = 0
            with self.assertRaises(ValueError):
                download("https://example.org", path, "0"*64)
            self.assertFalse(path.exists())
