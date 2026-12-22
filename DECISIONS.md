# Technical Decisions

This document records the design rationale and distinguishes implemented capabilities from architectural targets.

| ID | Decision | Rationale and implementation status |
|---|---|---|
| D01 | Modular disk, memory and network investigation domains | Extend the platform without redesigning the shared evidence-processing foundation. Only the disk module is implemented. |
| D02 | Modular FastAPI monolith | Restrict deployment complexity while maintaining explicit component boundaries. |
| D03 | Integrated HTML, CSS and JavaScript | Avoid an additional frontend runtime and keep the laboratory deployment lightweight. |
| D04 | The Sleuth Kit (mmls, fsstat, fls) | Use established command-line disk forensic utilities; integration is present in code and container configuration, with execution pending validation. |
| D05 | SHA-256, UUID, read-only file mode and post-analysis verification | Provide evidence integrity checks and traceability without claiming absolute immutability. |
| D06 | JSON records and a persistent Docker volume | Keep initial persistence simple; SQLite remains an optional storage evolution. |
| D07 | Local Docker deployment with a non-root user and reduced capabilities | Limit privileges and restrict network exposure in the laboratory. |
| D08 | Ollama with a lightweight local model | Reduce dependency on external inference APIs; the model and resource requirements require validation. AI integration is not implemented. |
| D09 | Private GitHub repository | Maintain controlled source-code versioning without confidential evidence. |
| D10 | unittest and FastAPI TestClient | Provide lightweight, reproducible development tests while distinguishing simulated tool responses from integration tests. |
| D11 | Explicit analysis statuses | Distinguish readable filesystem images, partially analyzed partitioned images, unreadable images and unavailable tools. |

Design changes should record their rationale, impact and validation evidence.
