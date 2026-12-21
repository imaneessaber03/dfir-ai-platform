"""Limited, read-only TSK integration for authorized synthetic disk images."""
import shutil
import subprocess
from pathlib import Path
from hashlib import file_digest

TOOLS = ("mmls", "fsstat", "fls")

def inspect_image(path: Path) -> dict:
    if not all(shutil.which(tool) for tool in TOOLS):
        return {"status": "unavailable", "observations": [],
                "message": "The Sleuth Kit absent de cet environnement."}
    results = []
    for tool in TOOLS:
        try:
            args = [tool, "-i", "raw", str(path)]
            completed = subprocess.run(args, capture_output=True, text=True,
                                       errors="replace", timeout=20, check=False)
            output = (completed.stdout + "\n" + completed.stderr).strip()
            results.append({"tool": tool, "returncode": completed.returncode,
                            "output": output[:12000]})
        except subprocess.TimeoutExpired:
            results.append({"tool": tool, "returncode": None, "output": "Délai dépassé."})
    return {"status": "completed" if all(r["returncode"] == 0 for r in results)
            else "partial", "observations": results,
            "message": "Première lecture. Les images partitionnées nécessiteront une sélection du décalage."}

def verify_hash(path: Path, expected: str) -> bool:
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest() == expected
