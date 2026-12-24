"""Render the portable investigation record without exposing raw log content."""
from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak


def render(report):
    out = BytesIO()
    doc = SimpleDocTemplate(out, pagesize=A4, leftMargin=40, rightMargin=40,
                            topMargin=70, bottomMargin=62, title="DFIR investigation | Analyst review")
    story = []
    ink, teal, muted = "#142B43", "#006E64", "#43596F"
    a, ev = report["analysis"], report["evidence"]
    def paragraph(value, size=10, color=ink, bold=False):
        text = "".join(c if c.isprintable() else " " for c in str(value))
        return Paragraph(escape(text), ParagraphStyle("field", fontName="Helvetica-Bold" if bold else "Helvetica",
                         fontSize=size, leading=size*1.36, textColor=HexColor(color)))
    def p(text, size=10, color=ink, bold=False):
        story.extend([paragraph(text,size,color,bold),Spacer(1,7)])
    def h(text):
        story.append(Spacer(1,6))
        p(text,14,teal,True)
    def table(headers, rows, widths):
        data=[[paragraph(x,9,"#FFFFFF",True) for x in headers]]
        data.extend([paragraph(str(x)[:320],8.6) for x in row] for row in rows)
        t=Table(data,colWidths=widths,repeatRows=1,hAlign="LEFT")
        t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),HexColor(ink)),
                               ("ROWBACKGROUNDS",(0,1),(-1,-1),[HexColor("#EDF4F6"),HexColor("#FAFBFD")]),
                               ("VALIGN",(0,0),(-1,-1),"TOP"),("TOPPADDING",(0,0),(-1,-1),6),
                               ("BOTTOMPADDING",(0,0),(-1,-1),6)]))
        story.extend([t,Spacer(1,9)])
    def frame(c,doc):
        c.setFillColor(HexColor(ink));c.rect(0,794,596,48,fill=1,stroke=0)
        c.setFillColor(HexColor("#FFFFFF"));c.setFont("Helvetica-Bold",10)
        c.drawString(40,813,"DFIR   /   INTELLIGENCE HUB")
        c.drawRightString(555,813,"CONFIDENTIAL     /     ANALYST REVIEW")
        c.setFillColor(HexColor(muted));c.setFont("Helvetica",8)
        c.drawString(40,32,ev["id"]+"    |    "+report["created_at"][:19]+" UTC")
        c.drawRightString(555,32,"Page "+str(doc.page))
    p("Incident investigation",23,ink,True)
    if report.get("intake"):
        meta=report["intake"]
        p(f"Case {meta['case_id']} / {meta['date']} / {meta['investigator']} / {meta['mode']}")
        p(meta["description"])
    p(f"{ev['name']}    /    {a['classification']}    /    {a['severity']} review priority",12,teal,True)
    h("Executive assessment")
    p(a["message"])
    p(a["impact"]+" "+a["root_cause"])
    p(a["hypothesis"],10,muted)
    h("Priority findings")
    if a["findings"]:
        table(["ID","Observation","Confidence","Evidence"],[(f["id"],f["title"],f["confidence"],", ".join(f["references"])) for f in a["findings"][:5]],[39,247,74,155])
    else:
        p("No selected rule matched. This does not establish a clean system.")
    h("Recommended response")
    p(a["execution"],10,teal,True)
    for priority,action in a["actions"]:
        p(priority+"  |  "+action,9.3)
    story.append(PageBreak())
    p("Evidence and methodology",20,ink,True)
    p("Scope: one operator-declared asset. Source timestamps normalized to UTC. Selected rules inspect process lineage, log clears, alert IDs, authentication bursts and exact intelligence matches.")
    p(report["verification"])
    if report.get("image"):
        image = report["image"]
        p(f"Source image: {image['name']}   |   {image['segments']} segments   |   {image['size']:,} logical bytes", 9)
    p("Source: "+ev["name"]+"   /   SHA-256: "+ev["sha256"],9,teal,True)
    h("Acquisition register")
    p("Collector: "+a["operator"]+"   |   "+a["started"]+" to "+a["finished"],9)
    table(["ID","Artifact","Bytes","Read / selected / invalid"],[(s["id"],s["source"],e["bytes"],f"{s['read']} / {s['selected']} / {s['invalid']}") for s,e in zip(a["stats"],a["artifacts"])],[42,248,78,147])
    for x in a["artifacts"]:
        p(x["id"]+"   "+x["sha256"],8.7,muted)
    if report.get("zimmerman"):
        h("Zimmerman parser exports")
        table(["Tool", "Status", "Inputs", "CSV files", "Rows"],
              [(r["tool"], r["status"], len(r["evidence"]), len(r["exports"]),
                sum(e["rows"] for e in r["exports"])) for r in report["zimmerman"]],
              [159, 98, 86, 86, 86])
        p("The local JSON lists each parser run, source evidence IDs and export SHA-256 digests.",9,muted)
    h("Custody and limitations")
    p("The local hash-linked register starts at collection. Operator identity is declared. The chain has no independent signature or external timestamp. Retain the manifest separately.")
    p("Acquisition seal: "+a["seal"],8.6,teal)
    for text in a["limits"]:
        p(text,9.3)
    h("Indicators and enrichment")
    p(a["intelligence"])
    for item in [x for x in a["indicators"] if x["match"]][:10]:
        p(f"{item['type']} | {item['value'][:100]} | {item['match']} | {item['feed_ref']}",9)
    p("The companion JSON lists candidate indicators and their source references. Observed values alone do not establish malicious activity.",9,muted)
    story.append(PageBreak())
    p("Investigation timeline",20,ink,True)
    p("UTC  /  Selected evidence. EVTX references use artifact ID, event record number and parser ordinal. Text references use artifact ID and line number.")
    if a["events"]:
        table(["Timestamp","Observation","Reference"],[(e["timestamp"][:23].replace("T"," "),e["label"]+" "+str(e["fields"].get("event_id","")),e["reference"]) for e in a["events"][:50]],[143,241,131])
    p("The timeline prioritizes records cited by findings. Full normalized records are retained in the local case directory.",9,muted)
    h("Reconstruction and ATT&CK")
    for f in a["findings"][:25]:
        p(f["id"]+"  /  "+f["title"]+"  |  "+", ".join(f["references"])+("  |  "+f["technique"] if f["technique"] else ""),9)
    p("A technique describes a behavioral match, not attribution. A recorded process ID is correlated only within a two-second window. Review clock accuracy, PID reuse and log completeness.",9,muted)
    p("See the JSON for additional findings beyond the first 25 and timeline entries beyond the first 50.",9,muted)
    doc.build(story,onFirstPage=frame,onLaterPages=frame)
    return out.getvalue()
