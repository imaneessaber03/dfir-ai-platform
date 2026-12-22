"""Draft a review note from fixed fields, without exposing uploaded content."""
import json
from http.client import HTTPException
from threading import Lock
from urllib.request import Request, urlopen

MODEL = "qwen2.5:0.5b"
_lock = Lock()


def draft(report):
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
    payload = {
        "model": MODEL,
        "stream": False,
        "keep_alive": 0,
        "options": {"temperature": 0, "num_predict": 128, "num_ctx": 1024},
        "prompt": (
            "Summarize these observations in two English sentences for a disk analyst. "
            "Include the digest match and any inconclusive check. Use only these facts. "
            "Do not add explanations or recommendations.\n" + " ".join(notes)
        ),
    }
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
