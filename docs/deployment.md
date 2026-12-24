# Deployment Guide

## Windows Setup

Install Python 3.12 or 3.13 with Tk, Git, Docker Desktop with Linux containers, and a browser. Run these commands from the repository root.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-forensics.txt
docker compose --profile ai up -d --build
docker compose exec ollama ollama pull qwen2.5:0.5b
```

Double-click `start-collector.pyw`, select your evidence directory, and open the [dashboard](http://127.0.0.1:8000/). Use this exact hostname and port for the collector’s browser origin check. The dashboard runs on port 8000 and the collector on port 8765. See the [acquisition guide](acquisition.md) for Linux, environment variables, and local Zimmerman configuration.

## Verify the Services

```powershell
docker compose --profile ai ps
Invoke-RestMethod http://127.0.0.1:8000/api/health
docker compose exec ollama ollama list
```

The health endpoint reports tool availability inside Docker. Acquisition depends on the host collector and access to the selected source. If the dashboard cannot reach the collector, start the launcher and check `data/collector.log`. If the model is unavailable, verify that Ollama is running and that its model list includes `qwen2.5:0.5b`.

## Run a Local Investigation

1. Select **New investigation** and choose an acquisition mode.
2. Enter the case details, select an authorized source, then start the job.
3. Review progress and warnings. Open the resulting report from the completion screen or investigation history.
4. Inspect the references, timeline and response recommendations. Download the PDF or JSON using the report controls.
5. Open **AI review** to review prioritization when eligible. The model suggestions and review decisions are stored separately from the underlying report.

Start with the [synthetic demonstration](../datasets/README.md) to create a small image or run a case containing a reproducible detection. The **Quick RAW inspection** path accepts small uploads and produces its own inspection summary. The host collector supports full image intake, artifact preservation and the incident report workflow.

## Case Storage and Shutdown

The collector keeps case artifacts and exports under `data/acquisitions/` by default. Docker’s `evidence_data` volume stores the imported report pairs, quick uploads and review database. The `models` volume stores the Ollama model. Stop the services using `docker compose --profile ai down` after active jobs finish. Preserve the data and model volumes when restarting the application.

The services are designed for a trusted local operator. See the [validation report](validation.md) for verified workflows and remaining limitations.
