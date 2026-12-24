"""Single-operator, loopback-only acquisition companion for the Docker UI."""
import json
import os
import platform
import subprocess
import sys
import threading
import time
import urllib.request
from datetime import date
from pathlib import Path
from uuid import uuid4, UUID

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, ConfigDict
from typing import Literal
from .agent.acquire import now, record, fingerprint, validate
from .agent.images import inventory, read_image
from .agent.pipeline import run
from .agent.publish_local import transfer

ORIGIN="http://127.0.0.1:8000"
ROOT=Path(os.environ.get("DFIR_IMAGES","datasets")).resolve()
CASES=Path(os.environ.get("DFIR_CASES","data/acquisitions")).resolve()
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
lock=threading.Lock()
active={}
status_lock=threading.Lock()


@app.middleware("http")
async def guard(request:Request,call_next):
    if (request.headers.get("host")!="127.0.0.1:8765" or request.headers.get("origin")!=ORIGIN or
        (request.method!="OPTIONS" and request.headers.get("x-dfir")!="dashboard")):
        return JSONResponse({"detail":"Local dashboard required"},403)
    return await call_next(request)


app.add_middleware(CORSMiddleware,allow_origins=[ORIGIN],allow_methods=["GET","POST"],
                   allow_headers=["X-DFIR","Content-Type"])


class Intake(BaseModel):
    model_config=ConfigDict(str_strip_whitespace=True,extra="forbid")
    name:str=Field(min_length=1,max_length=90)
    investigator:str=Field(min_length=1,max_length=70)
    description:str=Field(default="",max_length=500)
    date:date
    case_id:str=Field(default="",pattern=r"^[A-Za-z0-9_-]{0,50}$")
    mode:Literal["image","live","physical"]="image"
    source:str=Field(max_length=256)
    reference:str=Field(default="",pattern=r"^(?:[0-9a-fA-F]{64})?$")
    categories:list[str]=Field(default_factory=list,max_length=15)
    confirmation:str=Field(default="",max_length=256)
    authorized:bool=False


picked={}
picker_lock=threading.Lock()


@app.post("/browse")
def browse():
    if not picker_lock.acquire(False):
        raise HTTPException(409,"A selection window is already open")
    try:
        script="""import tkinter as tk
from tkinter.filedialog import askopenfilename
import json
root=tk.Tk()
root.withdraw()
root.attributes('-topmost',True)
print(json.dumps(askopenfilename(parent=root,title='Select forensic evidence',filetypes=[('Disk image','*.E01 *.e01 *.img *.dd *.raw')])))
"""
        result=subprocess.run([sys.executable,"-c",script],capture_output=True,timeout=110)
        if result.returncode:
            raise HTTPException(409,"No native desktop picker available. Use a listed image.")
        value=json.loads(result.stdout)
        if not value:
            return None
        selected=Path(value)
        if not selected.is_absolute() or value.startswith("//"):
            raise HTTPException(400,"Choose a local image")
        from .agent.images import segments
        paths=segments(selected)
        token="selection-"+str(uuid4())
        picked[token]=dict(name=token,filename=selected.name,path=str(selected),size=sum(p.stat().st_size for p in paths),
                           format="EWF" if selected.suffix.lower()==".e01" else "RAW")
        return picked[token]
    except (ValueError,OSError,subprocess.TimeoutExpired) as exc:
        raise HTTPException(409,"Cannot open selection: "+str(exc)) from exc
    finally:
        picker_lock.release()


def available():
    roots=[ROOT]
    if os.getenv("DFIR_EXTRA_IMAGES"):
        roots.append(Path(os.environ["DFIR_EXTRA_IMAGES"]).resolve())
    images={}
    for root in roots:
        for entry in inventory(root):
            if entry["name"] in images:
                raise HTTPException(409,"Duplicate filename in configured image directories")
            images[entry["name"]]=entry
    return {**images,**picked}


@app.get("/sources")
def sources():
    try:
        images=[x for x in available().values() if "filename" not in x]
    except OSError as exc:
        raise HTTPException(409,"Image directory inaccessible") from exc
    return dict(images=images,host=platform.node(),root=str(ROOT),**capabilities())


def capabilities():
    from .agent.devices import configured
    from .agent.imaging import disks
    categories=configured()
    try:
        found=list(disks())
        enabled=os.environ.get("DFIR_ALLOW_IMAGING")=="1"
        note="Choose an offline, read-only source with a stable serial." if enabled else "Imaging disabled by operator configuration."
        return dict(categories=categories,liveNote="" if "RAM capture" in categories else "RAM tool not configured.",
                    disks=[d for d in found if d["eligible"] and enabled],
                    diskNote=note+" Detected: "+(", ".join(
                        f"{d['model']} ({d['id']}, {d['size']} bytes)" for d in found) or "none"))
    except Exception as exc:
        return dict(categories=categories,disks=[],diskNote="Device inventory unavailable: "+type(exc).__name__)


def save(folder,state):
    temp=folder/"status.tmp"
    temp.write_text(json.dumps(state),encoding="utf8")
    with status_lock:
        for attempt in range(10):
            try:
                temp.replace(folder/"status.json")
                return
            except PermissionError:
                if attempt==9:
                    raise
                time.sleep(.05)


