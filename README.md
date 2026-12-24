# DFIR Intelligence Hub

[Architecture](ARCHITECTURE.md) · [Synthetic case walkthrough](datasets/README.md#sample-investigation-result) · [Setup](#getting-started) · [Validation](docs/validation.md)

## Project Overview

DFIR Intelligence Hub is a local Digital Forensics and Incident Response (DFIR) application that turns a disk image into a reviewable incident report. An investigator can select an evidence source in the dashboard, launch acquisition, follow progress, and open a timeline, evidence-linked findings, and exportable JSON and PDF reports.

The end-to-end disk image workflow has been validated on a segmented Windows E01 image and a Linux ext4 RAW image. The other acquisition modes cover live system collection and protected RAW copying from a physical disk. Their validation boundaries are listed below.

## Engineering Highlights

| Area | What the project demonstrates |
|---|---|
| Digital forensics | E01 and RAW intake, SHA-256 verification, read-only extraction, evidence identifiers and a hash-linked custody manifest. |
| Incident analysis | UTC event normalization and rules for patterns such as log clearing, Defender detections and repeated SSH failures followed by success. Findings cite the underlying records. |
| Application engineering | A Python host collector, a FastAPI dashboard in Docker, background jobs, local SQLite review history, and verifiable JSON/PDF export. |
| Tool integration | Dissect for filesystem and event parsing, The Sleuth Kit for quick RAW inspection, and installed Zimmerman tools for complementary Windows artifact exports. |
| Applied AI | Local Qwen2.5 inference through Ollama for examination and triage ordering, with structured responses and analyst review. |

## Example Investigation

In a [reproducible synthetic case](datasets/README.md#sample-investigation-result), the pipeline processed **six SSH records** and produced **one finding**. It linked five failed logons followed by a success from the same address to evidence references `E001:1` through `E001:6`. The finding is a review trigger. An analyst checks the account activity and corroborating records before drawing conclusions.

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
- Ollama with Qwen2.5 0.5B for local AI-assisted investigation

## End-to-End Investigation Workflow

1. **Select the source.** Create a case in **New investigation** and select an existing E01 or RAW image, an authorized live system, or an eligible physical disk. The physical mode is designed to create a RAW image before analysis.
2. **Acquire and verify.** The local collector reads the source, calculates SHA-256, and compares it with a reference when available. For an existing disk image, acquisition includes extracting the relevant artifacts from supported partitions and filesystems.
3. **Preserve and register.** The collector stores verified artifact copies, assigns evidence identifiers, and records source details and processing history in the case manifest.
4. **Examine and correlate.** Forensic parsers normalize selected events in UTC and link them to the underlying records. Installed Zimmerman tools add structured CSV exports for supported Windows artifacts. Rules correlate observations and check indicators against a local feed when one is supplied.
5. **Prioritize and review.** The local model can order supported follow-up examinations and help the investigator review evidence-backed findings.
6. **Report and export.** The dashboard provides findings, evidence references, a timeline, response recommendations, and a downloadable PDF. The case workspace retains the JSON report and evidence needed to reproduce the investigation.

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

The collector runs on the investigator's host. Docker Compose runs the dashboard and the Ollama service used by the AI profile. The collector imports the PDF and JSON report pair into the dashboard. The quick RAW inspection uses The Sleuth Kit and has a separate 64 MiB upload limit.

## How the AI Agent Works

### Agent design and model choice

The agent is implemented in Python. The [collector](backend/collector.py) coordinates acquisition and invokes the [investigation pipeline](backend/agent/pipeline.py). The pipeline calls deterministic forensic functions for parsing, evidence checks, and correlation. [The model adapter](backend/agent/summary.py) sends bounded prompts to Ollama and checks the returned decisions. The project uses the pre-trained Qwen2.5 0.5B model, loaded as `qwen2.5:0.5b`.

Qwen2.5 0.5B was selected for a local deployment with modest resources and short decision tasks. Ollama provides an HTTP interface inside the Compose network. The prompt inputs are structured investigation metadata, which keeps raw evidence and full parser exports in the local case workspace.

### Decisions and value to the investigator

| Point in the pipeline | Input to the model | How the result is used |
|---|---|---|
| Follow-up examination after Windows log clearing | Count of clear events and a choice between MFT and USN | Orders the available read-only examinations so the investigator can start with the most relevant source. |
| Review of a generated incident report | Up to eight existing finding IDs with severity, confidence, technique and reference counts | Suggests a review order within each severity tier. The dashboard links each item to the recorded evidence. |

The application validates the choice or finding IDs against the allowed set. The investigator can review the suggestion and record a decision. SHA-256 checks, event correlations, findings, and report generation run through deterministic code. If the model is unavailable, the investigation and report still run. The AI review requires the Ollama service and a loaded model.

## Getting Started

Install Python 3.12 or 3.13 and Docker Desktop. From the repository root on Windows, set up the collector and start the dashboard.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-forensics.txt
docker compose --profile ai up -d --build
docker compose exec ollama ollama pull qwen2.5:0.5b
```

Double-click **start-collector.pyw** and select an evidence folder. Open the [local dashboard](http://127.0.0.1:8000/) and choose **New investigation**. After the report is generated, open **AI review** to inspect the model-assisted review. See the [acquisition guide](docs/acquisition.md) for Linux setup and local Zimmerman tools.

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
