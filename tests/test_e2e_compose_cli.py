"""End-to-end tests for Docker Compose YAML security linting, SARIF export, and CLI exit gates."""
from __future__ import annotations

import json
import subprocess
import sys

from src.engine.validator import ComposeValidator
from src.parsers.compose_parser import ComposeParser


def test_vulnerable_compose_triggers_critical_and_high_rules():
    svcs = ComposeParser.parse_file("examples/vulnerable-compose.yml")
    assert len(svcs) == 2
    findings = ComposeValidator.audit_services(svcs)
    rule_ids = {f.rule_id for f in findings}
    assert {"DCV001", "DCV002", "DCV003", "DCV004", "DCV005", "DCV006"}.issubset(rule_ids)


def test_hardened_compose_passes_with_zero_findings():
    svcs = ComposeParser.parse_file("examples/hardened-compose.yml")
    assert len(svcs) == 2
    assert ComposeValidator.audit_services(svcs) == []


def test_compose_cli_exit_codes_json_and_sarif():
    p_vuln = subprocess.run(
        [sys.executable, "-m", "src.cli", "--input", "examples/vulnerable-compose.yml", "--json"],
        capture_output=True, text=True,
    )
    assert p_vuln.returncode == 1
    data = json.loads(p_vuln.stdout)
    assert data["finding_count"] >= 6

    p_sarif = subprocess.run(
        [sys.executable, "-m", "src.cli", "--input", "examples/vulnerable-compose.yml", "--format", "sarif", "--fail-level", "none"],
        capture_output=True, text=True, check=True,
    )
    sarif = json.loads(p_sarif.stdout)
    assert sarif["version"] == "2.1.0"
    assert len(sarif["runs"][0]["results"]) >= 6

    p_ok = subprocess.run(
        [sys.executable, "-m", "src.cli", "--input", "examples/hardened-compose.yml", "--fail-level", "low"],
        capture_output=True, text=True, check=True,
    )
    assert "PASSED" in p_ok.stdout
