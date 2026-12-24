"""Explicit local Docker transfer of the reviewed report pair only."""
from hashlib import sha256
import argparse
import json
from pathlib import Path
import subprocess
from uuid import UUID, uuid5

from .acquire import digest, validate

WRITE = """
from pathlib import Path
import sys,os,hashlib
directory=Path(os.environ.get('DFIR_DATA','data'))/'reports'
directory.mkdir(parents=True,exist_ok=True)
path=directory/sys.argv[1]
data=sys.stdin.buffer.read()
if hashlib.sha256(data).hexdigest()!=sys.argv[2]:
    raise ValueError('Transfer failed')
if path.exists():
    if path.read_bytes()!=data:
        raise FileExistsError('Conflicting report')
else:
    with path.open('xb') as stream:
        stream.write(data)
"""


def transfer(folder, revision=None, separate=False):
    if separate and not revision:
        raise ValueError("Select a numbered report revision")
    case = validate(folder)
    results = folder/(f"results-{revision}" if revision else "results")
    data = (results/"report.json").read_bytes()
    report = json.loads(data)
    pdf = (results/"report.pdf").read_bytes()
    key = str(UUID(case["id"]))
    if (report["evidence"]["id"] != key or report["kind"] != "incident"
            or report["manifest_sha256"] != digest(folder/"manifest.json")
            or sha256(pdf).hexdigest() != report["pdf_sha256"]):
        raise ValueError("Report bundle does not match the acquisition")
    if separate:
        key = str(uuid5(UUID(case["id"]), f"dfir-report-revision-{revision}"))
        report["revision"] = revision
        report["evidence"]["acquisition_id"] = case["id"]
        report["evidence"]["id"] = key
        report["evidence"]["name"] += f" (revision {revision})"
        data = json.dumps(report, indent=2).encode("utf-8")
    for suffix, payload in ((".pdf", pdf), (".json", data)):
        subprocess.run(["docker", "compose", "exec", "-T", "app", "python", "-c", WRITE,
                        key+suffix, sha256(payload).hexdigest()], input=payload, check=True)
    print("http://127.0.0.1:8000/?report="+key)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument('--revision',type=int)
    parser.add_argument("--separate", action="store_true", help="Publish a revision alongside the original report")
    args = parser.parse_args()
    transfer(args.folder,args.revision,args.separate)
