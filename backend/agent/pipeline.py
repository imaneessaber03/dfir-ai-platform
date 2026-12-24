"""Run a sealed, single-asset investigation offline and export a review bundle."""
import argparse
from ipaddress import ip_address
import hashlib
import json
from pathlib import Path
from .acquire import validate, now, digest
from .examine import examine
from .investigate import investigate, seconds
from .report import render


def run(folder, output=None, planner=None, zimmerman_tools=None, tool_progress=None):
    case = validate(folder)
    trace = [{"at":now(), "step":"Manifest and preserved hashes validated"}]
    events, stats, feed = examine(case, folder)
    trace.append({"at":now(), "step":"UTC normalization", "selected":len(events)})
    from .pivots import correlate_changes
    correlate_changes(case,folder,events,trace,planner)
    analysis = investigate(events, feed)
    if any(e["kind"]=="clear" for e in events):
        volumes={e["source"].split("/")[0] for e in events if e["kind"]=="clear" and "/" in e["source"]}
        checks=[]
        for token in ("WEVTUTIL", "/SYSTEM", "$MFT", "$USNJRNL", "AMCACHE"):
            refs=[a["id"] for a in case["artifacts"] if token in a["source"].upper() and (not volumes or a["source"].split("/")[0] in volumes)]
            checks.append({"check":token,"evidence":refs,"status":"preserved" if refs else "unavailable"})
        analysis["follow_up"]=checks
        trace.append({"at":now(),"step":"Log-clear pivot: complementary artifact coverage", "checks":checks})
        analysis["actions"].insert(1,("P0 / Cross-check","Review Prefetch, SYSTEM, Amcache, MFT and USN. "
            +" ".join(c["check"]+": "+(", ".join(c["evidence"][:4]) or "unavailable")+"." for c in checks)
            +" Presence alone does not establish execution."))
    trace.append({"at":now(), "step":"Correlation and offline enrichment",
                  "findings":len(analysis["findings"]), "feed_entries":len(feed)})
    refs = {ref for f in analysis["findings"] for ref in f["references"]}
    highlights = [e for e in events if e["reference"] in refs]
    if not highlights:
        highlights = events[:50]
    if not refs.issubset({e["reference"] for e in events} | {line for _,line in feed.values()}):
        raise ValueError("Unresolved evidence reference")
    image = case.get("image")
    verification = ("The logical EWF stream matched the supplied SHA-256 before extraction. "
                    "NTFS partition "+str(image["partition"])+" was read using Dissect. "
                    if image and "partition" in image else "The displayed SHA-256 identifies the acquisition manifest. ")
    if image and "verification" in image:
        verification = "Logical image SHA-256: "+image["verification"]+". "
    verification += "Artifact copies were checked at collection and before and after examination."
    matches = sum(bool(i["match"]) for i in analysis["indicators"])
    loopback = sum(i["type"] == "ip" and ip_address(i["value"]).is_loopback for i in analysis["indicators"])
    intel = (f"Distinct candidate values: {len(analysis['indicators'])}. "+
             (f"{matches} exact matches against {len(feed)} local feed entries." if feed else
              "No usable intelligence feed supplied. Reputation unknown.")+" No external lookups.")
    if loopback and loopback == len(analysis["indicators"]):
        intel = "Only loopback addresses were observed. No external indicator identified in the selected fields. No external lookups."
    invalid = sum(s["invalid"] for s in stats)
    limits = list(case["limits"])
    limits.extend(t["step"] for t in trace if t["step"].startswith(("Incomplete","USN record limit")))
    if invalid:
        limits.append(f"{invalid} records could not be normalized.")
    if any(s["kind"] == "evtx" for s in case["artifacts"]):
        limits.append("EVTX counts include readable records only. Deleted or skipped records may be absent.")
    limits.append("One host only. No memory analysis, packet reconstruction or automatic remediation.")
    message = f"{len(events)} normalized observations; {len(analysis['findings'])} review findings. "
    message += analysis["findings"][0]["title"]+"." if analysis["findings"] else "No selected rule matched."
    clears = [e for e in events if e["kind"] == "clear"]
    if len(clears) >= 2:
        duration = seconds(clears[-1])-seconds(clears[0])
        message = (f"{len(clears)} Windows log clear events occurred over {duration:.1f} seconds. "
                   f"The review identified {len(analysis['findings'])} findings from {len(events)} normalized observations. "
                   "Confirm authorization and request independent log copies before attribution.")
    validate(folder)
    analysis.update(status="partial" if invalid or case["limits"] or any(t["step"].startswith(("Incomplete","USN record limit")) for t in trace) else "completed", observations=[],
                    events=highlights, stats=stats, message=message, limits=limits,
                    intelligence=intel, operator=case["operator"], started=case["started"], finished=case["finished"],
                    seal=case["custody"][-1]["hash"], artifacts=case["artifacts"],
                    channels={s["id"]+" / "+s["source"]:s["read"] for s in stats},
                    partitions=[dict(start_sector=p["start"]//512,bytes=p["bytes"]) for p in image["partitions"]] if image else [])
    evidence = dict(id=case["id"], name=case["host"], segments=image["segments"] if image else 0,
                    size=image["size"] if image else sum(s["bytes"] for s in case["artifacts"]),
                    sha256=image["sha256"] if image else digest(folder/"manifest.json"))
    trace.append({"at":now(), "step":"Artifact copies verified after examination; advisory plan generated"})
    report = dict(trace=trace, kind="incident", evidence=evidence, analysis=analysis, verification=verification,
                  integrity_verified=not image or image.get("verification")!="Calculated only", created_at=now(), custody=case["custody"],
                  image=image, manifest_sha256=digest(folder/"manifest.json"))
    report["intake"]=case.get("intake")
    if case.get("intake"):
        report["processing_history"]=[{"at":row["at"],"action":row["action"]} for row in case["custody"]]+trace
    results = folder/(output or "results")
    results.mkdir(exist_ok=False)
    if zimmerman_tools is not None:
        from .zimmerman import run as parse_with_zimmerman
        reports = parse_with_zimmerman(folder, results, case, zimmerman_tools, tool_progress)
        report["zimmerman"] = reports
        validate(folder)
    pdf = render(report)
    report["pdf_sha256"] = hashlib.sha256(pdf).hexdigest()
    (results/"normalized.json").write_text(json.dumps(events,indent=2), encoding="utf-8")
    (results/"report.pdf").write_bytes(pdf)
    (results/"report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("--revision",type=int)
    parser.add_argument("--zimmerman-tools", type=Path)
    args = parser.parse_args()
    report = run(args.folder, f"results-{args.revision}" if args.revision else None, zimmerman_tools=args.zimmerman_tools,
                 tool_progress=lambda tool: print(tool, flush=True))
    print(report["evidence"]["id"], report["analysis"]["message"])
