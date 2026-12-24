import json
import tempfile
import unittest
from pathlib import Path
from backend.agent.acquire import acquire, validate
from backend.agent.examine import evtx
from backend.agent.investigate import investigate
from backend.agent.pipeline import run


class InvestigationTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = self.root / "case"

    def test_full_linux_network_case(self):
        auth = self.root / "auth.log"
        auth.write_text("".join(
            f"2026-10-29T14:00:0{i}+01:00 host sshd[100]: {word} password for lab from 192.0.2.8 port 10 ssh2\n"
            for i, word in enumerate(["Failed"]*5 + ["Accepted"])))
        network = self.root / "dns.json"
        network.write_text('{"ts":1793278810,"id.orig_h":"192.0.2.8","query":"Test.Example."}\n')
        feed = self.root / "intel.tsv"
        feed.write_text("domain\ttest.example\tSynthetic lab feed\n")
        acquire(self.case, "test", "examiner", [("auth", auth), ("zeek",network),("feed",feed)])
        report = run(self.case)
        a = report["analysis"]
        self.assertEqual(a["findings"][0]["technique"], "T1110.001")
        self.assertEqual(a["events"][0]["timestamp"],"2026-10-29T13:00:00+00:00")
        self.assertEqual(a["findings"][1]["references"],["E002:1","E003:1"])
        self.assertTrue((self.case/"results/report.pdf").read_bytes().startswith(b"%PDF"))
        self.assertTrue(report["integrity_verified"])
        self.assertEqual(a["findings"][-1]["references"], ["E001:6","E002:1"])
        self.assertIn("No action executed", a["execution"])

    def test_tampered_artifact(self):
        item = self.root/"file"
        item.write_bytes(b"test")
        acquire(self.case,"lab","test",[("file",item)])
        copy = self.case/"E001"
        copy.chmod(0o600)
        copy.write_bytes(b"changed")
        with self.assertRaises(ValueError):
            run(self.case)
        self.assertFalse((self.case/"results").exists())

    def test_tampered_custody(self):
        source = self.root/"src"
        source.write_text("example")
        acquire(self.case, "test","a",[("file",source)])
        path = self.case/"manifest.json"
        doc = json.loads(path.read_text())
        doc["custody"][0]["actor"]="forged"
        path.write_text(json.dumps(doc))
        with self.assertRaises(ValueError):
            validate(self.case)

    def test_no_assumption_from_malformed_input(self):
        src = self.root/"auth.log"
        src.write_text("Oct 29 sshd: Failed password for test from 192.0.2.2 port 11\n")
        acquire(self.case,"host","test",[("auth",src)])
        result = run(self.case)["analysis"]
        self.assertEqual(result["status"],"partial")
        self.assertEqual(result["severity"],"Unrated")

    def test_pid_and_time_match(self):
        item = {"id":"E001","source":"Security.evtx"}
        base = {"Channel":"Security","EventRecordID":"101","EventID":"4688","TimeCreated_SystemTime":"2026-10-30T01:00:00Z",
                "NewProcessId":"0x10","NewProcessName":"example.exe","ProcessId":"0x4"}
        proc=evtx(item,base,1)
        cleared={**base,"EventRecordID":"102","EventID":"1102","Provider_Name":"Microsoft-Windows-Eventlog",
                 "LogFileCleared_ClientProcessId":"16"}
        for delay,expected in [(1,2),(8,1)]:
            clear=evtx(item,{**cleared,"TimeCreated_SystemTime":f"2026-10-30T01:00:0{delay}Z"},2)
            finding=investigate([proc,clear],{})["findings"][0]
            self.assertEqual(len(finding["references"]),expected)
            self.assertEqual(finding["technique"],"T1685.005")

    def test_detection_match_is_not_assumed(self):
        rows=[dict(kind=k,reference=str(i),fields={"detection":str(i),"threat":"test"})
              for i,k in enumerate(("detection","response"))]
        self.assertEqual(len(investigate(rows,{})["findings"]),1)

    def test_ai_does_not_add_findings_or_send_raw_names(self):
        from unittest.mock import patch
        from backend.agent.summary import prioritize
        findings = [{"id":"F01","title":"private value","confidence":"High","severity":"High","references":["E001:4"]}]
        with patch("backend.agent.summary.generate", return_value={"model":"test","draft":'{"order":["F99"]}'}) as model:
            answer = prioritize({"analysis":{"findings":findings}})
            self.assertNotIn("private value", repr(model.call_args))
            self.assertNotIn("F99",answer["draft"])
            self.assertEqual(answer["facts"]["review_order"],["F01"])
            self.assertIn("rejected",answer["model"])

    def test_incident_api_serves_preserved_bundle(self):
        from unittest.mock import patch
        from fastapi.testclient import TestClient
        from backend import main
        source = self.root/"sample"
        source.write_bytes(b"file")
        acquire(self.case, "test", "reviewer", [("file", source)])
        report = run(self.case)
        key = report["evidence"]["id"]
        target = self.root/"reports"
        target.mkdir()
        for suffix in ("pdf","json"):
            (target / f"{key}.{suffix}").write_bytes((self.case / "results" / f"report.{suffix}").read_bytes())
        url = "/api/reports/" + key
        with patch.object(main,"DATA",self.root), TestClient(main.app) as client:
            self.assertEqual(client.get(url+"/context").json()["events"][0]["kind"], "file")
            self.assertEqual(client.get(url+"/pdf").content, (target / f"{key}.pdf").read_bytes())
            self.assertEqual(client.get(url).json()["kind"],"incident")
            self.assertEqual(client.get("/api/reports").json()["items"][0]["id"],key)
