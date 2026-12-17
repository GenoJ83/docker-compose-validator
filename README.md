# Docker Compose Validator

[![CI](https://github.com/GenoJ83/docker-compose-validator/actions/workflows/ci.yml/badge.svg)](https://github.com/GenoJ83/docker-compose-validator/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%20|%203.11%20|%203.12-blue)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)

Zero-dependency static **Docker Compose security linter**, **port collision detector**, and **SARIF 2.1.0** GitHub Code Scanning exporter designed for fast local checks and CI pull-request gates.

## Quickstart

```bash
pip install -e .

# Audit a vulnerable compose file (exits 1 on HIGH/CRITICAL findings)
python -m src.cli --input examples/vulnerable-compose.yml

# Verify a hardened compose file (exits 0)
python -m src.cli --input examples/hardened-compose.yml --fail-level low

# Export SARIF 2.1.0 for GitHub Code Scanning
python -m src.cli --input examples/vulnerable-compose.yml --format sarif --fail-level none
```

## Captured Security Audit Output (`examples/vulnerable-compose.yml`)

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

## Running Tests & Quality Gates

```bash
ruff check src/core/compose_model.py src/parsers/compose_parser.py src/engine/validator.py src/cli.py tests/test_e2e_compose_cli.py
mypy src/core/compose_model.py src/parsers/compose_parser.py src/engine/validator.py src/cli.py
pytest --cov=src/core --cov=src/parsers --cov=src/engine --cov-report=term-missing tests/
```
