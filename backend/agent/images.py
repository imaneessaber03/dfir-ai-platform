"""Read-only offline image intake. All evidence names stay inside the virtual FS."""
from contextlib import ExitStack
from pathlib import Path
import re
import hashlib
import shutil
import fnmatch
import stat
from .acquire import preserve, record, now

FORMATS = {".e01", ".raw", ".img", ".dd"}


def segments(first):
    if first.resolve().parent!=first.absolute().parent.resolve():
        raise ValueError("Linked image not allowed")
    if first.suffix.lower() not in FORMATS or first.is_symlink() or not first.is_file():
        raise ValueError("Unsupported image or inaccessible file")
    if first.suffix.lower() != ".e01":
        return [first]
    paths = sorted((p for p in first.parent.iterdir() if p.stem.lower() == first.stem.lower()
                    and re.fullmatch(r"\.[eE]\d\d", p.suffix)), key=lambda p:p.suffix[2:])
    if any(p.is_symlink() for p in paths) or [int(p.suffix[2:]) for p in paths] != list(range(1,len(paths)+1)):
        raise ValueError("Invalid or missing EWF segment")
    return paths


def inventory(root):
    for p in sorted(root.iterdir()):
        if p.suffix.lower() in FORMATS and not p.is_symlink() and p.is_file():
            try:
                yield dict(name=p.name, path=str(p), size=sum(q.stat().st_size for q in segments(p)),
                           format="EWF" if p.suffix.lower()==".e01" else "RAW")
            except (ValueError,OSError) as exc:
                yield dict(name=p.name,error=str(exc))


def volumes(stream, size, case):
    from dissect.volume.disk import Disk
    from dissect.ntfs import NTFS
    from dissect.extfs.extfs import ExtFS
    stream.seek(0)
    try:
        parts = Disk(stream).partitions
    except Exception as exc:
        parts = []
        case["limits"].append("No readable partition table, checking direct volume: "+type(exc).__name__)
    for i, part in enumerate(parts or [None],1):
        info = dict(index=i,start=part.offset if part else 0,bytes=part.size if part else size,
                    filesystem="unsupported",extracted=0)
        case["image"]["partitions"].append(info)
        try:
            if info["start"]<0 or info["start"]+info["bytes"]>size:
                raise ValueError("Volume out of bounds")
            s = part.open() if part else stream
            s.seek(3)
            nt = s.read(8)==b"NTFS    "
            s.seek(1080)
            ext = s.read(2)==b"\x53\xef"
            s.seek(0)
            if nt:
                fs = NTFS(s)
                info["filesystem"]="NTFS"
            elif ext:
                fs = ExtFS(s)
                info["filesystem"]="ext"
            else:
                raise ValueError("Unrecognized filesystem")
        except Exception as exc:
            case["limits"].append(f"Volume {i} unsupported or damaged: {type(exc).__name__}")
            continue
        yield info, fs, nt


WINDOWS = {
    "Event logs":["Windows/System32/winevt/Logs/*.evtx"],
    "Registry, services and AppCompatCache":["Windows/System32/config/SYSTEM","Windows/System32/config/SOFTWARE",
        "Windows/System32/config/DEFAULT","Users/*/NTUSER.DAT","Users/*/AppData/Local/Microsoft/Windows/UsrClass.dat"],
    "Prefetch":["Windows/Prefetch/*.pf"],
    "Amcache":["Windows/AppCompat/Programs/Amcache.hve"],
    "MFT":["$MFT"],"USN":["$Extend/$UsnJrnl:$J"],
    "Recycle metadata":["$Recycle.Bin/*/$I*"],
    "Recent and Jump Lists":["Users/*/AppData/Roaming/Microsoft/Windows/Recent/*.lnk",
        "Users/*/AppData/Roaming/Microsoft/Windows/Recent/*/*Destinations-ms"],
    "Tasks":["Windows/System32/Tasks/*"+ "/*"*d for d in range(5)],
    "Startup":["ProgramData/Microsoft/Windows/Start Menu/Programs/Startup/*",
        "Users/*/AppData/Roaming/Microsoft/Windows/Start Menu/Programs/Startup/*"],
    "Browser history and downloads":["Users/*/AppData/Local/"+b+"/User Data/*/History"
        for b in ["Google/Chrome","Microsoft/Edge"]]+["Users/*/AppData/Roaming/Mozilla/Firefox/Profiles/*/places.sqlite"]
}
# Keep each hive's transaction logs with its evidence set for offline replay.
for category in ("Registry, services and AppCompatCache", "Amcache"):
    hives = WINDOWS[category]
    WINDOWS[category] = hives + [path + suffix for path in hives for suffix in (".LOG", ".LOG1", ".LOG2")]

