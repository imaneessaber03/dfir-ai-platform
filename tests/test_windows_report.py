import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4
from fastapi.testclient import TestClient
from backend import main


class WindowsReportTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        root = Path(folder.name)
        storage = patch.object(main, "DATA", root)
        storage.start()
        self.addCleanup(storage.stop)
        self.client = TestClient(main.app)
        self.addCleanup(self.client.close)
        key = str(uuid4())
        self.route = "/api/reports/" + key
        path = root / "reports"
        path.mkdir()
        self.pdf = path / (key + ".pdf")
        self.pdf.write_bytes(b"%PDF-fixture")
        report = {"kind": "windows_ewf", "evidence": {"id": key},
                  "pdf_sha256": hashlib.sha256(self.pdf.read_bytes()).hexdigest(),
                  "analysis": {"status": "completed", "events": [
                      {"event_id": 1102, "raw": "private-text"}]},
                  "integrity_verified": True}
        (path / (key + ".json")).write_text(json.dumps(report))

    def test_context_and_pdf(self):
        events = self.client.get(self.route + "/context").json()["events"]
        self.assertEqual(events[0]["event_id"], 1102)
        self.assertEqual(self.client.get(self.route + "/pdf").content, self.pdf.read_bytes())
        self.pdf.write_bytes(b"changed")
        self.assertEqual(self.client.get(self.route + "/pdf").status_code, 409)

    @patch("backend.agent.summary.urlopen")
    def test_evidence_summary_uses_no_model(self, send):
        send.return_value = io.BytesIO(b'{"done_reason":"stop","response":"Review."}')
        res = self.client.post(self.route + "/summary")
        self.assertEqual(res.json()["facts"]["security_log_clears"], 1)
        send.assert_not_called()
        self.assertNotIn(b"private-text", res.content)
        self.assertIn("Security log clears: 1", res.json()["draft"])
