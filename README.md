# DFIR Intelligence Hub

## Project Overview

DFIR Intelligence Hub is an academic project focused on AI-assisted Digital Forensics and Incident Response (DFIR). It addresses the time and effort required to examine digital evidence, interpret forensic artifacts, and produce traceable investigation findings.

The platform provides a modular foundation for digital evidence intake, integrity verification, and disk forensic analysis. Its intended AI agent will assist security analysts by interpreting structured observations, correlating evidence, and generating reviewable findings without replacing human judgment.

The current implementation focuses on disk image inspection. AI-assisted interpretation is an architectural objective and is not yet integrated.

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
- Docker and Docker Compose
- unittest and HTTPX
- Git and GitHub
- Ollama (planned AI integration)

## Project Structure

```text
dfir-ai-platform/
├── backend/
│   ├── core/
│   │   └── evidence.py
│   ├── modules/
│   │   ├── disk/
│   │   │   └── analyzer.py
│   │   ├── memory/
│   │   └── network/
│   ├── agent/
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
│   └── test_initial.py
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

The disk forensic module invokes The Sleuth Kit to examine disk images. The application verifies the stored evidence hash after analysis and records tool observations and integrity results in JSON. Docker Compose defines the application service and persistent evidence storage.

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

The architecture is designed to support additional forensic modules and a local AI agent. AI-based findings will require verifiable evidence references and analyst review. These AI capabilities are not part of the current implementation.

## Security and Data Privacy

- Restrict the application to a local laboratory environment.
- Use synthetic or explicitly authorized evidence and avoid sensitive data in the repository.
- Validate file extensions and enforce a 64 MiB evidence storage limit.
- Calculate and verify SHA-256 hashes to detect changes to stored evidence.
- Preserve evidence identifiers, tool outputs, and timestamped investigation records.
- Configure Docker to run as a non-root user with reduced privileges and localhost-only port exposure.
- Exclude credentials and confidential evidence from version control.

The application does not yet provide a complete chain-of-custody system, authentication, or automated anonymization. Human validation of AI-generated findings remains a design requirement.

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
