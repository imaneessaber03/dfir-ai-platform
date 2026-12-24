# System Architecture

DFIR Intelligence Hub is a local forensic investigation application. Docker Compose runs the FastAPI dashboard and optional Ollama service. The acquisition collector runs on the investigator's host and reads evidence where it is stored.

| Component | Location | Responsibility |
|---|---|---|
| Dashboard and report API | `backend/static/index.html`, `backend/main.py` | Case intake, progress monitoring, report history, timeline, PDF and analyst review |
| Local collector | `backend/collector.py` | Local source inventory, single-job execution and report transfer |
| Evidence acquisition | `backend/agent/images.py`, `devices.py`, `imaging.py` | Image intake, live collection and protected RAW copying |
| Preservation | `backend/agent/acquire.py` | Evidence identifiers, SHA-256 verification and hash-linked custody records |
| Investigation | `backend/agent/pipeline.py`, `examine.py`, `pivots.py`, `investigate.py` | Event normalization, targeted examination, correlation and evidence references |
| Zimmerman integration | `backend/agent/zimmerman.py` | Local parser execution on verified copies, CSV export and parser provenance |
| Quick RAW inspection | `backend/modules/disk/analyzer.py` | Sleuth Kit inspection for small uploads |
| Reporting and model review | `backend/agent/report.py`, `publish_local.py`, `summary.py` | JSON and PDF reports, verified local transfer and optional model-assisted review |

## Data Flow

1. The browser submits the acquisition settings to the loopback collector. The collector validates the source and records progress while the case runs.
2. The collector preserves selected artifacts and seals the manifest. Image checks distinguish a SHA-256 calculation from a match against a supplied reference.
3. The pipeline verifies the evidence copies, normalizes selected events, runs supported follow-up examinations and correlates evidence. Configured Zimmerman tools produce separate, traceable CSV exports.
4. The collector publishes the checked JSON and PDF pair to Docker. Source images, raw artifacts and CSV exports stay in the local case workspace.
5. If configured, Ollama helps choose the order of supported examinations or prioritize existing findings. The dashboard records analyst review decisions in SQLite.

## Trust Boundaries and Limits

The dashboard and collector bind to loopback and are intended for a trusted local workstation. The collector's browser origin checks do not authenticate local programs. The container runs under a non-root account and receives reports rather than raw host disks. The custody register is local and unsigned. Live acquisition can change the system under examination. Physical RAW copying is disabled by default and requires a read-only eligible source and explicit confirmation. Production validation on physical hardware and RAM acquisition remain outside the verified scope.

See the [acquisition guide](docs/acquisition.md) and [investigation workflow](docs/investigation.md) for operator steps and prerequisites.
