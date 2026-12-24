# Validation Report

## Automated Tests

Run the suite from the repository root after installing `requirements-forensics.txt` and `requirements-dev.txt` in the test environment.

```powershell
python -m unittest discover -s tests -v
```

The pre-publication Windows run completed 45 test cases with 44 passes and one environment-dependent skip. The suite covers evidence and manifest validation, acquisition restrictions, report generation, review endpoints, imaging on regular files, and Zimmerman parser routing. Tests that depend on The Sleuth Kit and e2fsprogs require those native utilities.

| Validation area | Observed result |
|---|---|
| Segmented Windows E01 | The reference logical SHA-256 matched. Tested partition discovery, artifact extraction, correlation and report export. |
| Synthetic ext4 RAW | Tested dashboard submission, SHA-256 matching and automated JSON/PDF output. |
| Windows live acquisition | Tested the basic system information category through report generation. |
| Physical RAW workflow | Tested a regular file as the source of the copy. Source and output digests matched, and the filesystem examination produced a PDF. Direct imaging of a physical device still requires validation. |
| Zimmerman parsers | EvtxECmd, MFTECmd, PECmd, LECmd and JLECmd produced CSV exports from preserved Windows artifacts. Registry parsers require compatible hives and, for incomplete hives, their transaction logs. |
| Local AI review | Tested the Ollama examination-order endpoint and finding prioritization with Qwen2.5 0.5B. These checks verify integration and constraints. |
| Evidence handling | Tested rejection of missing segments, incorrect hashes and paths outside the permitted source selection. Verified report digests before local transfer. |

## Interpretation

The project has been validated for local laboratory use. Physical-device imaging and RAM acquisition require additional hardware tests. Parser coverage depends on the input and installed tools. Missing traces and model rankings require analyst interpretation.

For a repeatable demonstration using synthetic inputs, follow the [synthetic data guide](../datasets/README.md). Case files from real investigations are kept outside the repository.