LINUX = {"Authentication":["var/log/auth.log","var/log/secure"],"System":["var/log/syslog","var/log/messages","var/log/journal/*/*.journal"],
         "Accounts":["etc/passwd","etc/group"],"SSH":["etc/ssh/sshd_config","home/*/.ssh/authorized_keys"],
         "Shell history":["home/*/.bash_history","root/.bash_history"],
         "Cron":["etc/crontab","etc/cron.d/*","var/spool/cron/*","var/spool/cron/crontabs/*"],
         "Units":["etc/systemd/system/*.service","usr/lib/systemd/system/*.service"],
         "Filesystem":["etc/fstab","etc/os-release"]}


def extract(fs, nt, info, case, folder, update):
    def get(path):
        return fs.mft.get(path.replace("/","\\")) if nt else fs.get("/"+path)
    def expand(path, parts):
        if not parts:
            yield path
            return
        pattern = parts[0]
        names = [pattern]
        if "*" in pattern:
            names = [x for x in (get(path).listdir(ignore_dos=True) if nt else get(path).listdir()) if x not in (".","..") and
                     fnmatch.fnmatchcase(x.lower(),pattern.lower())]
        if pattern=="*.evtx":
            from .acquire import LOGS
            names.sort(key=lambda x:(x not in LOGS,x.lower()))
        for name in names:
            try:
                yield from expand((path+"/"+name).strip("/"), parts[1:])
            except Exception as exc:
                if "NotFound" not in type(exc).__name__:
                    case["limits"].append(f"Directory {path}/{name}: {type(exc).__name__}")
    seen=set()
    for category, patterns in (WINDOWS if nt else LINUX).items():
        start=len(case["artifacts"])
        for pat in patterns:
            if len(seen)>=3000:
                case["limits"].append("Volume item budget reached")
                return
            for path in expand("",pat.split("/")):
                if path in seen:
                    continue
                seen.add(path)
                if len(seen)>3000:
                    break
                try:
                    name,_,ads=path.partition(":")
                    obj=get(name)
                    if nt and (obj.is_dir() or obj.is_symlink()):
                        continue
                    if not nt and not stat.S_ISREG(obj.filetype):
                        continue
                    length=obj.size(ads) if nt else obj.size
                    if not length:
                        continue
                    ceiling=2048 if category in ("MFT","USN") else 512
                    if length>ceiling*1024**2 or length>shutil.disk_usage(folder).free-1024**3:
                        case["limits"].append(f"Storage or {ceiling} MiB item limit: "+path)
                        continue
                    handle=obj.open(ads) if nt else obj.open()
                except Exception as exc:
                    case["limits"].append(path+": "+type(exc).__name__)
                    continue
                kind="evtx" if path.lower().endswith(".evtx") else "auth" if category=="Authentication" else "file"
                with handle:
                    preserve(case,folder,handle,f"V{info['index']}/{path}",kind)
                if case["artifacts"][-1]["bytes"]!=length:
                    raise ValueError("Short read: "+path)
                info["extracted"]+=1
                update("Extracting",category,65,None)
        if start==len(case["artifacts"]):
            case["limits"].append(f"Volume {info['index']}: {category} missing or unavailable")


def read_image(first,expected,case,folder,update):
    paths=segments(first)
    if first.suffix.lower()==".e01":
        for i,path in enumerate(paths,1):
            with path.open("rb") as segment:
                header=segment.read(13)
                if header[:8]!=bytes.fromhex("455646090d0aff00") or int.from_bytes(header[9:11],"little")!=i:
                    raise ValueError("Invalid E01 signature or segment order")
    def state():
        return [(p.stat().st_size,p.stat().st_mtime_ns) for p in paths]
    before=state()
    with ExitStack() as stack:
        if first.suffix.lower()==".e01":
            from dissect.evidence.ewf import EWF
            image=EWF(paths)
            s=stack.enter_context(image.open())
            size=s.size
        else:
            s=stack.enter_context(first.open("rb"))
            size=before[0][0]
        if size<1024:
            raise ValueError("Truncated image")
        h=hashlib.sha256()
        total=0
        while block:=s.read(4*1024**2):
            h.update(block)
            total+=len(block)
            update("Hashing","Logical SHA-256",int(55*total/size),None)
        status="Matched reference" if expected else "Calculated only"
        if total!=size or (expected and expected.lower()!=h.hexdigest()):
            update("Hashing","Logical stream failed verification",55,"Mismatch")
            raise ValueError("Logical size or SHA-256 mismatch: "+h.hexdigest())
        case["image"]=dict(name=first.name,source=str(first),size=size,sha256=h.hexdigest(),
            segments=len(paths),partitions=[],verification=status,reference=expected,checked=now())
        record(case,"Image SHA-256: "+status,dict(sha256=h.hexdigest(),source=str(first)))
        update("Volumes","Detecting filesystems",58,status)
        for info,fs,nt in volumes(s,size,case):
            extract(fs,nt,info,case,folder,update)
        if state()!=before:
            raise ValueError("Image attributes changed during extraction")
        if not case["artifacts"]:
            raise ValueError("No supported artifacts found. Review volume details and warnings.")
