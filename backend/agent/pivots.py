"""Bounded follow-up examinations. Never execute instructions found in evidence."""
from .examine import event
from .investigate import seconds


def mft_changes(stream, item, clears):
    from dissect.ntfs.mft import Mft
    table=Mft(stream)
    # Inspect only candidate records. Reject unsupported record geometry.
    stream.seek(0)
    header=stream.read(32)
    size=int.from_bytes(header[28:32],"little")
    if size!=1024:
        raise ValueError("Unsupported MFT record size")
    needles=[x.encode("utf-16-le") for x in ("security.evtx","system.evtx","wevtutil.exe-")]
    for start in range(0,item["bytes"],1024**2):
        stream.seek(start)
        chunk=stream.read(1024**2)
        for pos in range(0,len(chunk),size):
            raw=chunk[pos:pos+size]
            if raw[:4]!=b"FILE" or not any(x in raw.lower() for x in needles):
                continue
            number=(start+pos)//size
            obj=table.get(number)
            name=(obj.filename or "").lower()
            if name not in ("security.evtx","system.evtx") and not name.startswith("wevtutil.exe-"):
                continue
            ts=obj.attributes.STANDARD_INFORMATION[0].last_modification_time
            ev=event(item,number,ts,"mft","MFT modification near log clear",filename=name,segment=number)
            ev["related"]=[e["reference"] for e in clears if abs(seconds(ev)-seconds(e))<=120]
            if ev["related"]:
                yield ev


def journal_rows(stream, trace, source):
    from dissect.ntfs.usnjrnl import UsnJrnl, UsnRecord, USN_PAGE_SIZE
    from struct import unpack
    journal=UsnJrnl(stream)
    offset=0
    end=stream.seek(0,2)
    skipped=0
    first_bad=None
    while offset+8<=end:
        stream.seek(offset)
        length,version,minor=unpack("<IHH",stream.read(8))
        if length==0 and not version and not minor:
            offset+=USN_PAGE_SIZE-offset%USN_PAGE_SIZE
            continue
        try:
            if version not in (2,3) or length<60 or length>USN_PAGE_SIZE or length%8 or offset+length>end:
                raise ValueError()
            row=UsnRecord(journal,stream,offset)
            if row.FileNameOffset+row.FileNameLength>length or row.FileNameLength%2:
                raise ValueError()
            yield row
            offset+=length
        except (ValueError,EOFError):
            if first_bad is None:
                first_bad=dict(offset=offset,version=version)
            skipped+=1
            offset+=USN_PAGE_SIZE-offset%USN_PAGE_SIZE
    if skipped:
        trace.append(dict(step=f"Incomplete USN examination: {skipped} invalid or unsupported page tails skipped",
                          first=first_bad,source=source))


def correlate_changes(case, folder, events, trace, planner=None):
    clears=[e for e in events if e["kind"]=="clear"]
    if not clears:
        return
    volumes={e["source"].split("/")[0] for e in clears if "/" in e["source"]}
    candidates=[a for a in case["artifacts"] if a["source"].upper().endswith(("/$MFT","/$USNJRNL:$J"))
                and (not volumes or a["source"].split("/")[0] in volumes)]
    if planner and len(candidates)>1:
        try:
            first=planner(len(clears))
            if first not in ("MFT","USN"):
                raise ValueError("Unknown examination")
            candidates.sort(key=lambda a:first not in a["source"].upper())
            trace.append(dict(step="Local AI selected first examination",choice=first))
        except Exception:
            trace.append(dict(step="AI planner unavailable, deterministic examination order"))
    for item in candidates:
        if item["source"].upper().endswith("/$MFT"):
            try:
                with (folder/item["id"]).open("rb") as stream:
                    rows=list(mft_changes(stream,item,clears))
                events.extend(rows)
                trace.append(dict(step="MFT modification within 120 seconds",source=item["id"],matches=len(rows)))
            except Exception as exc:
                trace.append(dict(step="Incomplete MFT examination",error=type(exc).__name__,source=item["id"]))
            continue
        if not item["source"].upper().endswith("/$USNJRNL:$J"):
            continue
        hits=0
        try:
            with (folder/item["id"]).open("rb") as stream:
                for index, row in enumerate(journal_rows(stream,trace,item["id"]),1):
                    if index>500000:
                        trace.append(dict(step="USN record limit reached",source=item["id"]))
                        break
                    name=(row.filename or "").lower()
                    if name not in ("security.evtx","system.evtx") and not name.startswith("wevtutil.exe-"):
                        continue
                    ev=event(item,index,row.timestamp,"journal","USN change near log clear",
                             filename=name,usn=int(row.Usn),reason=int(row.Reason))
                    near=[e["reference"] for e in clears if abs(seconds(ev)-seconds(e))<=120]
                    if near:
                        ev["related"]=near
                        events.append(ev)
                        hits+=1
        except Exception as exc:
            trace.append(dict(step="Incomplete USN examination",error=type(exc).__name__,source=item["id"]))
        trace.append(dict(step="USN records within 120 seconds of log clears",source=item["id"],matches=hits))
    events.sort(key=lambda e:e["timestamp"])
