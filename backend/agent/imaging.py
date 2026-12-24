"""Fail-closed, sequential RAW imaging of offline, OS read-only disks."""
import hashlib
import json
import os
import re
import shutil
import subprocess
from pathlib import Path
from fastapi import HTTPException
from .acquire import record
from .images import read_image


def device(identifier,model,serial,size,eligible):
    token=hashlib.sha256(f"{identifier}/{model}/{serial}/{size}".encode()).hexdigest()[:10]
    return dict(id=identifier,model=model or "Disk",size=int(size),eligible=bool(eligible and serial and size),
                confirm=f"IMAGE {token}",note="OS read-only required. Hardware blocking is not verified by software.")


def disks():
    if os.name=="nt":
        script=("Get-Disk -ErrorAction Stop | Select-Object Number,FriendlyName,SerialNumber,Size,"
                "IsReadOnly,IsOffline,IsBoot,IsSystem | ConvertTo-Json -Compress")
        data=json.loads(subprocess.check_output(["powershell.exe","-NoProfile","-NonInteractive",
                "-Command",script],timeout=15,stderr=subprocess.PIPE))
        for d in data if isinstance(data,list) else [data]:
            if not isinstance(d,dict):
                continue
            allowed=(d["IsReadOnly"] is True and d["IsOffline"] is True and
                     d["IsBoot"] is False and d["IsSystem"] is False)
            yield device("\\\\.\\PhysicalDrive"+str(int(d["Number"])),d["FriendlyName"],
                         (d["SerialNumber"] or "").strip(),d["Size"],allowed)
    else:
        data=json.loads(subprocess.check_output(["lsblk","-Jbp","-o",
            "NAME,TYPE,MODEL,SERIAL,SIZE,RO,MOUNTPOINTS"],timeout=10))
        for d in data["blockdevices"]:
            if d["type"]!="disk" or not re.fullmatch(r"/dev/(?:sd[a-z]+|nvme\d+n\d+|vd[a-z]+)",d["name"]):
                continue
            rows=[d,*d.get("children",[])]
            allowed=all(x["ro"] and not any(x["mountpoints"]) and
                        (x is d or (x["type"]=="part" and not x.get("children"))) for x in rows)
            yield device(d["name"],d["model"],d["serial"],d["size"],allowed)


def resolve(req):
    if os.getenv("DFIR_ALLOW_IMAGING")!="1":
        raise HTTPException(403,"Physical imaging not enabled by local operator")
    for disk in disks():
        if (req.source==disk["id"] and disk["eligible"] and req.confirmation==disk["confirm"]):
            return disk
    raise HTTPException(409,"Disk unavailable, not offline/read-only, or incorrect confirmation")


def stream_raw(stream,target,size,update):
    if size<=0 or size+1024**3>shutil.disk_usage(target.parent).free:
        raise ValueError("Insufficient free space or invalid size")
    h=hashlib.sha256()
    n=0
    with target.open("xb") as output:
        while n<size:
            block=stream.read(min(4*1024**2,size-n))
            if not block:
                raise ValueError("Short source read. Partial image retained.")
            if output.write(block)!=len(block):
                raise OSError("Short destination write")
            h.update(block)
            n+=len(block)
            update("Imaging","Read-only RAW copy",int(40*n/size))
        output.flush()
        os.fsync(output.fileno())
    target.chmod(0o400)
    return h.hexdigest()


def image_disk(req,case,folder,update):
    disk=resolve(req)
    record(case,"Operator confirmed read-only physical source",disk)
    target=folder/"disk.raw"
    with open(disk["id"],"rb",buffering=0) as stream:
        if resolve(req)!=disk:
            raise ValueError("Source changed")
        source_digest=stream_raw(stream,target,disk["size"],update)
    record(case,"Physical read completed",dict(source=disk["id"],sha256=source_digest))
    def verify(phase,op,pct,status):
        update(phase,op,40+int(pct*.5),status)
    read_image(target,source_digest,case,folder,verify)
