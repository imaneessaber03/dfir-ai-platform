import unittest
from backend.core.timeline import timeline


class TimelineTests(unittest.TestCase):
    def test_order_and_sources(self):
        output = ("Last Written: 2026-12-22 12:00:00 (UTC)\n"
                  "Last Checked at: 2026-12-21 12:00:00 (UTC)\n"
                  "Last Mounted: empty\nCreated: 2026-02-30 12:00:00 (UTC)\n"
                  "Last Written: 2026-12-20 12:00:00 (EST)")
        row = {"tool": "fsstat", "returncode": 0, "output": output}
        events = timeline({"analysis": {"observations": [dict(row, tool="fls"), row]}})
        self.assertEqual([item["line"] for item in events], [2, 1])
        self.assertEqual(events[0]["source"], "analysis.observations[1].output")

    def test_failed_inspection(self):
        row = {"tool": "fsstat", "returncode": 1, "output": "Last Written: 2026-12-22 12:00:00 (UTC)"}
        self.assertEqual(timeline({"analysis": {"observations": [row]}}), [])