@app.get("/jobs/{key}")
def status(key:UUID):
    path=CASES/str(key)/"status.json"
    if not path.is_file():
        raise HTTPException(404,"Unknown job")
    with status_lock:
        state=json.loads(path.read_text(encoding="utf8"))
    if not state["done"] and str(key) not in active:
        state.update(done=True,phase="Interrupted",error="Collector stopped. Retain partial files for review.")
    return state


def worker(req,folder,state):
    key=folder.name
    case=dict(id=key,host=req.name,operator=req.investigator,started=now(),artifacts=[],custody=[],limits=[],
              intake=req.model_dump(mode="json"),collector=platform.node())
    def update(phase,operation,progress,integrity=None):
        if (phase,operation,progress,len(case["artifacts"]))==update.last and not integrity:
            return
        if update.last[:2]!=(phase,operation):
            state["logs"].append(now()+"  "+phase+" / "+operation)
        update.last=(phase,operation,progress,len(case["artifacts"]))
        state.update(phase=phase,operation=operation,progress=progress,count=len(case["artifacts"]),
                     warnings=state["warnings"] if state.get("report") else case["limits"][:30],partitions=case.get("image",{}).get("partitions",[]))
        if integrity:
            state["integrity"]=integrity
        save(folder,state)
    update.last=()
    try:
        record(case,"Acquisition started",case["intake"])
        update("Opening",req.source,0)
        if req.mode=="image":
            read_image(Path(available()[req.source]["path"]),req.reference,case,folder,update)
        else:
            from .agent.devices import collect
            collect(req,case,folder,update)
        if not case["artifacts"]:
            raise ValueError("No readable evidence")
        case["finished"]=now()
        record(case,"Acquisition sealed",fingerprint({k:v for k,v in case.items() if k!="custody"}))
        (folder/"manifest.json").write_text(json.dumps(case,indent=2),encoding="utf8")
        update("Sealing","Read-back and custody checks",76)
        validate(folder)
        update("Investigating","Normalizing evidence and correlating events",82)
        def plan(count):
            request=urllib.request.Request(ORIGIN+"/api/examination-order?clears="+str(count),method="POST")
            with urllib.request.urlopen(request,timeout=95) as response:
                return json.load(response)["first"]
        eztools = os.getenv("DFIR_ZIMMERMAN_TOOLS")
        config = Path("data/zimmerman-tools.txt")
        if not eztools and config.is_file():
            eztools = config.read_text(encoding="utf-8-sig").strip()
        result=run(folder, planner=plan if state["integrity"]!="Calculated only" else None,
                   zimmerman_tools=Path(eztools).resolve() if eztools else None,
                   tool_progress=lambda tool: update("Forensic parsing", tool, 88))
        update("Reporting","Checking and transferring report pair",92)
        transfer(folder)
        state["report"]=key
        state["warningCount"]=len(result["analysis"]["limits"])
        state["warnings"]=result["analysis"]["limits"][:30]
        if result["integrity_verified"] and result["analysis"]["findings"]:
            update("AI review","Local prioritization",97)
            try:
                url=ORIGIN+"/api/reports/"+key+"/summary"
                with urllib.request.urlopen(urllib.request.Request(url,method="POST"),timeout=100) as response:
                    ai=json.load(response)
                (folder/"results"/"review.json").write_text(json.dumps(ai,indent=2),encoding="utf8")
                state["review"]=ai["model"]
            except Exception as exc:
                state["logs"].append("Optional AI review unavailable: "+type(exc).__name__)
        else:
            state["logs"].append("AI ranking skipped: no findings or no image reference.")
        update("Complete",result["analysis"]["message"],100)
    except Exception as exc:
        state.update(error=type(exc).__name__+": "+str(exc)[:400],phase="Failed",
                     warnings=state["warnings"] if state.get("report") else case["limits"][:30],partitions=case.get("image",{}).get("partitions",[]))
        (folder/"processing-failure.json").write_text(json.dumps(case,indent=2),encoding="utf8")
    finally:
        try:
            state["done"]=True
            save(folder,state)
        finally:
            active.pop(key,None)
            lock.release()


@app.post("/jobs",status_code=202)
def start(req:Intake):
    if not req.authorized:
        raise HTTPException(403,"Confirm authorized access")
    if req.mode=="image":
        if req.source not in {x["name"] for x in available().values() if "error" not in x}:
            raise HTTPException(400,"Select a listed image")
    else:
        from .agent.devices import check
        check(req)
    if not lock.acquire(False):
        raise HTTPException(409,"Collector busy")
    try:
        key=str(uuid4())
        folder=CASES/key
        folder.mkdir(parents=True,exist_ok=False)
        req.case_id=req.case_id or key
        state=dict(key=key,case_id=req.case_id,phase="Queued",operation=req.name,progress=0,
                   integrity="Pending",count=0,logs=[],warnings=[],partitions=[],done=False)
        active[key]=True
        save(folder,state)
        threading.Thread(target=worker,args=(req,folder,state),daemon=True).start()
    except Exception:
        lock.release()
        raise
    return {"key":key}
