# Technical Decisions

| Decision | Rationale |
|---|---|
| Run acquisition and report review in separate local services | The host collector can read evidence directly from the investigator’s machine. The Docker application serves the dashboard and receives checked reports through a separate transfer step. |
| Preserve identified artifacts with SHA-256 | The manifest records provenance and a reference for each stored copy. Verification compares digests at controlled points. The local custody record is hash-linked and unsigned. |
| Use Dissect for the investigation workflow and Sleuth Kit for quick inspection | Dissect reads supported segmented images and filesystems from the host. The quick inspection path uses the established Sleuth Kit tools for small RAW uploads. |
| Execute Zimmerman tools on verified working copies | Local executables provide complementary forensic exports while keeping disk images and case CSVs out of the Docker report volume. |
| Use deterministic parsing and correlation | Findings can be traced to specific records and reviewed without relying on a model-generated interpretation of raw evidence. |
| Host Qwen2.5 0.5B with Ollama | A small local model fits the bounded tasks of examination ordering and review prioritization. The application supplies limited structured inputs and validates the proposed order. |
| Store report pairs and analyst reviews separately | The JSON and PDF record the investigation. SQLite stores review decisions and notes associated with model drafts. |
| Require explicit physical-disk authorization | The RAW engine requires an eligible read-only source, destination capacity and a typed confirmation. It checks the copy against the source digest. |
| Keep the interface browser-based and local | FastAPI and plain HTML, CSS and JavaScript keep setup simple. The application and the acquisition service bind to loopback for single-operator use. |

See the [architecture](ARCHITECTURE.md) for component boundaries and the [validation report](docs/validation.md) for observed results.
