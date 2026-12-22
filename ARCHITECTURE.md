# System Architecture

## Current Architecture

DFIR Intelligence Hub uses a modular Python monolith. FastAPI serves the HTML, CSS and JavaScript interface and exposes the investigation API. Compose runs the application and an optional Ollama service on the internal Docker network.

```mermaid
flowchart TD
    U["Browser on localhost:8000"] --> F["Web interface"]
    subgraph APP["Docker application service"]
        F --> A["FastAPI and Uvicorn"]
        A --> C["Evidence intake: UUID and SHA-256"]
        C --> D["Disk forensic analyzer"]
        D --> T["The Sleuth Kit: mmls, fsstat, fls"]
        T --> R["Integrity verification and JSON results"]
    end
    C --> V[("Persistent evidence volume")]
    R --> V
    R --> U
    V --> H["Report history and PDF summary"]
    A --> O["Ollama: optional status summary"]
```

| Component | Location | Responsibility |
|---|---|---|
| API | `backend/main.py` | GET /, GET /api/health, POST /api/disk/analyze |
| Evidence intake | `backend/core/evidence.py` | Extension validation, 64 MiB storage limit, UUID, SHA-256, stored file mode 0400 |
| Disk analyzer | `backend/modules/disk/analyzer.py` | Fixed TSK arguments, 20-second timeout per tool, analysis status and hash verification |
| Web interface | `backend/static/index.html` | Evidence upload, tool availability and JSON results |
| Persistent storage | `evidence_data` volume | `/data/evidence` and `/data/reports` |
| Deployment | `Dockerfile`, `docker-compose.yml` | Python 3.12 slim-bookworm, TSK, e2fsprogs, non-root user, local port 8000 and health check |

## Evidence Processing

Supported file extensions are `.raw`, `.img` and `.dd`. Extension validation alone does not establish image format validity. The application stores the image, records its hash and size, invokes the forensic tools, recomputes the hash and writes a JSON report with a UTC creation timestamp. Uploaded files are never executed. Each TSK output in the report is limited to 12,000 characters; complete raw tool output is not retained.

The JSON response contains:

- `evidence`: evidence ID, filename, size and SHA-256 hash.
- `analysis`: analysis status, observations and explanatory message.
- `integrity_verified`: result of the post-analysis hash comparison.
- `created_at`: UTC report creation time, not a filesystem event timestamp.

Each observation records `tool`, `returncode` and `output`. Current analysis statuses are `completed`, `partial`, `failed` and `unavailable`.

## Target Architecture

The modular design accommodates additional evidence types and a local inference service. Disk inspection and on-demand summaries are available.

```mermaid
flowchart TD
    U["Analyst"] --> API["FastAPI backend"]
    API --> D["Disk forensic module"]
    API -.-> M["Memory forensic module: Volatility 3"]
    API -.-> N["Network forensic module: TShark"]
    D --> E["Structured evidence observations"]
    M -.-> E
    N -.-> E
    E -.-> AG["Controlled AI agent"]
    AG -.-> L["Local inference: Ollama"]
    AG -.-> VA["Evidence reference validation"]
    VA -.-> R["Investigation report"]
    R -.-> U
```

Dashed connections indicate architectural capabilities that are not implemented. The AI agent is designed to use predefined functions and structured evidence, distinguish observations from hypotheses, reject unknown evidence references and support analyst review. Model selection will depend on measured local resource requirements. The timeline reads explicit UTC fields from successful fsstat output. SQLite stores generated drafts and review decisions separately from JSON evidence records.

## Security and Validation Limits

The application is unauthenticated and intended solely for local laboratory use. The configured container uses a non-root account and reduced privileges. No public Docker endpoint or confidential evidence is required. The current upload limit applies during evidence storage, not before multipart parsing. Multi-partition offset selection is not implemented; partitioned disk images are not fully analyzed at offset zero. The synthetic ext4 workflow is covered by an integration test.
