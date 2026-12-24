# Local evidence acquisition

## Components and trust boundary

The FastAPI application in Docker serves the dashboard and reports. SQLite stores review drafts. A separate single-user FastAPI companion runs on the investigator's desktop, bound only to 127.0.0.1:8765. It reads evidence locally and transfers the PDF and JSON report pair through Docker Compose. The report includes names, paths, timestamps and indicators. Treat both files as sensitive. Raw images and artifacts remain in the local workspace.

Use an isolated, trusted workstation. Browser origin checks protect against cross-site forms. They do not authenticate local programs. Never expose either service publicly. Do not run the web server with administrative privileges. Configure a separate evidence destination with restricted permissions and sufficient space. Review the case manifest and store its digest separately. The local custody chain is hash-linked, unsigned and starts at intake. OS access history and earlier custody require independent records.

## Setup

From the repository root on Windows, install Python 3.12 or 3.13 with Tk and Docker Desktop. Run once in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-forensics.txt
docker compose --profile ai up -d --build
docker compose exec ollama ollama pull qwen2.5:0.5b
```

Double-click **start-collector.pyw** to select an evidence directory and open the dashboard. If a collector is already running, the launcher opens the dashboard directly. **Browse this computer** selects individual local images through Tk. Keep Docker Desktop running. For standalone startup or Linux, create the same virtual environment, install the same requirements, set DFIR_IMAGES and run the following inside the environment from the project root.

```sh
python -m uvicorn backend.collector:app --host 127.0.0.1 --port 8765
```

Use [the local dashboard](http://127.0.0.1:8000/). The hostname and port are exact. Optional variables include DFIR_EXTRA_IMAGES for a second directory and DFIR_CASES for output (default data/acquisitions). Keep the output on a different device from original media. Never store evidence in Git.

## Intake and monitoring

1. Choose **New investigation**, enter the case name, investigator and scope. A separate UUID always identifies the workspace, even if the display ID is supplied.
2. Select a method and a source. Review the details, confirm authorization and start. Only one job runs at a time.
3. Monitor phases, progress, artifacts, integrity and warnings. Closing the dialog leaves the job running. Reopen it on the same browser to reconnect. Interrupted jobs retain partial files. Start a fresh acquisition after resolving the cause.
4. Open the investigation and inspect the findings, references, timeline, response plan, AI review and PDF. Check the JSON for complete warnings. A partial result cannot establish the absence of compromise.

### Image intake

Select E01 (contiguous numeric segments E01 through E99) or a single RAW, IMG or DD file. Ex01, encrypted volumes, spanned RAW and unsupported filesystems are outside the validated scope. The reader checks EWF header order and hashes the decompressed logical stream. Enter a trusted logical SHA-256 if available. A mismatch stops processing. Without a reference the status is calculated only and model ranking is disabled. This is not an independent ewfverify certificate. Directory selection and file handles do not provide hardware write blocking.

Dissect reads partition tables, NTFS and ext volumes. Targeted extraction includes EVTX, selected registry hives (SYSTEM contains service and AppCompatCache data), Prefetch, Amcache, MFT, USN, recycle metadata, shortcuts, jump lists, tasks, browser history databases, selected authentication logs, system logs, shell history, cron, units and account metadata. A 512 MiB per-item limit (2 GiB for MFT and USN), 1 GiB free-space reserve and 3,000 candidate paths per volume bound extraction. Sparse USN streams may exceed these limits. Review missing paths and unreadable items. Extraction of a binary file does not imply semantic decoding. File acquisition timestamps record collection, not original execution.

The existing pipeline parses selected EVTX events, ISO-timestamped SSH messages and offline intelligence. Log clearing triggers read-only MFT and USN checks when available. The planner can choose their order using an event count. It cannot supply executable commands. The MFT check covers 1,024-byte records. USN inspection stops after 500,000 records. Matches within 120 seconds are temporal associations only. Fallback ordering is deterministic. Response recommendations are advisory.

### Live host

Only the local hostname is accepted. Select categories individually. Command output is preserved as a snapshot. Windows EVTX exports and Linux authentication logs enter the normal parsers. Other snapshots need analyst review. Missing tools, permissions and volatile state can limit acquisition. Set DFIR_SELECTED_FILE to an approved regular file to offer an additional source. No remote execution is implemented. Remote hosts would require a separately authenticated, approved collector and signed transfer records.

RAM capture requires a separately approved, platform-compatible forensic memory tool or adapter. Set DFIR_RAM_TOOL to an absolute path and DFIR_RAM_TOOL_SHA256 to its trusted executable digest. The interface passes a single new output path and expects a successful exit and a nonempty raw image. Verify vendor compatibility, required permissions, provenance and available space for both capture and preservation copies independently. No driver is installed. No memory capture was validated on real hardware. Process listings are never labeled as memory.

### Physical imaging

By default only device inventory is enabled. DFIR_ALLOW_IMAGING=1 enables selection of eligible sources in a controlled lab. Use an independently verified hardware write blocker and a separate destination. Software cannot attest hardware blocking. No setting changes source permissions. Windows requires an offline read-only non-boot non-system disk. Linux requires a read-only unmounted disk with no active mapped children. A stable serial, explicit typed confirmation and existing read permissions are required. Do not grant the web application elevated privileges or weaken OS protections.

The built-in sequential RAW writer opens the source read-only and creates an exclusive new destination. It hashes the source stream and reads back the full image before extraction. Short reads stop the job. No sector repair, retries or bad-sector recovery are implemented. An unsupported filesystem can leave a preserved RAW image without an investigation report. This writer has been tested on regular files only. Validate with disposable hardware before operational use.

## Case files and tests

Each UUID folder contains status.json, manifest.json, numbered read-back checked artifacts and results containing normalized.json, report.json, report.pdf and optional review.json. Failed jobs retain processing-failure.json where possible. Physical images and live exports are additional source files. Keep the approved local copy of the originals.

Run python -m unittest discover -s tests after installing requirements-dev.txt and requirements-forensics.txt. Sleuth Kit and e2fsprogs integration tests run in the Linux container. Device tests invoke only the local system-information category and use regular test files for imaging. No physical media or RAM capture is required.


### Zimmerman parsers on Windows

Set DFIR_ZIMMERMAN_TOOLS, or put the absolute path to the local KAPE Modules/bin directory on one line in data/zimmerman-tools.txt. This folder supplies EvtxECmd, MFTECmd, PECmd, AmcacheParser, AppCompatCacheParser, RECmd, LECmd and JLECmd. Each installation must include the tool's runtime dependencies. RECmd uses the installed BasicSystemInfo batch. The collector automatically selects parsers based on the available artifacts after evidence verification. No KAPE collection is launched.

Parser inputs are checked working copies. The collector stores CSV exports and tool logs in results/zimmerman and records per-run evidence IDs, exit codes, row counts and SHA-256 in the report JSON. The source files remain local. Entries marked unavailable, partial or no_export require analyst review. The dashboard shows parser coverage. The pipeline's existing event correlations continue to use its native parsers.

To analyze an existing sealed case, specify a new revision with python -m backend.agent.pipeline CASE_FOLDER --revision N --zimmerman-tools TOOL_DIRECTORY.
