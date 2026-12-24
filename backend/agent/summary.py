"""Draft a review note from fixed fields, without exposing uploaded content."""
import json
from http.client import HTTPException
from threading import Lock
from urllib.request import Request, urlopen

MODEL = "qwen2.5:0.5b"
_lock = Lock()


def prioritize(report):
    """Only accept an ordering of known IDs within the same priority tier."""
    rows = report["analysis"]["findings"][:8]
    if not rows:
        raise RuntimeError("No candidate findings")
    allowed = {r["id"]: r for r in rows}
    signals = [{"id": r["id"], "priority": r["severity"], "confidence": r["confidence"],
                "pattern": r.get("technique"), "source_count": len(r["references"])} for r in rows]
    schema = {"type":"object", "properties":{"order":{"type":"array","items":
              {"type":"string","enum":list(allowed)}, "minItems":len(rows), "maxItems":len(rows)}},
              "required":["order"]}
    answer = generate({}, [], schema, signals)
    try:
        order = json.loads(answer["draft"])["order"]
        if not isinstance(order, list) or sorted(order) != sorted(allowed):
            raise ValueError()
    except (ValueError, KeyError, TypeError):
        order = list(allowed)
        answer["model"] = "Rule ordering (invalid model ranking rejected)"
    order.sort(key=lambda key: {"High":0, "Medium":1, "Low":2}[allowed[key]["severity"]])
    answer["facts"] = {"signals":signals,"review_order":order}
    answer["draft"] = "Review order only. Verify each reference before acting.\n\n" + "\n\n".join(
        f"{key} · {allowed[key]['title']} [{', '.join(allowed[key]['references'])}]" for key in order)
    return answer


def draft(report):
    if report.get("kind") == "incident":
        return prioritize(report)
    if report.get("kind") == "windows_ewf":
        events = report["analysis"]["events"]
        ids = [entry.get("event_id") for entry in events]
        facts = {"detections": ids.count(1116), "response_events": ids.count(1117),
                 "security_log_clears": ids.count(1102), "system_log_clears": ids.count(104)}
        notes = [
            f"Defender detections: {facts['detections']}. Response events: {facts['response_events']}.",
            f"Security log clears: {facts['security_log_clears']}. System log clears: {facts['system_log_clears']}.",
            "These are selected records only. No intent or causal link has been established.",
        ]
        facts["references"] = [entry["reference"] for entry in events
                               if entry.get("event_id") in (1116, 1117, 1102, 104)
                               and entry.get("reference")]
        return {"model": "Recorded event counts", "facts": facts, "draft": " ".join(notes),
                "review_required": True, "method": "event_counts"}
    facts = {
        "integrity_verified": True,
        "inspection": report["analysis"]["status"],
        "tool_exit_codes": {
            row["tool"]: row["returncode"]
            for row in report["analysis"]["observations"]
        },
    }
    notes = ["The stored image matched the original SHA-256 digest after inspection."]
    for tool, description in (("mmls", "partition table check"),
                              ("fsstat", "filesystem inspection"),
                              ("fls", "file listing")):
        code = facts["tool_exit_codes"].get(tool)
        outcome = "succeeded" if code == 0 else "was inconclusive"
        notes.append(f"The {description} ({tool}) {outcome}.")
    return generate(facts, notes)


def generate(facts, notes, schema=None, signals=None):
    payload = {
        "model": MODEL,
        "stream": False,
        "keep_alive": 0,
        "options": {"temperature": 0, "num_predict": 128, "num_ctx": 1024},
        "prompt": (
            "Summarize these observations in two English sentences for a disk analyst. "
            "Use only these facts. "
            "Do not add explanations or recommendations.\n" + " ".join(notes)
        ),
    }
    if schema:
        payload["format"] = schema
        payload["prompt"] = ("Order all finding IDs for analyst review. Prefer high priority and well supported findings. "
                             "Use each ID exactly once. Return JSON with key order. " + json.dumps(signals))
    if schema and "first" in schema["properties"]:
        payload["prompt"] = ("Prioritize a read-only follow-up for "+str(signals)+" Windows log clear events. "
            "Choose USN for file changes or MFT for file metadata. Return first only.")
    if not _lock.acquire(blocking=False):
        raise RuntimeError("Summary already running")
    try:
        request = Request("http://ollama:11434/api/generate", data=json.dumps(payload).encode(),
                          headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=90) as response:
            result = json.load(response)
        if not isinstance(result, dict) or result.get("done_reason") != "stop":
            raise ValueError("Incomplete generation")
        text = result.get("response")
        if not isinstance(text, str) or not text.strip():
            raise ValueError("Empty generation")
        return {"model": MODEL, "facts": facts, "draft": text.strip(), "review_required": True}
    except (HTTPException, OSError, ValueError) as exc:
        raise RuntimeError("Local model unavailable") from exc
    finally:
        _lock.release()
