# DFIR Intelligence Hub

## Project Overview

DFIR Intelligence Hub is an academic project focused on AI-assisted Digital Forensics and Incident Response (DFIR). It addresses the time and effort required to examine digital evidence, interpret forensic artifacts, and produce traceable investigation findings.

The platform provides a modular foundation for digital evidence intake, integrity verification, and disk forensic analysis. Analysts can request a local AI draft based on the integrity result, inspection status and forensic tool exit codes.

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
│   ├── core/
│   │   ├── evidence.py
│   │   ├── reporting.py
│   │   └── timeline.py
│   ├── modules/
│   │   ├── disk/
│   │   │   └── analyzer.py
│   │   ├── memory/
│   │   └── network/
│   ├── agent/
│   │   └── summary.py
│   ├── static/
│   │   └── index.html
│   └── main.py
├── datasets/
│   └── README.md
├── docs/
│   ├── deployment.md
│   └── validation.md
├── tests/
│   ├── test_api.py
│   ├── test_disk_analyzer.py
│   ├── test_disk_integration.py
│   ├── test_initial.py
│   ├── test_reports.py
│   ├── test_summary.py
│   └── test_timeline.py
├── .dockerignore
├── .gitignore
├── ARCHITECTURE.md
├── DECISIONS.md
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## System Architecture

The platform uses a modular FastAPI application that serves the web interface and orchestrates digital evidence processing. Uploaded disk images receive a unique evidence identifier and a SHA-256 hash before inspection.

The disk forensic module invokes The Sleuth Kit to examine disk images. The application verifies the stored evidence hash after analysis and records tool observations and integrity results in JSON. The dashboard lists saved investigations by date and supports searches by filename or evidence ID. Each investigation provides a one-page PDF summary and the original JSON report.

```mermaid
flowchart TD
    U["Analyst"] --> W["Web interface"]
    subgraph D["Docker application service"]
        W --> A["FastAPI backend"]
        A --> E["Evidence intake and SHA-256"]
        E --> T["Disk forensic module"]
        T --> S["The Sleuth Kit"]
        S --> V["Integrity verification"]
        V --> R["Structured JSON results"]
    end
    E --> P[("Evidence volume")]
    R --> P
    R --> U
```

The optional Ollama service receives only structured status fields. The application displays its draft separately and leaves the original report unchanged.

## Security and Data Privacy

- Restrict the application to a local laboratory environment.
- Use synthetic or explicitly authorized evidence and avoid sensitive data in the repository.
- Validate file extensions and enforce a 64 MiB evidence storage limit.
- Calculate and verify SHA-256 hashes to detect changes to stored evidence.
- Preserve evidence identifiers, tool outputs, and timestamped investigation records.
- Configure Docker to run as a non-root user with reduced privileges and localhost-only port exposure.
- Exclude credentials and confidential evidence from version control.

The application does not yet provide a complete chain-of-custody system, authentication, or automated anonymization. Analysts must verify generated text against the recorded observations.

## Project Status

In progress — December 2026.

## Architecture Documentation

- [System Architecture](ARCHITECTURE.md)
- [Technical Decisions](DECISIONS.md)
- [Deployment Guide](docs/deployment.md)
- [Synthetic Test Data](datasets/README.md)
- [Validation Report](docs/validation.md)

## Author

Imane Essaber
