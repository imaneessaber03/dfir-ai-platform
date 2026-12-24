import hashlib
import io
import os
import platform
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fastapi import HTTPException
from backend.agent.devices import check, collect
from backend.agent.imaging import device, resolve, stream_raw


class DeviceTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder=Path(temp.name)
        self.target=self.folder/"test.raw"
        self.update=lambda *args:None

    def test_raw_match_and_no_overwrite(self):
        raw=bytes(range(256))*65536
        digest=stream_raw(io.BytesIO(raw),self.target,len(raw),self.update)
        self.assertEqual(hashlib.sha256(self.target.read_bytes()).hexdigest(),digest)
        with self.assertRaises(FileExistsError):
            stream_raw(io.BytesIO(b"x"),self.target,1,self.update)
        self.target.chmod(0o600)

    def test_storage_guard(self):
        with self.assertRaises(ValueError):
            stream_raw(io.BytesIO(b""),self.target,10**19,self.update)
        self.assertFalse(self.target.exists())

    def test_short_read(self):
        with self.assertRaisesRegex(ValueError,"Short source"):
            stream_raw(io.BytesIO(b"x"),self.target,5,self.update)

    def test_live_local_system(self):
        req=SimpleNamespace(mode="live",source=platform.node(),categories=["System"])
        check(req)
        case=dict(limits=[],custody=[],operator="QA",artifacts=[])
        collect(req,case,self.folder,self.update)
        self.assertEqual(len(case["artifacts"]),1)
        (self.folder/"E001").chmod(0o600)

    def test_remote_refused(self):
        with self.assertRaises(HTTPException):
            check(SimpleNamespace(mode="live",source="not-local.invalid",categories=["System"]))

    def test_device_guards(self):
        req=SimpleNamespace(source="demo",confirmation="")
        disk=device("demo","QA","123",100,False)
        with patch.dict(os.environ,DFIR_ALLOW_IMAGING="1"),patch("backend.agent.imaging.disks",return_value=[disk]):
            req.confirmation=disk["confirm"]
            with self.assertRaises(HTTPException):
                resolve(req)
            disk["eligible"]=True
            req.confirmation="bad"
            with self.assertRaises(HTTPException):
                resolve(req)
            req.confirmation=disk["confirm"]
            self.assertEqual(resolve(req),disk)
