"""Static Docker Compose security and reliability rule engine with SARIF 2.1.0 export."""
from __future__ import annotations

import re
from typing import Any, List

from src.core.compose_model import ComposeService, ValidationFinding

SEVERITY_RANK = {"LOW": 1, "MEDIUM": 2, "HIGH": 3, "CRITICAL": 4}
SECRET_KEY_RE = re.compile(r"(PASSWORD|SECRET|API_KEY|PRIVATE_KEY|TOKEN)", re.IGNORECASE)


class ComposeValidator:
    @staticmethod
    def audit_services(services: List[ComposeService]) -> List[ValidationFinding]:
        findings: List[ValidationFinding] = []
        allocated_ports: dict[str, str] = {}

        for svc in services:
            if svc.image and not svc.is_image_pinned():
                findings.append(ValidationFinding(
                    "DCV001", "HIGH", svc.name,
                    f"Service '{svc.name}' uses unpinned image tag '{svc.image}'",
                    "Pin to an explicit immutable version tag or SHA-256 digest.",
                ))
            for p in svc.ports:
                parts = p.split(":")
                host_port = parts[-2] if len(parts) >= 2 else parts[0]
                if host_port in allocated_ports:
                    findings.append(ValidationFinding(
                        "DCV002", "HIGH", svc.name,
                        f"Port collision detected for host port {host_port} (already bound by '{allocated_ports[host_port]}')",
                        "Assign a distinct host port mapping per service.",
                    ))
                allocated_ports[host_port] = svc.name

            if svc.privileged:
                findings.append(ValidationFinding(
                    "DCV003", "CRITICAL", svc.name,
                    f"Service '{svc.name}' runs in privileged mode (full host root access)",
                    "Remove `privileged: true` and grant only minimal Linux capabilities.",
                ))

            if svc.network_mode.lower() == "host":
                findings.append(ValidationFinding(
                    "DCV004", "HIGH", svc.name,
                    f"Service '{svc.name}' shares the host network namespace",
                    "Use an isolated bridge network with explicit port bindings.",
                ))

            for vol in svc.volumes:
                if "/var/run/docker.sock" in vol:
                    findings.append(ValidationFinding(
                        "DCV005", "CRITICAL", svc.name,
                        f"Service '{svc.name}' mounts the host Docker daemon socket ({vol})",
                        "Avoid mounting docker.sock or isolate behind a read-only proxy.",
                    ))

            for k, v in svc.environment.items():
                if SECRET_KEY_RE.search(k) and v and not v.startswith("${"):
                    findings.append(ValidationFinding(
                        "DCV006", "HIGH", svc.name,
                        f"Hardcoded secret detected in environment variable '{k}'",
                        f"Inject '{k}' via Docker secrets or `${{{k}}}` env interpolation.",
                    ))

            if not svc.has_healthcheck:
                findings.append(ValidationFinding(
                    "DCV007", "MEDIUM", svc.name,
                    f"Service '{svc.name}' defines no container healthcheck",
                    "Add a `healthcheck` block so orchestrators detect unhealthy states.",
                ))

            if not svc.restart:
                findings.append(ValidationFinding(
                    "DCV008", "LOW", svc.name,
                    f"Service '{svc.name}' defines no restart policy",
                    "Set `restart: unless-stopped` or `on-failure`.",
                ))
        return findings

    @classmethod
    def validate_services(cls, services: List[ComposeService]) -> List[str]:
        """Backward-compatible summary messages for image tag & port collision checks."""
        msgs: List[str] = []
        allocated_ports: set[str] = set()
        for svc in services:
            if not svc.is_image_pinned():
                msgs.append(f"Service '{svc.name}' uses unpinned image tag '{svc.image}'")
            for p in svc.ports:
                host_port = p.split(":")[0] if ":" in p else p
                if host_port in allocated_ports:
                    msgs.append(f"Port collision detected for host port {host_port} in service '{svc.name}'")
                allocated_ports.add(host_port)
        return msgs

    @staticmethod
    def to_sarif(findings: List[ValidationFinding], target_file: str) -> dict[str, Any]:
        level_map = {"CRITICAL": "error", "HIGH": "error", "MEDIUM": "warning", "LOW": "note"}
        return {
            "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
            "version": "2.1.0",
            "runs": [
                {
                    "tool": {"driver": {"name": "docker-compose-validator", "version": "1.1.0"}},
                    "results": [
                        {
                            "ruleId": f.rule_id,
                            "level": level_map.get(f.severity, "warning"),
                            "message": {"text": f"{f.message} ({f.remediation})"},
                            "locations": [{"physicalLocation": {"artifactLocation": {"uri": target_file}}}],
                        }
                        for f in findings
                    ],
                }
            ],
        }
