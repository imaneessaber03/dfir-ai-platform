# Local incident investigation

Use the [acquisition dashboard](acquisition.md) for guided image intake, local collection and physical RAW imaging. The commands in this guide provide a separate file-based workflow for scripted acquisitions and report revisions.

Run from the repository root with Python 3.12 or 3.13. Keep case folders under the ignored `data/` directory. Use only authorized, stable sources. A working copy of a log is not a live disk acquisition. Keep the original read-only and retain the acquisition manifest outside the analysis machine.

## Acquisition

Install `python -m pip install -r requirements-forensics.txt` in a dedicated virtual environment. Choose a new folder and a pseudonymous asset ID. Use separate cases for separate hosts.

```powershell
python -m backend.agent.acquire data/case-a --host lab-a --operator examiner-01 --source auth data/snapshot/auth.log --source zeek data/snapshot/dns.json --source feed data/snapshot/indicators.tsv
```

Add `--investigate` to the acquisition command to run through PDF generation in one invocation. In that mode skip the separate pipeline command below. Repeat `--source KIND PATH` for additional files from the same scope. Supported kinds are:

| Kind | Input | Limit |
|---|---|---|
| auth | SSH logs with an ISO 8601 timestamp and time zone at the start of each line | No time zone guessing for legacy syslog |
| zeek | One JSON object per line with numeric epoch ts, IP addresses, query, host, URL or SHA-256 | No packet reconstruction |
| file | A selected file for hash comparison | No execution or content classification |
| evtx | Windows event log copied from a stable snapshot | Selected event types only |
| feed | UTF-8 TSV with no header: type, value, source and date together in the third column | Exact matches only, no internet requests |

Use ip, domain, url or sha256 for feed types. URLs are stripped of query strings and fragments before comparison. The analyst must check origin, freshness and false positives. A feed match alone cannot establish compromise.

For an existing segmented Windows acquisition, supply the **logical disk SHA-256**, not the first segment digest. The example assumes NTFS partition 3. Confirm the one-based partition number before starting. Only consecutive E01–E99 segments are supported. The source drive must remain connected during verification.

```powershell
python -m backend.agent.acquire data/case-b --host windows-lab --operator examiner-01 --e01 "D:\Evidence\sample.E01" --partition 3 --sha256 $env:EXPECTED_LOGICAL_SHA256
```

Dissect verifies the logical stream, reads the partition table and copies selected Windows event logs. No raw disk copy is produced. SHA-256 is checked again on stored artifacts. File creation and processing times refer to collection on the analysis host. The manifest starts here and cannot recover custody before this point. The collector label is self-declared. The hash chain is neither a signature nor immutable storage.

## Examination and reporting

```powershell
python -m backend.agent.pipeline data/case-a
```

The pipeline validates the manifest and preserved copies, normalizes records to UTC, correlates events within a single declared asset and generates results once. Run the pipeline with `--revision 2` to create a separate `results-2` folder. Use `publish_local --revision 2 --separate` to import that revision alongside the original. If a check fails, preserve the failed folder for review. Use a fresh revision for any subsequent report.

- `results/normalized.json` contains selected normalized events. It may contain sensitive metadata.
- `results/report.json` contains evidence references, the acquisition register, assessments and response priorities.
- `results/report.pdf` contains the executive brief, technical scope, custody summary and a selection of evidence.

References use artifact ID and line number or EVTX record ID plus parser ordinal. EVTX readers can miss unavailable or invalid records. The reviewed set is not a complete activity history.

## Local dashboard

Review the bundle before importing. The dashboard is unauthenticated and intended for one trusted operator on localhost. With Compose running, import only the report pair into its local volume:

```powershell
python -m backend.agent.publish_local data/case-a
```

No original logs are transferred. The report pair still contains potentially sensitive information. The optional model receives opaque IDs, technique codes, severity, confidence and reference counts. Its only accepted output is a permutation of existing IDs. Review priorities remain rule-defined. Disruptive actions require explicit human approval outside this application. No response command is implemented.

## Decision criteria

- High review priority: an audit log clearing event from the Windows event log provider. A matching client PID within two seconds strengthens the process link. This maps to [T1685.005](https://attack.mitre.org/techniques/T1685/005/). A maintenance action is also possible.
- Medium review priority: a Defender alert, disabled scanning, an exact indicator match, or at least five failed authentication events followed by success within five minutes from one address. [T1110.001](https://attack.mitre.org/techniques/T1110/001/) is a hypothesis, not a verdict.
- Low priority: contextual information such as an observed service or network address requires corroboration. A shared IP is not an identity. No matches means insufficient evidence.
- Severity describes triage priority, not business loss. Confidence describes the recorded observation, not attribution. Confirm owner authorization, clock offsets and central telemetry before intervention.

Method references: [NIST SP 800-86](https://csrc.nist.gov/pubs/sp/800/86/final) and [NIST SP 800-61 Rev. 3](https://csrc.nist.gov/pubs/sp/800/61/r3/final).

## Offline incident workflow

The [host-side collector](acquisition.md) supports large disk images and case acquisition. The 64 MiB upload limit applies to the separate quick RAW inspection.

```mermaid
flowchart LR
    A[Selected sources] --> B[Read-only acquisition]
    B --> C[Preserved copies and manifest]
    C --> D[Validation and normalization]
    D --> E[Correlation rules]
    F[Local indicator feed] --> E
    E --> G[Findings with references]
    G --> H[Advisory response plan]
    H --> I[PDF and JSON]
    I --> J[Local dashboard]
    J --> K[Optional AI review order]
    K --> L[Analyst decision]
```

The standalone acquisition commands above ingest existing sources. The dashboard also provides a protected physical RAW mode with hardware validation pending. The orchestrator rejects broken custody links, mismatched copies and unresolved references. The local model can suggest an order for up to eight recorded findings. The server rejects unknown IDs and preserves severity tiers. Response recommendations are advisory.
