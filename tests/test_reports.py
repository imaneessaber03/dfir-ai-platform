import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

from fastapi.testclient import TestClient
from backend import main


class ReportTests(unittest.TestCase):
    def test_history_and_pdf(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(main, "DATA", Path(tmp)):
            with TestClient(main.app) as client:
                self.assertEqual(client.get("/api/reports").json()["items"], [])
                report = client.post("/api/disk/analyze", files={"file": ("demo.img", b"fixture")}).json()
                key = report["evidence"]["id"]
                route = "/api/reports/" + key
                (Path(tmp) / "reports" / "bad.json").write_text("{")
                history = client.get("/api/reports").json()
                self.assertEqual(history["skipped"], 1)
                self.assertEqual(history["items"][0]["id"], key)
                self.assertNotIn("observations", history["items"][0])
                pdf = client.get(route + "/pdf")
                self.assertEqual(pdf.headers["content-type"], "application/pdf")
                self.assertTrue(pdf.content.startswith(b"%PDF-"))
                self.assertIn(key, pdf.headers["content-disposition"])
                self.assertEqual(client.get(route).json(), report)
                self.assertEqual(client.get("/api/reports/bad").status_code, 422)
                self.assertEqual(client.get(f"/api/reports/{uuid4()}/pdf").status_code, 404)
