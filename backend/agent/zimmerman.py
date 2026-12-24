"""Run installed Windows forensic parsers on verified working copies."""
import csv
import os
from pathlib import Path, PurePosixPath
import shutil
import subprocess
import tempfile

from .acquire import digest, now


BINARIES = {
    "EvtxECmd": "EvtxECmd/EvtxECmd.exe",
    "MFTECmd": "MFTECmd.exe",
    "PECmd": "PECmd.exe",
    "AmcacheParser": "AmcacheParser.exe",
    "AppCompatCacheParser": "AppCompatCacheParser.exe",
    "RECmd": "RECmd/RECmd.exe",
    "LECmd": "LECmd.exe",
    "JLECmd": "JLECmd.exe",
}


def tasks(item):
    name = PurePosixPath(item["source"].replace("\\", "/")).name.lower()
    if item["kind"] == "evtx" or name.endswith(".evtx"):
        return [("EvtxECmd", name)]
    if name == "$mft":
        return [("MFTECmd", "$MFT")]
    if name == "$usnjrnl:$j":
        return [("MFTECmd", "$J")]
    if name.endswith(".pf"):
        return [("PECmd", name)]
    if name.endswith(".lnk"):
        return [("LECmd", name)]
    if name.endswith(("automaticdestinations-ms", "customdestinations-ms")):
        return [("JLECmd", name)]
    if name == "amcache.hve":
        return [("AmcacheParser", name)]
    if name in {"system", "software", "default", "ntuser.dat", "usrclass.dat"}:
        matched = [("RECmd", name)]
        if name == "system":
            matched.append(("AppCompatCacheParser", name))
        return matched
    return []


def run(folder, results, case, install, progress=None):
    folder, results, install = (path.resolve() for path in (folder, results, install))
    groups = {}
    for item in case["artifacts"]:
        for tool, name in tasks(item):
            groups.setdefault(tool, []).append((item, name))
    if not groups:
        return []
    output = results / "zimmerman"
    output.mkdir()
    summaries = []
    for tool, inputs in groups.items():
        binary = install / BINARIES[tool]
        entry = dict(tool=tool, started=now(), evidence=[x["id"] for x, _ in inputs], exports=[])
        target = output / tool
        target.mkdir()
        if progress:
            progress(tool)
        try:
            execute(folder, target, binary, tool, inputs, entry, case["artifacts"])
        except (OSError, ValueError, csv.Error, subprocess.SubprocessError) as exc:
            entry.update(status="error", reason=type(exc).__name__ + ": " + str(exc)[:350])
        entry["finished"] = now()
        summaries.append(entry)
    return summaries


def execute(folder, target, binary, tool, inputs, entry, artifacts):
    if not binary.is_file():
        entry.update(status="unavailable", reason="Executable missing")
        return
    extra = []
    if tool == "RECmd":
        batch = binary.parent / "BatchExamples" / "BasicSystemInfo.reb"
        if not batch.is_file():
            entry.update(status="unavailable", reason="BasicSystemInfo.reb missing")
            return
        extra = ["--bn", str(batch), "--nl", "false"]
        entry["batch_sha256"] = digest(batch)
    needed = sum(item["bytes"] for item, _ in inputs)
    if needed + 1024**3 > shutil.disk_usage(target).free:
        entry.update(status="error", reason="Insufficient free space for working copies")
        return
    entry["executable_sha256"] = digest(binary)
    # Use one invocation per artifact for parsers that expect a single file.
    single = tool in {"MFTECmd", "AmcacheParser", "AppCompatCacheParser"}
    runs = [[item] for item in inputs] if single else [inputs]
    registry = {"RECmd", "AmcacheParser", "AppCompatCacheParser"}
    by_source = {item["source"].lower(): item for item in artifacts}
    entry["runs"] = []
    for index, batch in enumerate(runs, 1):
        export = target / str(index)
        export.mkdir()
        detail = dict(inputs={}, exports=[])
        entry["runs"].append(detail)
        with tempfile.TemporaryDirectory(prefix="input-", dir=target) as directory:
            working = Path(directory)
            for artifact, name in batch:
                item_path = working / artifact["id"] / name
                item_path.parent.mkdir()
                shutil.copyfile(folder / artifact["id"], item_path)
                if digest(item_path) != artifact["sha256"]:
                    raise ValueError("Working copy digest mismatch")
                detail["inputs"][str(item_path.relative_to(working))] = artifact["id"]
                if tool in registry:
                    for suffix in (".LOG", ".LOG1", ".LOG2"):
                        companion = by_source.get(artifact["source"].lower() + suffix.lower())
                        if companion is None:
                            continue
                        log_path = item_path.with_name(name + suffix)
                        shutil.copyfile(folder / companion["id"], log_path)
                        if digest(log_path) != companion["sha256"]:
                            raise ValueError("Registry transaction log digest mismatch")
                        detail["inputs"][str(log_path.relative_to(working))] = companion["id"]
            selection = item_path if single else working
            with (export / "tool.log").open("wb") as log:
                completed = subprocess.run(
                    [str(binary), "-f" if single else "-d", str(selection), "--csv", str(export), *extra],
                    cwd=binary.parent, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                    timeout=600, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            detail["exit_code"] = completed.returncode
        for result in sorted(export.rglob("*.csv")):
            with result.open(encoding="utf-8-sig", errors="replace", newline="") as handle:
                rows = csv.reader(handle)
                header = next(rows, [])
                count = sum(bool(row) for row in rows)
            summary = dict(path=result.relative_to(target.parent.parent).as_posix(),
                           sha256=digest(result), rows=count, columns=header)
            detail["exports"].append(summary)
            entry["exports"].append(summary)
    completed_runs = [item for item in entry["runs"] if item["exit_code"] == 0 and item["exports"]]
    entry["status"] = "parsed" if len(completed_runs) == len(runs) else "partial" if completed_runs else "no_export"
