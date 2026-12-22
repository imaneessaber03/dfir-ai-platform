# Validation Report

## Development Validation

| Test area | Result |
|---|---|
| Evidence hashing and verification | Passed |
| Empty evidence and unsupported extension rejection | Passed |
| API workflow, health endpoint and JSON persistence | Passed |
| Disk analysis status handling (six mocked return-code tests) | Passed |
| Docker Compose YAML syntax parsing | Passed |

On December 22, 2026, ten Python tests passed in a development environment outside Docker. This environment used Python 3.12.16, FastAPI 0.141.1, Uvicorn 0.52.1, HTTPX 0.28.1 and python-multipart 0.0.32. Some versions differ from the Dockerfile dependency pins. YAML parsing does not establish Docker Compose runtime validity.

The six disk analyzer regression tests simulate return codes for readable images without recognized partition tables, partitioned images that cannot be fully inspected, unreadable images, timeouts and unavailable forensic tools. They do not execute The Sleuth Kit or establish forensic result accuracy.

## Integration Validation

Docker Compose built the application and reported a healthy service at `127.0.0.1:8000`. The home page responded and `GET /api/health` reported that `mmls`, `fsstat` and `fls` were available.

All 11 tests passed in a separate container using the application image. The [ext4 integration test](../tests/test_disk_integration.py) created an 8 MiB synthetic filesystem, submitted it through FastAPI's test client and verified that `fls` listed `note.txt`. The SHA-256 digest matched the original image, the post-analysis integrity check passed and the saved JSON matched the API response.

The test uses temporary storage. It does not validate persistence across restarts, partition offsets or AI interpretation. Without The Sleuth Kit or `mkfs.ext4`, the integration test is skipped.

The existing Docker configuration and the synthetic test data procedure are documented in the [deployment guide](deployment.md) and [synthetic data guide](../datasets/README.md).

## Local Summary Validation

All 14 tests passed in the application image with the test dependencies installed. Three tests cover input minimization, report preservation, missing or unverified reports and model timeouts using simulated responses.

A separate live request to Qwen2.5 0.5B summarized the synthetic ext4 report. The draft identified the matching digest, inconclusive partition check and successful filesystem inspection and file listing. The report file had the same SHA-256 digest before and after generation. This single example does not establish general model accuracy.

## Dashboard and Export

All 15 tests passed in Docker. The history and export test covers empty history, malformed file handling, ID validation, PDF response headers and preservation of the original report. Two previous investigations remained accessible after the application container was recreated. A one-page PDF from the synthetic ext4 investigation was rendered and visually checked.

## Timeline and Review Validation

All 18 tests passed offline in Docker. The ext4 test checks the actual fsstat timestamp format. Additional tests cover chronological order, unsupported time zones, invalid dates, source line references, failed inspections and single-decision enforcement. Review tests use temporary storage and a simulated draft.
