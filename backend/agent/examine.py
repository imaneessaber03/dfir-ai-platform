"""Normalize selected forensic records without retaining command lines or credentials."""
from datetime import datetime, timezone
from ipaddress import ip_address
from pathlib import PureWindowsPath
import json
import re


def utc(value):
    t = datetime.fromisoformat(str(value))
    if t.tzinfo is None:
        raise ValueError("Timestamp missing offset")
    return t.astimezone(timezone.utc).isoformat()


def event(item, record, ts, kind, label, **fields):
    return dict(timestamp=utc(ts), kind=kind, label=label, source=item["source"],
                reference=f"{item['id']}:{record}", fields=fields, raw=json.dumps(fields, sort_keys=True))


def evtx(item, r, ordinal):
    eid = int(r["EventID"])
    channel = r["Channel"]
    record = f"{r['EventRecordID']}@{ordinal}"
    def emit(kind, label, **data):
        return event(item, record, r["TimeCreated_SystemTime"], kind, label, event_id=eid, **data)
    if (channel, eid) in {("Security", 1102), ("System", 104)} and r["Provider_Name"] == "Microsoft-Windows-Eventlog":
        return emit("clear", channel + " log cleared", pid=r.get("LogFileCleared_ClientProcessId"), channel=channel)
    if channel == "Security" and eid == 4688:
        image = PureWindowsPath(r.get("NewProcessName", "")).name.lower()
        return emit("process", "Process started", image=image, pid=r.get("NewProcessId"),
                    parent=PureWindowsPath(r.get("ParentProcessName", "")).name.lower(), ppid=r.get("ProcessId"))
    if channel == "Security" and eid in (4624, 4625):
        return emit("success" if eid == 4624 else "failure", "Logon accepted" if eid == 4624 else "Logon failed",
                    ip=r.get("IpAddress"), logon_type=r.get("LogonType"))
    if channel == "System" and eid == 7045:
        return emit("service", "Service installed", name=r.get("ServiceName"))
    if channel == "Microsoft-Windows-Windows Defender/Operational":
        if eid in (1116, 1117):
            return emit("detection" if eid == 1116 else "response",
                        "Defender detection" if eid == 1116 else "Defender action",
                        detection=r.get("Detection ID"), threat=r.get("Threat Name"), error=r.get("Error Code"))
        if eid == 5001:
            return emit("disabled", "Real-time protection disabled")
    if channel == "Microsoft-Windows-PowerShell/Operational" and eid == 4104:
        if "atomicredteam" in r.get("ScriptBlockText", "").lower():
            return emit("lab", "Atomic Red Team reference in script block")
    return None


def parse_line(item, line, number):
    if item["kind"] == "auth":
        match = re.search(r"\b(Failed|Accepted) (?:password|publickey) for .*? from (\S+)", line)
        if match and "sshd" in line:
            failed = match[1] == "Failed"
            return event(item, number, line.split()[0], "failure" if failed else "success",
                         "SSH authentication failed" if failed else "SSH authentication accepted",
                         ip=str(ip_address(match[2])))
        return None
    obj = json.loads(line)
    fields = {}
    for key, alias in [("id.orig_h","src"), ("id.resp_h","ip"), ("query","domain"),
                       ("host","domain"), ("url","url"), ("sha256","sha256")]:
        value = obj.get(key)
        if value and isinstance(value, str) and len(value) <= 512:
            if alias == "url":
                value = value.split("?")[0].split("#")[0]
                if "@" in value:
                    continue
            fields[alias] = value
    if fields:
        ts = datetime.fromtimestamp(float(obj["ts"]), timezone.utc)
        return event(item, number, ts, "network", "Network observation", **fields)


def examine(case, folder):
    events, stats, feed = [], [], {}
    for item in case["artifacts"]:
        kind = item["kind"]
        stat = dict(id=item["id"], source=item["source"], read=0, selected=0, invalid=0)
        stats.append(stat)
        with (folder / item["id"]).open("rb") as stream:
            if kind == "file":
                events.append(event(item, 1, item["acquired"], "file", "File acquired", sha256=item["sha256"]))
                stat.update(read=1, selected=1)
                continue
            if kind == "evtx":
                from dissect.eventlog.evtx import Evtx
                try:
                    records = Evtx(stream)
                except Exception:
                    stat["invalid"] += 1
                    continue
            else:
                records = stream
            def readable():
                try:
                    yield from records
                except Exception:
                    stat["invalid"] += 1
            for i, record in enumerate(readable(), 1):
                stat["read"] += 1
                try:
                    if kind == "evtx":
                        row = evtx(item, {k: str(v) for k,v in record.items()}, i)
                    elif kind == "feed":
                        key, value, attribution = record.decode().strip().split("\t", 2)
                        if key not in ("ip","domain","url","sha256") or not attribution:
                            raise ValueError()
                        feed[(key, normalize(key,value))] = (attribution[:160], f"{item['id']}:{i}")
                        continue
                    else:
                        row = parse_line(item, record.decode(), i)
                    if row:
                        events.append(row)
                        stat["selected"] += 1
                except (ValueError, KeyError, IndexError, TypeError, OSError, OverflowError, AttributeError):
                    stat["invalid"] += 1
    return sorted(events, key=lambda x:x["timestamp"]), stats, feed


def normalize(key, value):
    if key == "ip":
        return str(ip_address(value))
    if key == "domain":
        return value.lower().rstrip(".")
    if key == "sha256":
        if not re.fullmatch("[0-9a-fA-F]{64}", value):
            raise ValueError()
        return value.lower()
    return value


def enrich(events, feed):
    indicators = {}
    for row in events:
        for key, value in row["fields"].items():
            if key not in ("src","ip","domain","url","sha256") or not value:
                continue
            key = "ip" if key == "src" else key
            try:
                val = normalize(key,value)
            except ValueError:
                continue
            source, line = feed.get((key,val), (None,None))
            item = indicators.setdefault((key,val), dict(type=key, value=val, match=source,
                                                         feed_ref=line, references=[]))
            item["references"].append(row["reference"])
    return list(indicators.values())
