import hashlib
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.agent.images import read_image, segments, inventory
from backend.collector import Intake, start
from fastapi import HTTPException


class ImageTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.source=self.root/"sample.dd"
        self.source.write_bytes(bytes(4096))
        self.case={"limits":[],"artifacts":[],"operator":"QA","custody":[]}

    def test_no_false_verification(self):
        with patch("backend.agent.images.volumes",return_value=[]):
            with self.assertRaisesRegex(ValueError,"No supported"):
                read_image(self.source,"",self.case,self.root,lambda *a:None)
        self.assertEqual(self.case["image"]["verification"],"Calculated only")

    def test_reference_mismatch_stops_before_extraction(self):
        with patch("backend.agent.images.volumes") as volumes:
            with self.assertRaisesRegex(ValueError,"mismatch"):
                read_image(self.source,"0"*64,self.case,self.root,lambda *a:None)
            volumes.assert_not_called()
        self.assertEqual(self.source.read_bytes(),bytes(4096))

    def test_segments(self):
        first=self.root/"test.E01"
        first.touch()
        (self.root/"test.E03").touch()
        with self.assertRaisesRegex(ValueError,"segment"):
            segments(first)
        (self.root/"test.E02").touch()
        self.assertEqual(len(segments(first)),3)
        self.assertEqual(len(list(inventory(self.root))),2)

    def test_no_arbitrary_path(self):
        req=Intake(name="test",investigator="QA",date="2026-10-01",source="../sample.dd")
        with patch("backend.collector.ROOT",self.root):
            with self.assertRaises(HTTPException) as denial:
                start(req)
            self.assertEqual(denial.exception.status_code,403)
            req.authorized=True
            with self.assertRaises(HTTPException) as denial:
                start(req)
            self.assertEqual(denial.exception.status_code,400)

    def test_bad_ewf_header(self):
        first=self.root/"bad.E01"
        first.write_bytes(bytes(1024))
        with self.assertRaisesRegex(ValueError,"signature"):
            read_image(first,"",self.case,self.root,lambda *a:None)

    def test_browser_requires_local_origin(self):
        from fastapi.testclient import TestClient
        from backend.collector import app
        client=TestClient(app,base_url="http://127.0.0.1:8765")
        response=client.get("/sources",headers={"Origin":"https://invalid.test","X-DFIR":"dashboard"})
        self.assertEqual(response.status_code,403)

    def test_status_polling(self):
        from backend.collector import save, status
        from uuid import uuid4
        key=uuid4()
        folder=self.root/str(key)
        folder.mkdir()
        with patch("backend.collector.CASES",self.root):
            save(folder,{"done":False})
            self.assertEqual(status(key)["phase"],"Interrupted")
            save(folder,{"done":True,"phase":"Complete"})
            self.assertEqual(status(key)["phase"],"Complete")

    def test_invalid_journal_tail(self):
        import io
        from backend.agent.pivots import journal_rows
        try:
            import dissect.ntfs
        except ImportError:
            self.skipTest("Native collector dependency")
        trace=[]
        self.assertEqual(list(journal_rows(io.BytesIO(bytes([255])*4096),trace,"E001")),[])
        self.assertEqual(trace[0]["first"]["offset"],0)

    def test_empty_file(self):
        self.source.write_bytes(b"")
        with self.assertRaisesRegex(ValueError,"Truncated"):
            read_image(self.source,"",self.case,self.root,lambda *args:None)
