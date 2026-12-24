"""Local, operator-selected evidence acquisition. Never execute source content."""
import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

LOGS = ("Security.evtx", "System.evtx", "Microsoft-Windows-Windows Defender%4Operational.evtx",
        "Microsoft-Windows-PowerShell%4Operational.evtx", "Windows PowerShell.evtx")


def now():
    return datetime.now(timezone.utc).isoformat()


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def fingerprint(item):
    return hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()


def record(case, action, details):
    entries = case["custody"]
    row = dict(at=now(), actor=case["operator"], action=action, details=details,
               previous=entries[-1]["hash"] if entries else None)
    entries.append({**row, "hash": fingerprint(row)})


def preserve(case, folder, stream, source, kind):
    key = f"E{len(case['artifacts'])+1:03}"
    path = folder / key
    h = hashlib.sha256()
    start = now()
    with path.open("xb") as target:
        while block := stream.read(1024 * 1024):
            h.update(block)
            target.write(block)
    path.chmod(0o400)
    if digest(path) != h.hexdigest():
        raise ValueError("Evidence copy mismatch")
    item = dict(id=key, source=source, kind=kind, sha256=h.hexdigest(),
                bytes=path.stat().st_size, acquired=start)
    if "intake" in case:
        item.update(case_id=case["intake"]["case_id"], investigator=case["operator"],
                    method=case["intake"]["mode"],filename=Path(source).name,
                    storage=key, verification="SHA-256 read-back matched",role="extracted artifact")
    case["artifacts"].append(item)
    record(case, "Captured and read back", item)


def validate(folder):
    case = json.loads((folder / "manifest.json").read_text())
    prev = None
    for entry in case["custody"]:
        payload = {k: v for k, v in entry.items() if k != "hash"}
        if entry["previous"] != prev or fingerprint(payload) != entry["hash"]:
            raise ValueError("Custody chain mismatch")
        prev = entry["hash"]
    if not prev or not case["artifacts"]:
        raise ValueError("Empty acquisition")
    captured = [e["details"] for e in case["custody"] if e["action"] == "Captured and read back"]
    if captured != case["artifacts"] or case["custody"][-1]["details"] != fingerprint(
            {k: v for k, v in case.items() if k != "custody"}):
        raise ValueError("Manifest mismatch")
    for i, item in enumerate(captured, 1):
        if item["id"] != f"E{i:03}" or digest(folder / item["id"]) != item["sha256"]:
            raise ValueError("Evidence digest mismatch")
    return case


def windows(case, folder, first, expected, index):
    from dissect.evidence.ewf import EWF
    from dissect.volume.disk import Disk
    from dissect.ntfs import NTFS
    from dissect.ntfs.exceptions import FileNotFoundError as NTFSNotFound
    if first.suffix.lower() != ".e01":
        raise ValueError("Select the first E01 segment")
    paths = sorted(p for p in first.parent.iterdir() if p.stem.lower() == first.stem.lower()
                   and re.fullmatch(r"\.[eE]\d\d", p.suffix))
    if [int(p.suffix[2:]) for p in paths] != list(range(1, len(paths)+1)):
        raise ValueError("Missing segment")
    def stats():
        return [(p.stat().st_size, p.stat().st_mtime_ns) for p in paths]
    before = stats()
    image = EWF(paths)
    stream = image.open()
    h = hashlib.sha256()
    size = 0
    while block := stream.read(4 * 1024 * 1024):
        h.update(block)
        size += len(block)
        if size % (4 * 1024**3) == 0:
            print(size // 1024**3, "GiB verified so far", flush=True)
    if size != stream.size or h.hexdigest() != expected.lower():
        raise ValueError("Logical image size or SHA-256 mismatch")
    stream.seek(0)
    disk = Disk(stream)
    case["image"] = dict(name=first.name, sha256=h.hexdigest(), size=size, segments=len(paths),
                         partition=index, partitions=[dict(start=p.offset, bytes=p.size) for p in disk.partitions])
    record(case, "EWF logical SHA-256 matched supplied reference", case["image"])
    if not 1 <= index <= len(disk.partitions):
        raise ValueError("Choose a valid one-based partition")
    fs = NTFS(disk.partitions[index-1].open())
    for name in LOGS:
        try:
            handle = fs.mft.get("Windows\\System32\\winevt\\Logs\\" + name).open()
        except (FileNotFoundError, NTFSNotFound):
            case["limits"].append("Missing " + name)
            continue
        with handle:
            preserve(case, folder, handle, name, "evtx")
    if before != stats():
        raise ValueError("Segment attributes changed during capture")


def acquire(folder, host, operator, files, e01=None, expected=None, partition=3):
    folder.mkdir(parents=True, exist_ok=False)
    case = dict(id=str(uuid4()), host=host, operator=operator, started=now(),
                artifacts=[], custody=[], limits=[])
    record(case, "Local acquisition started", host)
    if e01:
        windows(case, folder, e01, expected, partition)
    for kind, path in files:
        if kind not in ("auth", "zeek", "evtx", "file", "feed") or not path.is_file():
            raise ValueError("Unsupported source")
        before = path.stat()
        with path.open("rb") as stream:
            preserve(case, folder, stream, path.name, kind)
        if path.stat().st_mtime_ns != before.st_mtime_ns or digest(path) != case["artifacts"][-1]["sha256"]:
            raise ValueError("Source changed during capture. Use a stable snapshot.")
    case["finished"] = now()
    record(case, "Acquisition sealed", fingerprint({k:v for k,v in case.items() if k != "custody"}))
    with (folder / "manifest.json").open("x", encoding="utf-8") as f:
        json.dump(case, f, indent=2)
    return validate(folder)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--investigate", action="store_true", help="Examine and report after sealing")
    parser.add_argument("--host", required=True)
    parser.add_argument("--operator", required=True)
    parser.add_argument("--e01", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--partition", type=int, default=3)
    parser.add_argument("--source", nargs=2, action="append", default=[], metavar=("KIND", "FILE"))
    args = parser.parse_args()
    if args.e01 and not re.fullmatch("[a-fA-F0-9]{64}", args.sha256 or ""):
        parser.error("Provide an independently recorded logical SHA-256")
    if not args.e01 and not args.source:
        parser.error("Select evidence sources")
    acquire(args.folder, args.host, args.operator, [(k, Path(p)) for k,p in args.source],
                  args.e01, args.sha256, args.partition)
    if args.investigate:
        from .pipeline import run
        result = run(args.folder)
        print(result["analysis"]["message"])
        print(args.folder / "results" / "report.pdf")
    else:
        print(args.folder / "manifest.json")


if __name__ == "__main__":
    main()
