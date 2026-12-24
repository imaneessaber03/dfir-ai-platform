"""Local-only collection. No arbitrary commands, remote targets or write access to devices."""
import hashlib
import io
import json
import os
import platform
import shutil
import subprocess
from pathlib import Path
from fastapi import HTTPException
from .acquire import digest, now, preserve, record
from .images import read_image

WIN=os.name=="nt"
WINDOWS={
    "System":["systeminfo.exe"],
    "Processes":["tasklist.exe","/V","/FO","CSV"],
    "Connections":["netstat.exe","-ano"],
    "Network":["ipconfig.exe","/all"],
    "Routing":["route.exe","print"],
    "Services":["sc.exe","query","type=","service","state=","all"],
    "Tasks":["schtasks.exe","/Query","/FO","CSV"],
    "Startup":["powershell.exe","-NoProfile","-NonInteractive","-Command",
               "Get-CimInstance Win32_StartupCommand | Select-Object Name,Location,User | ConvertTo-Json"],
}
LINUX={
    "System":["uname","-a"],"Processes":["ps","-eo","pid,ppid,uid,lstart,comm"],
    "Connections":["ss","-tunap"],"Network":["ip","address"],"Routing":["ip","route"],
    "Services":["systemctl","list-units","--type=service","--no-pager"],
    "Sessions":["who","-a"],"Cron":["cat","/etc/crontab"],"SSH configuration":["cat","/etc/ssh/sshd_config"],
    "System journal":["journalctl","--no-pager","-n","5000","-o","short-iso-precise"],
}
COMMANDS=WINDOWS if WIN else LINUX


def configured():
    result=list(COMMANDS)+(["Event logs"] if WIN else ["Authentication"])
    if os.environ.get("DFIR_SELECTED_FILE"):
        result.append("Configured file")
    if os.environ.get("DFIR_RAM_TOOL") and Path(os.environ["DFIR_RAM_TOOL"]).is_file():
        result.append("RAM capture")
    return result


def check(req):
    if req.mode=="live":
        if req.source!=platform.node() or not req.categories or not set(req.categories)<=set(configured()):
            raise HTTPException(400,"Select local evidence categories")
        return
    from .imaging import resolve
    resolve(req)


def command(args):
    exe=shutil.which(args[0])
    if not exe:
        raise FileNotFoundError(args[0])
    result=subprocess.run([exe,*args[1:]],stdin=subprocess.DEVNULL,capture_output=True,
                          timeout=90,check=False)
    if result.returncode:
        raise RuntimeError(f"{args[0]} exited {result.returncode}")
    return result.stdout


def copy_local(case,folder,path,kind):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Not a regular local file")
    if path.stat().st_size>shutil.disk_usage(folder).free-1024**3:
        raise ValueError("Insufficient storage")
    with path.open("rb") as stream:
        preserve(case,folder,stream,str(path),kind)
    if digest(path)!=case["artifacts"][-1]["sha256"]:
        case["limits"].append("Live source changed during collection: "+path.name)


def collect(req,case,folder,update):
    if req.mode=="physical":
        from .imaging import image_disk
        return image_disk(req,case,folder,update)
    case["limits"].append("Live collection changes host state. Snapshots are not simultaneous.")
    for i,category in enumerate(dict.fromkeys(req.categories)):
        update("Live acquisition",category,5+int(65*i/len(req.categories)))
        record(case,"Collection requested",dict(category=category,host=platform.node(),at=now()))
        try:
            if category in COMMANDS:
                data=command(COMMANDS[category])
                if not data.strip():
                    raise ValueError("No records")
                preserve(case,folder,io.BytesIO(data),platform.system()+"/"+category,"file")
            elif category=="Event logs":
                for name in ("Security","System","Application","Microsoft-Windows-PowerShell/Operational",
                             "Microsoft-Windows-Windows Defender/Operational"):
                    path=folder/(name.replace("/","-")+".evtx")
                    try:
                        command(["wevtutil.exe","epl",name,str(path)])
                    except (OSError,RuntimeError,subprocess.TimeoutExpired) as exc:
                        case["limits"].append(name+": "+str(exc))
                        continue
                    copy_local(case,folder,path,"evtx")
            elif category=="Authentication":
                path=Path("/var/log/auth.log")
                copy_local(case,folder,path if path.exists() else Path("/var/log/secure"),"auth")
            elif category=="Configured file":
                copy_local(case,folder,Path(os.environ["DFIR_SELECTED_FILE"]),"file")
            elif category=="RAM capture":
                # The trusted tool must implement the documented output-path contract.
                tool=Path(os.environ["DFIR_RAM_TOOL"])
                if not tool.is_absolute() or digest(tool)!=os.environ.get("DFIR_RAM_TOOL_SHA256"):
                    raise ValueError("Approved memory tool digest required")
                path=folder/"memory.raw"
                if path.exists():
                    raise ValueError("Destination occupied")
                record(case,"RAM collector",dict(tool=tool.name,sha256=digest(tool)))
                subprocess.run([str(tool),str(path)],check=True,timeout=7200,stdin=subprocess.DEVNULL)
                if path.stat().st_size==0:
                    raise ValueError("Empty memory capture")
                copy_local(case,folder,path,"file")
        except (ValueError,RuntimeError,subprocess.SubprocessError,FileNotFoundError,PermissionError) as exc:
            case["limits"].append(category+": "+str(exc)[:180])
            record(case,"Collection incomplete",category)
    if case["artifacts"]:
        update("Live acquisition","Local copies captured",72,"Artifact read-back matched")
