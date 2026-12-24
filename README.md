# DFIR Intelligence Hub

## Project Overview

DFIR Intelligence Hub is an academic project focused on AI-assisted Digital Forensics and Incident Response (DFIR). It addresses the time and effort required to examine digital evidence, interpret forensic artifacts, and produce traceable investigation findings.

The local case workflow preserves selected evidence from Windows EWF images, EVTX files, Linux SSH logs, Zeek JSON and individual files. It correlates recorded events, checks candidate indicators against a local feed and produces an incident brief with source references and response recommendations.

The model does not inspect raw files or determine whether an incident occurred. Analysts can inspect recorded UTC filesystem timestamps, check their source lines and record a decision for each AI draft. The original JSON report stays unchanged.

## Objectives

- Automate repetitive digital forensic analysis tasks.
- Preserve and verify digital evidence integrity using SHA-256.
- Extract and organize disk forensic observations.
- Maintain traceability through evidence identifiers and structured investigation records.
- Support evidence-based interpretation and investigation reporting.
- Ensure human oversight of AI-generated findings.

## Technologies

- Python
- FastAPI
- Uvicorn
- HTML, CSS and JavaScript
- Dissect (EWF, partitions, NTFS and EVTX)
- The Sleuth Kit
- e2fsprogs
- SQLite
- ReportLab
- Docker and Docker Compose
- unittest and HTTPX
- Git and GitHub
- Ollama with Qwen2.5 0.5B (optional)

## Project Structure

```text
dfir-ai-platform/
├── backend/
│   ├── agent/          # Preservation, forensic parsing, correlation, AI review and reports
│   ├── core/           # Evidence storage, timeline and quick inspection reports
│   ├── modules/disk/   # Sleuth Kit integration
│   ├── static/         # Investigation dashboard
│   ├── collector.py    # Local acquisition service
│   └── main.py         # Dashboard API and report review
├── datasets/          # Synthetic data guidance
├── docs/              # Setup, architecture and validation
├── tests/             # Acquisition, pipeline, parser and API tests
├── docker-compose.yml
├── requirements-forensics.txt
└── start-collector.pyw
```

## System Architecture

```mermaid
flowchart LR
    A["Investigator"] --> B["Local dashboard"]
    B --> C["Host collector"]
    C --> D["Read source and verify SHA-256"]
    D --> E["Preserve artifacts and manifest"]
    E --> F["Normalize events and correlate evidence"]
    E --> G["Zimmerman CSV exports when configured"]
    F --> H["JSON and PDF"]
    G --> H
    H --> B
    F -. "Examination priority" .-> I["Local Ollama"]
    B -. "Review order" .-> I
```

The collector runs on the investigator's host. Docker Compose runs the dashboard and optional Ollama service. The case workspace retains the original source reference, verified artifacts, custody entries, processing records and parser exports. The collector imports the report pair into the dashboard. The quick RAW inspection uses The Sleuth Kit and has a separate 64 MiB upload limit.

## Getting Started

Install Python 3.12 or 3.13 and Docker Desktop. From the repository root on Windows, set up the collector and start the dashboard.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-forensics.txt
docker compose up -d --build
```

Double-click **start-collector.pyw** and select an evidence folder. Open the [local dashboard](http://127.0.0.1:8000/) and choose **New investigation**. See the [acquisition guide](docs/acquisition.md) for Linux setup, optional Ollama and local Zimmerman tools.

## Validation and Scope

| Workflow | Validation |
|---|---|
| Disk image acquisition | Tested through report generation with a segmented Windows E01 and a Linux ext4 RAW image. |
| Live acquisition | Basic system collection tested locally. RAM capture requires a supported tool and separate hardware validation. |
| Physical RAW imaging | Copy, integrity checks, extraction and reporting tested with a laboratory file. Physical-device validation is pending. |
| Zimmerman exports | Local parser routing and CSV exports tested on preserved Windows artifacts. Coverage depends on the available inputs and tools. |

## Security and Data Privacy

- Run the dashboard and collector on a trusted local workstation with authorized sources.
- Keep evidence, CSV exports, incident reports, credentials and machine-specific settings out of Git.
- Record verification against a supplied reference separately from digest calculation.
- Retain the custody manifest and validated report with the case. The local custody record is unsigned.
- Review evidence references before acting on findings or AI review suggestions.

## Documentation

- [Acquisition and setup](docs/acquisition.md)
- [Local investigation pipeline](docs/investigation.md)
- [System architecture](ARCHITECTURE.md)
- [Technical decisions](DECISIONS.md)
- [Deployment](docs/deployment.md)
- [Validation](docs/validation.md)
- [Synthetic test data](datasets/README.md)

## Author

Imane Essaber
