"""Exercise the API with a synthetic ext4 image and the real forensic tools."""
import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend import main


@unittest.skipUnless(
    all(shutil.which(tool) for tool in (*main.TOOLS, "mkfs.ext4")),
    "Requires The Sleuth Kit and mkfs.ext4",
)
class DiskIntegrationTests(unittest.TestCase):
    def test_ext4_report(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source"
            source.mkdir()
            (source / "note.txt").write_text("Synthetic document", encoding="utf-8")
            image = root / "demo.img"
            with image.open("wb") as stream:
                stream.truncate(8 * 1024 * 1024)
            subprocess.run(
                ["mkfs.ext4", "-q", "-F", "-d", source, image],
                check=True, timeout=30,
            )
            expected = hashlib.sha256(image.read_bytes()).hexdigest()
            with patch.object(main, "DATA", root), TestClient(main.app) as client:
                with image.open("rb") as stream:
                    response = client.post("/api/disk/analyze", files={"file": (image.name, stream)})
            self.assertEqual(response.status_code, 200)
            report = response.json()
            self.assertEqual(report["evidence"]["sha256"], expected)
            self.assertTrue(report["integrity_verified"])
            self.assertEqual(report["analysis"]["status"], "completed")
            results = {item["tool"]: item for item in report["analysis"]["observations"]}
            self.assertEqual(results["fsstat"]["returncode"], 0)
            self.assertEqual(results["fls"]["returncode"], 0)
            self.assertIn("note.txt", results["fls"]["output"])
            events = main.timeline(report)
            self.assertIn("Last Written", [item["label"] for item in events])
            saved = root / "reports" / (report["evidence"]["id"] + ".json")
            self.assertEqual(json.loads(saved.read_text(encoding="utf-8")), report)
