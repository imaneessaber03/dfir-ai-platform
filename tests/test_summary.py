import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from backend import main


class SummaryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        data = patch.object(main, "DATA", root)
        data.start()
        self.addCleanup(data.stop)
        self.client = TestClient(main.app)
        self.addCleanup(self.client.close)
        key = str(uuid4())
        self.url = f"/api/reports/{key}/summary"
        self.path = root / "reports" / f"{key}.json"
        self.path.parent.mkdir()
        self.report = {
            "evidence": {"id": key, "name": "private.img"},
            "integrity_verified": True,
            "analysis": {"status": "completed", "observations": [
                {"tool": "fls", "returncode": 0, "output": "private.txt"}
            ]},
        }
        self.path.write_text(json.dumps(self.report))

    @patch("backend.agent.summary.urlopen")
    def test_minimal_inputs_and_unchanged_report(self, send):
        before = self.path.read_bytes()
        send.return_value = io.BytesIO(b'{"done_reason":"stop","response":"Review results."}')
        result = self.client.post(self.url)
        self.assertEqual(result.status_code, 200)
        self.assertTrue(result.json()["review_required"])
        self.assertNotIn(b"private", send.call_args.args[0].data)
        self.assertEqual(before, self.path.read_bytes())

    @patch("backend.agent.summary.urlopen")
    def test_reject_unverified_or_missing(self, send):
        self.report["integrity_verified"] = False
        self.path.write_text(json.dumps(self.report))
        self.assertEqual(self.client.post(self.url).status_code, 409)
        self.assertEqual(self.client.post(f"/api/reports/{uuid4()}/summary").status_code, 404)
        send.assert_not_called()

    @patch("backend.agent.summary.urlopen", side_effect=TimeoutError)
    def test_model_timeout(self, send):
        self.assertEqual(self.client.post(self.url).status_code, 503)
        self.assertEqual(self.client.get("/api/health").status_code, 200)

    @patch("backend.agent.summary.urlopen")
    def test_review_is_bound_to_draft_and_write_once(self, send):
        send.return_value = io.BytesIO(b'{"done_reason":"stop","response":"Draft."}')
        before = self.path.read_bytes()
        draft = self.client.post(self.url).json()
        base = self.url.removesuffix("/summary")
        url = base + "/reviews/" + draft["draft_id"]
        entry = {"decision": "needs_revision", "note": "Check the fls result."}
        self.assertEqual(self.client.post(url, json={**entry, "note": " "}).status_code, 422)
        self.assertEqual(self.client.post(url, json=entry).status_code, 200)
        self.assertEqual(self.client.post(url, json={**entry, "decision": "accepted"}).status_code, 409)
        saved = self.client.get(base + "/context").json()["drafts"][0]
        self.assertEqual(saved["decision"], entry["decision"])
        self.assertEqual(saved["note"], entry["note"])
        self.assertEqual(before, self.path.read_bytes())
