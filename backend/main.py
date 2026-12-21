"""First working milestone: health, evidence intake and read-only inspection."""
import json
import os
import shutil
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse
from backend.core.evidence import save_evidence
from backend.modules.disk.analyzer import inspect_image, verify_hash, TOOLS

app = FastAPI(title="DFIR Intelligence Hub", version="0.1.0")
DATA = Path(os.getenv("DFIR_DATA", "data"))
STATIC = Path(__file__).parent / "static"

@app.get("/")
def home():
    return FileResponse(STATIC / "index.html")

@app.get("/api/health")
def health():
    return {"status": "ok", "version": app.version, "module": "disk",
            "tools": {tool: bool(shutil.which(tool)) for tool in TOOLS},
            "agent": "not_implemented"}

@app.post("/api/disk/analyze")
def analyze(file: UploadFile = File(...)):
    try:
        evidence = save_evidence(file.file, file.filename or "", DATA / "evidence")
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    path = evidence.pop("path")
    analysis = inspect_image(path)
    result = {"evidence": evidence, "analysis": analysis,
              "integrity_verified": verify_hash(path, evidence["sha256"]),
              "created_at": datetime.now(timezone.utc).isoformat()}
    report_dir = DATA / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / (evidence["id"] + ".json")).write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    return result
