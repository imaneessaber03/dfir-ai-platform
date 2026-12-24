import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from backend.agent.acquire import digest
from backend.agent.zimmerman import run, tasks


class ZimmermanTests(unittest.TestCase):
    def test_route_forensic_artifacts(self):
        self.assertEqual(tasks({"source": "V3/$Extend/$UsnJrnl:$J", "kind": "file"}), [("MFTECmd", "$J")])
        self.assertEqual(tasks({"source": "V3/SYSTEM.LOG1", "kind": "file"}), [])

    def test_relative_case_uses_absolute_output_and_verified_inputs(self):
        with tempfile.TemporaryDirectory(dir=Path.cwd()) as root:
            folder = Path(os.path.relpath(root))
            results = folder / "results"
            results.mkdir()
            binary = folder / "PECmd.exe"
            binary.touch()
            evidence = folder / "E001"
            evidence.write_bytes(b"prefetch fixture")
            case = {"artifacts": [{"id": "E001", "kind": "file", "source": "V3/test.pf",
                                   "bytes": evidence.stat().st_size, "sha256": digest(evidence)}]}

            def parser(args, **kwargs):
                destination = Path(args[-1])
                self.assertTrue(destination.is_absolute())
                self.assertTrue(Path(args[2]).is_absolute())
                self.assertEqual((Path(args[2]) / "E001/test.pf").read_bytes(), evidence.read_bytes())
                (destination / "records.csv").write_text("Name\nExample\n", encoding="utf-8")
                return SimpleNamespace(returncode=0)

            with patch("backend.agent.zimmerman.subprocess.run", side_effect=parser):
                summary = run(folder, results, case, folder)
            self.assertEqual(summary[0]["status"], "parsed")
            self.assertEqual(summary[0]["exports"][0]["rows"], 1)
