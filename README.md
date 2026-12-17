# Docker Compose Validator

[![CI](https://github.com/GenoJ83/docker-compose-validator/actions/workflows/ci.yml/badge.svg)](https://github.com/GenoJ83/docker-compose-validator/actions)
[![Release](https://img.shields.io/badge/release-v1.1.0-brightgreen)](https://github.com/GenoJ83/docker-compose-validator/releases/tag/v1.1.0)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

A **zero-dependency static Docker Compose security linter**, **host port collision detector**, and **SARIF 2.1.0** GitHub Code Scanning exporter. Catch container privilege escalations, mounted Docker sockets, hardcoded environment secrets, unpinned `:latest` tags, and missing healthchecks before they reach production.

---

## Table of Contents

- [Architecture & Scanning Flow](#architecture--scanning-flow)
- [Key Capabilities](#key-capabilities)
- [Installation](#installation)
- [CLI Reference & Quickstart](#cli-reference--quickstart)
- [Security & Reliability Rule Catalog](#security--reliability-rule-catalog)
- [Captured Audit Output](#captured-audit-output)
- [GitHub Actions SARIF Integration](#github-actions-sarif-integration)
- [Project Structure](#project-structure)
- [Testing & CI Quality Gates](#testing--ci-quality-gates)
- [Contributing & Security](#contributing--security)

---

## Architecture & Scanning Flow

```mermaid
flowchart LR
    YML["docker-compose.yml"] --> Parser["ComposeParser (Zero-Dep YAML Parser)"]
    Parser --> Model["ComposeService Models (Ports, Volumes, Env, Security Flags)"]
    Model --> Rules["ComposeValidator Rule Engine (DCV001–DCV008)"]
    Rules --> Table["Terminal Security Report"]
    Rules --> JSON["Structured JSON Findings"]
    Rules --> SARIF["SARIF 2.1.0 (GitHub Code Scanning)"]
    Rules --> Gate["Severity Exit Gate (--fail-level low|medium|high|critical|none)"]
```

---

## Key Capabilities

- **Zero External Dependencies**: Uses a built-in indentation-aware Compose YAML parser (`src/parsers/compose_parser.py`), requiring zero pip dependencies to execute in minimal CI containers.
- **8 Security & Reliability Rules (`DCV001`–`DCV008`)**: Detects critical container escapes (`privileged: true`, `/var/run/docker.sock` mounts), host network exposure, hardcoded secrets in `environment`, unpinned image tags, host port collisions, missing healthchecks, and missing restart policies.
- **Configurable CI Severity Gating**: Control build failure thresholds via `--fail-level critical|high|medium|low|none`.
- **Native SARIF 2.1.0 Export**: Upload findings directly to the GitHub Security tab with `--format sarif`.
- **Side-by-Side Reference Fixtures**: Ships both `examples/vulnerable-compose.yml` (triggers 10 findings, exit `1`) and `examples/hardened-compose.yml` (0 findings, exit `0`).

---

## Installation

```bash
git clone https://github.com/GenoJ83/docker-compose-validator.git
cd docker-compose-validator

pip install -e ".[dev]"
```

---

## CLI Reference & Quickstart

```bash
# Audit a vulnerable compose file (exits 1 on HIGH/CRITICAL findings)
python -m src.cli --input examples/vulnerable-compose.yml

# Verify a hardened compose file with strict threshold (exits 0)
python -m src.cli --input examples/hardened-compose.yml --fail-level low

# Emit JSON findings
python -m src.cli --input examples/vulnerable-compose.yml --json --fail-level none

# Export SARIF 2.1.0 for GitHub Code Scanning
python -m src.cli --input examples/vulnerable-compose.yml --format sarif --fail-level none > compose-audit.sarif
```

### CLI Options

| Flag | Default | Description |
|---|---|---|
| `--input`, `-i` | *(optional)* | Path to `docker-compose.yml` |
| `--format` | `table` | Output format: `table`, `json`, or `sarif` |
| `--json` | `False` | Shorthand for `--format json` |
| `--fail-level` | `high` | Minimum finding severity that returns exit code `1` (`low`, `medium`, `high`, `critical`, `none`) |
| `--version` | — | Display installed CLI version |

---

## Security & Reliability Rule Catalog

| Rule ID | Severity | Check | Remediation |
|---|---|---|---|
| `DCV001` | `HIGH` | Unpinned image (`:latest` or no tag) | Pin an explicit immutable version tag or SHA-256 digest |
| `DCV002` | `HIGH` | Duplicate host port mapped by multiple services | Assign distinct host ports per service |
| `DCV003` | `CRITICAL` | `privileged: true` enabled | Remove `privileged: true` and grant only specific capabilities |
| `DCV004` | `HIGH` | `network_mode: host` configured | Use isolated bridge networks with explicit port bindings |
| `DCV005` | `CRITICAL` | `/var/run/docker.sock` bind mount | Avoid mounting the Docker socket or isolate behind a read-only proxy |
| `DCV006` | `HIGH` | Hardcoded secret in `environment` (`PASSWORD`/`SECRET`/`TOKEN`/`API_KEY`) | Reference secrets via `${VAR}` interpolation or Docker secrets |
| `DCV007` | `MEDIUM` | Missing `healthcheck` block | Add a `healthcheck` probe for orchestrator self-healing |
| `DCV008` | `LOW` | Missing `restart` policy | Configure `restart: unless-stopped` or `on-failure` |

---

## Captured Audit Output

### Vulnerable Fixture (`examples/vulnerable-compose.yml`, exit code `1`)

```text
Docker Compose Security Audit (examples/vulnerable-compose.yml — 2 services)
  [HIGH    ] DCV001 (web) Service 'web' uses unpinned image tag 'nginx:latest'
  [CRITICAL] DCV003 (web) Service 'web' runs in privileged mode (full host root access)
  [CRITICAL] DCV005 (web) Service 'web' mounts the host Docker daemon socket (/var/run/docker.sock:/var/run/docker.sock)
  [HIGH    ] DCV006 (web) Hardcoded secret detected in environment variable 'DB_PASSWORD'
  [MEDIUM  ] DCV007 (web) Service 'web' defines no container healthcheck
  [LOW     ] DCV008 (web) Service 'web' defines no restart policy
  [HIGH    ] DCV002 (api) Port collision detected for host port 8080 (already bound by 'web')
  [HIGH    ] DCV004 (api) Service 'api' shares the host network namespace
  [MEDIUM  ] DCV007 (api) Service 'api' defines no container healthcheck
  [LOW     ] DCV008 (api) Service 'api' defines no restart policy
```

### Hardened Fixture (`examples/hardened-compose.yml`, exit code `0`)

```text
Docker Compose Security Audit (examples/hardened-compose.yml — 2 services)
  PASSED: 0 security or reliability issues found.
```

---

## GitHub Actions SARIF Integration

```yaml
- name: Audit Docker Compose security
  run: |
    compose-val --input docker-compose.yml --format sarif --fail-level none > compose.sarif
- name: Upload SARIF to GitHub Code Scanning
  uses: github/codeql-action/upload-sarif@v3
  with:
    sarif_file: compose.sarif
```

---

## Project Structure

```text
docker-compose-validator/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── workflows/ci.yml              # Python 3.10–3.12 matrix (Ruff, Mypy, Pytest + Coverage)
├── examples/
│   ├── vulnerable-compose.yml        # Intentionally insecure reference compose file
│   └── hardened-compose.yml          # Production-hardened reference compose file
├── src/
│   ├── cli.py                        # `compose-val` CLI entrypoint
│   ├── core/compose_model.py         # ComposeService & ValidationFinding models
│   ├── parsers/compose_parser.py     # Zero-dep indentation-aware Compose YAML parser
│   └── engine/validator.py           # DCV001–DCV008 rule engine & SARIF 2.1.0 exporter
├── tests/
│   └── test_e2e_compose_cli.py       # Vulnerable vs. hardened, SARIF & CLI exit-code tests
└── pyproject.toml
```

---

## Testing & CI Quality Gates

```bash
ruff check src/core/compose_model.py src/parsers/compose_parser.py src/engine/validator.py src/cli.py tests/test_e2e_compose_cli.py
mypy src/core/compose_model.py src/parsers/compose_parser.py src/engine/validator.py src/cli.py
PYTHONPATH=. pytest --cov=src/core --cov=src/parsers --cov=src/engine --cov-report=term-missing tests/
```

---

## Contributing & Security

- Contribution guide: [CONTRIBUTING.md](CONTRIBUTING.md)
- Security policy: [SECURITY.md](SECURITY.md)
- License: [MIT License](LICENSE)
