import io
import hashlib
import tempfile
import unittest
from pathlib import Path
from backend.core.evidence import save_evidence
from backend.modules.disk.analyzer import verify_hash

class EvidenceTests(unittest.TestCase):
    def test_hash(self):
        with tempfile.TemporaryDirectory() as folder:
            content = b"synthetic educational fixture"
            result = save_evidence(io.BytesIO(content), "test.img", Path(folder))
            self.assertEqual(result["sha256"], hashlib.sha256(content).hexdigest())
            self.assertTrue(verify_hash(result["path"], result["sha256"]))
            self.assertEqual(result["size"], len(content))

    def test_invalid_extension(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_evidence(io.BytesIO(b"test"), "test.exe", Path(folder))

    def test_empty(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(ValueError):
                save_evidence(io.BytesIO(b""), "test.raw", Path(folder))
            self.assertEqual(list(Path(folder).iterdir()), [])
