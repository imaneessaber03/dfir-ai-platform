"""Render a compact case sheet without altering the source report."""
from io import BytesIO
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.colors import HexColor


def case_pdf(report):
    buf = BytesIO()
    c = Canvas(buf, pagesize=A4)
    c.setTitle("DFIR Intelligence Hub | Disk investigation")
    navy, green, gray = "#12263C", "#007668", "#435970"

    def write(y, text, size=11, color=navy, face="Helvetica", x=42):
        c.setFillColor(HexColor(color))
        c.setFont(face, size)
        c.drawString(x, y, str(text))

    def label(y, text):
        write(y, text.upper(), 9, green, "Helvetica-Bold")

    e, a = report["evidence"], report["analysis"]
    label(790, "DFIR Intelligence Hub    /    Disk forensics")
    write(741, "Disk investigation", 29, navy, "Helvetica-Bold")
    write(715, report["created_at"][:19].replace("T", " ") + " UTC", 11, gray)
    label(665, "Evidence")
    name = ascii(e["name"])[1:-1]
    write(641, name if len(name) <= 69 else name[:66] + "...", 12, navy, "Courier")
    write(615, f'{e["size"]:,} bytes    /    {e["id"]}', 10, gray)
    label(566, "SHA-256 at intake")
    write(544, e["sha256"], 11, navy, "Courier")
    verified = report["integrity_verified"]
    write(518, "Post-analysis digest matched" if verified else "WARNING: digest mismatch",
          12, green if verified else "#A12828", "Helvetica-Bold")
    label(465, "Inspection    /    " + a["status"])
    import textwrap
    for i, line in enumerate(textwrap.wrap(a.get("message", ""), 86)):
        write(441-i*16, line)
    for i, tool in enumerate(a["observations"]):
        y = 367 - i * 48
        code = tool["returncode"]
        c.setStrokeColor(HexColor("#D7E0E8"))
        c.line(42, y+19, 552, y+19)
        write(y-8, tool["tool"], 12, navy, "Courier-Bold")
        write(y-8, "No exit code" if code is None else f"Exit code {code}", x=154)
        write(y-8, "Succeeded" if code == 0 else "Review required", x=390)
    label(190, "Scope and review")
    write(165, "A matching digest confirms that the image matched its intake hash after inspection.")
    write(146, "It does not establish authenticity or rule out an incident.")
    write(127, "See the original JSON report for recorded tool output. AI drafts are excluded.")
    write(50, "LOCAL LAB    /    DISK INVESTIGATION SUMMARY", 9, gray)
    write(50, "1 / 1", 9, gray, x=526)
    c.save()
    return buf.getvalue()
