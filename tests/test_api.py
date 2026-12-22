import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from fastapi.testclient import TestClient
from backend import main

class APITests(unittest.TestCase):
    def test_local_workflow(self):
        with tempfile.TemporaryDirectory() as directory, patch.object(main, "DATA", Path(directory)):
            with TestClient(main.app) as client:
                self.assertEqual(client.get("/").status_code, 200)
                self.assertIn("Disk Investigation", client.get("/").text)
                self.assertEqual(client.get("/api/health").json()["module"], "disk")
                response = client.post("/api/disk/analyze", files={"file": ("test.img", b"synthetic fixture")})
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.json()["integrity_verified"])
                self.assertTrue(list((Path(directory) / "reports").glob("*.json")))
                self.assertEqual(client.post("/api/disk/analyze", files={"file": ("test.exe", b"test")}).status_code, 400)
