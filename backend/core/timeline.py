"""Extract only explicit UTC filesystem timestamps from recorded fsstat lines."""
import re
from datetime import datetime, timezone

FIELD = re.compile(
    r"(Last Written|Last Checked|Last Mounted|Created)(?: at)?:\s*"
    r"(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) \(UTC\)"
)


def timeline(report):
    events = []
    for index, row in enumerate(report["analysis"]["observations"]):
        if row["tool"] != "fsstat" or row["returncode"] != 0:
            continue
        for line_number, raw in enumerate(row["output"].splitlines(), 1):
            if raw.strip() == "METADATA INFORMATION":
                break
            match = FIELD.fullmatch(raw.strip())
            if not match:
                continue
            try:
                stamp = datetime.strptime(match[2], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
            events.append({
                "timestamp": stamp.replace(tzinfo=timezone.utc).isoformat(),
                "label": match[1], "source": f"analysis.observations[{index}].output",
                "line": line_number, "raw": raw.strip(),
            })
    return sorted(events, key=lambda event: event["timestamp"])
