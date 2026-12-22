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

Use synthetic or explicitly authorized laboratory data only. The application is not authenticated, and public exposure is not supported. The 64 MiB limit applies when saving evidence, not before multipart parsing. Partition-offset analysis and per-file timelines are not implemented. See the [validation report](validation.md) for the Docker and ext4 test results.

## Optional Local Summary

Run these commands from the project root. Initial setup downloads the Ollama image and model.

```powershell
docker compose --profile ai up -d --build
docker compose exec ollama ollama pull qwen2.5:0.5b
```

After analyzing a synthetic disk image, open **AI review** and select **Generate local summary**. Compare the draft with the recorded tool results. A successful integrity check only confirms that the stored image matched its intake digest at verification time.

The API accepts `POST /api/reports/{evidence_id}/summary` for completed or partial inspections with a verified digest. It reads the saved report without modifying it. The model receives no disk bytes, filenames, identifiers or raw output. A missing or busy model returns HTTP 503. Stop inference with `docker compose stop ollama`. The disk service remains available.

## Investigation History

Use **New investigation** to upload an image. Search by filename or evidence ID. Repeated uploads are separate investigations even when the hashes match. Select a row to view the recorded results without reprocessing the evidence. **Download PDF** exports a one-page summary for the selected ID. Select **JSON** and **Download JSON** to export the recorded tool output. Keep both formats private.

The history reads the local reports directory on each request. The dashboard shows the most recent investigation on startup. This unauthenticated interface is intended for a single-user lab.

## Timeline and Analyst Review

Expand a timestamp to check its original fsstat line. Only explicit UTC values for creation, last write, last mount and last check are supported. Missing timestamps do not prove the absence of activity.

Generate a draft, compare it with the report, select a decision and enter a note. Each saved decision is final for that draft. Generate a new draft for a separate review. Drafts generated before review storage was enabled cannot be recovered.

The local volume stores drafts and notes in `/data/reviews.sqlite3`. The service has no user authentication. Decisions are local annotations without verified reviewer identity or tamper protection. They are excluded from the PDF and original JSON.
