"""Deterministic correlation and incident decision support. No response executors."""
from collections import defaultdict, deque
from datetime import datetime
from .examine import enrich


def seconds(x):
    return datetime.fromisoformat(x["timestamp"]).timestamp()


def pid(value):
    try:
        return int(str(value), 0)
    except ValueError:
        return None


def investigate(events, feed):
    findings = []
    processes, detections = {}, {}
    failures = defaultdict(deque)
    indicators = enrich(events, feed)

    def add(title, confidence, severity, refs, technique=None):
        findings.append(dict(id=f"F{len(findings)+1:02}", title=title, confidence=confidence,
                             severity=severity, references=refs, technique=technique))
    for ev in events:
        kind, f, ref = ev["kind"], ev["fields"], ev["reference"]
        ident = pid(f.get("pid"))
        if kind == "process" and ident:
            processes[ident] = ev
        elif kind == "clear":
            proc = processes.get(ident)
            refs = [ref]
            title = ev["label"]
            if proc and 0 <= seconds(ev)-seconds(proc) <= 2:
                refs.append(proc["reference"])
                title += f" (client PID {ident}, {proc['fields']['image']}, parent PID {proc['fields']['ppid']})"
            add(title, "High", "High", refs, "T1685.005")
        elif kind == "detection":
            if f["detection"]:
                detections[f["detection"]] = ev
            add("Defender recorded a detection: " + str(f["threat"]), "High", "Medium", [ref])
        elif kind == "response" and f["detection"] in detections:
            match = detections[f["detection"]]
            status = "reported success" if f["error"] == "0x00000000" else "requires verification"
            add("Defender action for the same detection ID " + status, "High", "Low",
                [match["reference"], ref])
        elif kind == "disabled":
            add("Real-time scanning disabled at the recorded time", "High", "Medium", [ref])
        elif kind == "lab" and not any(row["title"].startswith("Simulation") for row in findings):
            add("Simulation framework referenced; execution unconfirmed", "Medium", "Low", [ref])
        elif kind in ("failure","success") and f.get("ip") not in (None,"","-","None"):
            key = (f["ip"], "event_id" in f)
            queue = failures[key]
            while queue and seconds(ev)-seconds(queue[0]) > 300:
                queue.popleft()
            if kind == "failure":
                queue.append(ev)
            else:
                if len(queue) >= 5:
                    add("Repeated failed logons followed by success from the same IP within five minutes",
                        "Medium", "Medium", [e["reference"] for e in list(queue)[-5:]]+[ref], "T1110.001")
                queue.clear()
    # Only correlate within one declared asset, with independent input sources.
    accepted = {}
    for row in events:
        f = row["fields"]
        if row["kind"] == "success" and f.get("ip") not in (None, "None", "-", ""):
            accepted[f["ip"]] = row
        elif row["kind"] == "network":
            for value in dict.fromkeys((f.get("src"), f.get("ip"))):
                origin = accepted.get(value)
                if origin and seconds(row)-seconds(origin) <= 300:
                    add("Network observation shares a logon IP within five minutes; session link unproven",
                        "Low", "Low", [origin["reference"], row["reference"]])
                    del accepted[value]
    mft=[e for e in events if e["kind"]=="mft"]
    if mft:
        add("MFT modification near log clearing; temporal association only","Medium","Low",
            list(dict.fromkeys(r for e in mft[:4] for r in [e["reference"],*e["related"]])))
    changes=[e for e in events if e["kind"]=="journal"]
    if changes:
        add("USN records coincide with log clearing; temporal association only","Medium","Low",
            list(dict.fromkeys(r for e in changes[:4] for r in [e["reference"],*e["related"]])))
    for item in indicators:
        if item["match"]:
            add("Local intelligence match: " + item["type"], "Medium", "Medium",
                [item["references"][0], item["feed_ref"]])
    login_review = any(f["technique"] == "T1110.001" for f in findings)
    rank = max((x["severity"] for x in findings), default="Unrated",
               key=lambda x: {"High":3,"Medium":2,"Low":1}[x])
    findings.sort(key=lambda x: {"High":0,"Medium":1,"Low":2}[x["severity"]])
    clears = [f for f in findings if f["technique"] == "T1685.005"]
    actions = [
        ("P0 / Preserve", "Incident lead: preserve the original acquisition, central logs and endpoint telemetry. Confirm the authorized test window."),
        ("P1 / Contain", "SOC: confirm active risk and business impact. If confirmed, seek explicit owner approval before isolating the host or blocking a validated indicator."),
        ("P2 / Eradicate", "Endpoint team: verify alerts and persistence against the approved baseline. Obtain approval before removing confirmed artifacts."),
        ("P3 / Recover", "System owner: validate protection, log delivery and clean backups. Obtain approval before restoration or reconnection; monitor for recurrence."),
        ("P4 / Improve", "Incident lead: document missing evidence, validate alert coverage and test central log retention.")
    ]
    if clears:
        actions[0] = ("P0 / Preserve", "SOC: request off-host Security and System logs around the recorded clear events. Preserve process lineage and confirm the authorized exercise window.")
    elif login_review:
        actions[0] = ("P0 / Validate", "Identity team: compare source IP, account, NAT and MFA records. Confirm whether the user recognizes the successful session.")
    elif not findings:
        actions[1] = ("P1 / Validate", "No containment indicated by the selected rules. Verify evidence coverage before closing the case.")
    return dict(findings=findings, indicators=indicators, severity=rank, actions=actions,
                classification="Audit trail loss" if clears else "Observations for review" if findings else "Insufficient evidence",
                impact="Local audit visibility reduced. Extent of loss unknown." if clears else "No impact established by these rules.",
                hypothesis=("Authorized exercise and unauthorized activity remain alternatives. Check the exercise record before attribution."
                            if any(e["kind"]=="lab" for e in events) else "Authorization and intent remain unknown."),
                root_cause="Initial access, root cause, lateral movement and data loss are not established.",
                execution="Advisory only. No action executed. Disruptive changes require explicit human authorization.")
