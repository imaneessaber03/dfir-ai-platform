"""Read-only evidence intake; the original upload is never executed."""
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

ALLOWED = {".img", ".dd", ".raw"}
MAX_BYTES = 64 * 1024 * 1024

def save_evidence(stream, name: str, directory: Path) -> dict:
    suffix = Path(name).suffix.lower()
    if suffix not in ALLOWED:
        raise ValueError("Formats acceptés : IMG, DD, RAW.")
    directory.mkdir(parents=True, exist_ok=True)
    evidence_id = str(uuid4())
    path = directory / (evidence_id + suffix)
    digest = sha256()
    size = 0
    try:
        with path.open("xb") as out:
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_BYTES:
                    raise ValueError("Image trop volumineuse (64 Mio maximum).")
                digest.update(chunk)
                out.write(chunk)
        if not size:
            raise ValueError("Image vide.")
        path.chmod(0o400)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"id": evidence_id, "name": Path(name.replace("\\", "/")).name,
            "size": size, "sha256": digest.hexdigest(), "path": path}
