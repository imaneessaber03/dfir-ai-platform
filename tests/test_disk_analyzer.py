"""Unit tests using simulated TSK return codes, not real forensic outputs."""
import unittest
from pathlib import Path
from unittest.mock import patch
from backend.modules.disk import analyzer

def observations(codes):
    return [{"tool": tool, "returncode": code, "output": "test fixture"}
            for tool, code in zip(analyzer.TOOLS, codes)]

class DiskAnalyzerTests(unittest.TestCase):
    def verify_status(self, codes, expected):
        with patch.object(analyzer.shutil, "which", return_value="/test/tool"), \
             patch.object(analyzer, "run_tool", side_effect=observations(codes)):
            result = analyzer.inspect_image(Path("synthetic.img"))
        self.assertEqual(result["status"], expected)
        self.assertEqual(len(result["observations"]), 3)

    def test_raw_filesystem_without_partition_table(self):
        self.verify_status([1, 0, 0], "completed")

    def test_partition_table_without_readable_filesystem(self):
        self.verify_status([0, 1, 1], "partial")

    def test_partition_discovered_but_not_yet_examined(self):
        self.verify_status([0, 0, 0], "partial")

    def test_unreadable_image(self):
        self.verify_status([1, 1, 1], "failed")

    def test_partition_check_timeout(self):
        self.verify_status([None, 0, 0], "partial")

    def test_tools_unavailable(self):
        with patch.object(analyzer.shutil, "which", return_value=None):
            self.assertEqual(analyzer.inspect_image(Path("synthetic.img"))["status"], "unavailable")
