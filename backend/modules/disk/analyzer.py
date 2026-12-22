"""Read-only TSK integration for small, authorized synthetic disk images."""
import shutil
import subprocess
from pathlib import Path
from hashlib import file_digest

TOOLS = ("mmls", "fsstat", "fls")

def run_tool(tool: str, path: Path) -> dict:
    try:
        completed = subprocess.run(
            [tool, "-i", "raw", str(path)], capture_output=True, text=True,
            errors="replace", timeout=20, check=False,
        )
        return {"tool": tool, "returncode": completed.returncode,
                "output": (completed.stdout + "\n" + completed.stderr).strip()[:12000]}
    except subprocess.TimeoutExpired:
        return {"tool": tool, "returncode": None, "output": "Délai dépassé."}
    except OSError as exc:
        return {"tool": tool, "returncode": None, "output": f"Outil indisponible : {exc}"}

def inspect_image(path: Path) -> dict:
    if not all(shutil.which(tool) for tool in TOOLS):
        return {"status": "unavailable", "observations": [],
                "message": "The Sleuth Kit absent de cet environnement."}
    results = [run_tool(tool, path) for tool in TOOLS]
    partition, filesystem, files = results
    fs_ok = filesystem["returncode"] == 0 and files["returncode"] == 0
    if fs_ok and partition["returncode"] == 0:
        status = "partial"
        message = "Lecture terminée au décalage zéro. Les partitions supplémentaires ne sont pas encore analysées."
    elif fs_ok:
        status = "completed" if partition["returncode"] is not None else "partial"
        message = ("Système de fichiers lisible au décalage zéro. "
                   "Aucune table de partitions reconnue ou vérification indisponible ; "
                   "consulter la sortie mmls.")
    elif any(r["returncode"] == 0 for r in results):
        status = "partial"
        message = "Lecture incomplète. Les images partitionnées nécessitent la sélection du décalage."
    else:
        status = "failed"
        message = "Aucun outil n'a pu lire cette image. Consulter les sorties pour diagnostiquer."
    return {"status": status, "observations": results, "message": message}

def verify_hash(path: Path, expected: str) -> bool:
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest() == expected
