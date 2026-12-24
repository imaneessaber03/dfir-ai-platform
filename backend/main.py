"""API for service health, evidence intake and read-only disk inspection."""
import json
import os
import shutil
import sqlite3
from hashlib import sha256
from contextlib import closing
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, Field
from backend.core.timeline import timeline
from datetime import datetime, timezone
from pathlib import Path
from uuid import UUID
from backend.agent.summary import draft

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, Response
from backend.core.reporting import case_pdf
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
            "agent": "optional_local_summary"}


@app.get("/api/reports/{evidence_id}")
def read_report(evidence_id: UUID):
    path = DATA / "reports" / f"{evidence_id}.json"
    if not path.is_file():
        raise HTTPException(404, "Report not found.")
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        if report["evidence"]["id"] != str(evidence_id):
            raise HTTPException(409, "Report identity mismatch.")
    except (ValueError, KeyError, TypeError) as exc:
        raise HTTPException(409, "Invalid report.") from exc
    return report


@app.get("/api/reports")
def history():
    rows = []
    skipped = 0
    for path in (DATA / "reports").glob("*.json"):
        try:
            r = read_report(UUID(path.stem))
            rows.append({"id": r["evidence"]["id"], "name": r["evidence"]["name"],
                         "created_at": r["created_at"], "status": r["analysis"]["status"],
                         "verified": r["integrity_verified"]})
        except (ValueError, TypeError, KeyError, HTTPException, OSError):
            skipped += 1
    return {"items": sorted(rows, key=lambda row: row["created_at"], reverse=True),
            "skipped": skipped}


@app.get("/api/reports/{evidence_id}/pdf")
def export_pdf(evidence_id: UUID):
    report = read_report(evidence_id)
    if report.get("kind") in ("windows_ewf", "incident"):
        path = DATA / "reports" / f"{evidence_id}.pdf"
        if not path.is_file():
            raise HTTPException(404, "Imported PDF not found.")
        content = path.read_bytes()
        if sha256(content).hexdigest() != report.get("pdf_sha256"):
            raise HTTPException(409, "PDF digest mismatch.")
    else:
        content = case_pdf(report)
    return Response(content, media_type="application/pdf",
                    headers={"Content-Disposition": f'attachment; filename="dfir-{evidence_id}.pdf"',
                             "Cache-Control": "no-store"})


def review_db():
    DATA.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DATA / "reviews.sqlite3")
    db.execute("""CREATE TABLE IF NOT EXISTS drafts (
        id TEXT PRIMARY KEY, evidence TEXT NOT NULL, body TEXT NOT NULL,
        decision TEXT, note TEXT, reviewed_at TEXT)""")
    return db


class Review(BaseModel):
    decision: Literal["accepted", "rejected", "needs_revision"]
    note: str = Field(min_length=1, max_length=1500)


@app.get("/api/reports/{evidence_id}/context")
def context(evidence_id: UUID):
    report = read_report(evidence_id)
    with closing(review_db()) as db:
        rows = db.execute("""SELECT body, decision, note, reviewed_at FROM drafts
            WHERE evidence=? ORDER BY rowid DESC""", (str(evidence_id),))
        drafts = [{**json.loads(body), "decision": decision, "note": note,
                   "reviewed_at": stamp, "review_required": decision is None}
                  for body, decision, note, stamp in rows]
    events = (report["analysis"]["events"] if report.get("kind") in ("windows_ewf", "incident")
              else timeline(report))
    return {"events": events, "drafts": drafts}


@app.post("/api/reports/{evidence_id}/reviews/{draft_id}")
def review(evidence_id: UUID, draft_id: UUID, entry: Review):
    read_report(evidence_id)
    if not entry.note.strip():
        raise HTTPException(422, "Explain the review decision.")
    with closing(review_db()) as db, db:
        changed = db.execute("""UPDATE drafts SET decision=?, note=?, reviewed_at=?
            WHERE id=? AND evidence=? AND decision IS NULL""",
            (entry.decision, entry.note.strip(), datetime.now(timezone.utc).isoformat(),
             str(draft_id), str(evidence_id)))
        if not changed.rowcount:
            raise HTTPException(409, "Unknown or already reviewed draft.")
    return {"saved": True}


@app.post("/api/reports/{evidence_id}/summary")
def summarize(evidence_id: UUID):
    report = read_report(evidence_id)
    if report["integrity_verified"] is not True:
        raise HTTPException(409, "Report identity or integrity check failed.")
    if report["analysis"]["status"] not in ("completed", "partial"):
        raise HTTPException(409, "No readable results to summarize.")
    try:
        result = {"evidence_id": str(evidence_id), **draft(report),
                  "draft_id": str(uuid4()), "generated_at": datetime.now(timezone.utc).isoformat()}
    except RuntimeError as exc:
        raise HTTPException(503, "Local model busy or unavailable. The original report is unchanged.") from exc
    with closing(review_db()) as db, db:
        db.execute("INSERT INTO drafts(id, evidence, body) VALUES (?, ?, ?)",
                   (result["draft_id"], str(evidence_id), json.dumps(result)))
    return result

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


@app.post("/api/examination-order")
def examination_order(clears: int):
    from backend.agent.summary import generate
    if not 1 <= clears <= 1000000:
        raise HTTPException(400,"Invalid event count")
    schema={"type":"object","properties":{"first":{"type":"string","enum":["USN","MFT"]}},
            "required":["first"]}
    try:
        choice=json.loads(generate({},[],schema,clears)["draft"])["first"]
        if choice not in ("MFT","USN"):
            raise ValueError()
        return {"first":choice}
    except (RuntimeError,ValueError,KeyError,TypeError) as exc:
        raise HTTPException(503,"Planner unavailable") from exc
