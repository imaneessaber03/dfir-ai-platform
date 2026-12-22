# Deployment Guide

## Prerequisites

- Docker Desktop with Linux containers enabled
- Docker Compose
- Git
- A web browser
- Python 3.12 for development tests outside Docker (optional)

## Local Deployment

From the repository root in Windows PowerShell:

```powershell
docker compose version
docker compose config
docker compose up --build -d
docker compose ps
```

Open [http://localhost:8000](http://localhost:8000). The health endpoint exposes application status and forensic tool availability:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
docker compose logs --tail 100 app
docker compose exec app mmls -V
```

The application binds port 8000 to localhost and runs with a non-root user inside the container. The named volume `evidence_data` persists evidence files and JSON reports.

## Synthetic Test Data

Follow the [synthetic data guide](../datasets/README.md) to create an authorized filesystem image and import it through the web interface. Compare the original hash with the evidence hash recorded in the report:

```powershell
Get-FileHash ./datasets/demo.img -Algorithm SHA256
```

A filesystem image without a partition table may produce a non-zero return code from `mmls`; examine the actual outputs of `fsstat` and `fls` as well as the final integrity result.

## Development Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
```

## Stop the Application

```powershell
docker compose down
```

This removes the project containers and network without removing the named volume. Preserve evidence and reports; do not remove volumes without appropriate authorization and backup.

## Scope and Limitations

Use synthetic or explicitly authorized laboratory data only. The application is not authenticated, and public exposure is not supported. The 64 MiB limit applies when saving evidence, not before multipart parsing. Partition-offset analysis, event timelines, AI interpretation and PDF reporting are not implemented. Container execution and real TSK integration remain to be validated; see the [validation report](validation.md).
