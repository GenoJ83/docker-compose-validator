"""Domain model for parsed Docker Compose services and security audit findings."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass(frozen=True)
class ValidationFinding:
    rule_id: str
    severity: str  # CRITICAL, HIGH, MEDIUM, LOW
    service: str
    message: str
    remediation: str

    def to_dict(self) -> dict[str, str]:
        return asdict(self)


class ComposeService:
    def __init__(
        self,
        name: str,
        image: str = "",
        ports: List[str] | None = None,
        volumes: List[str] | None = None,
        environment: Dict[str, str] | None = None,
        privileged: bool = False,
        network_mode: str = "",
        restart: str = "",
        has_healthcheck: bool = False,
        user: str = "",
    ) -> None:
        self.name = name
        self.image = image
        self.ports = ports or []
        self.volumes = volumes or []
        self.environment = environment or {}
        self.privileged = privileged
        self.network_mode = network_mode
        self.restart = restart
        self.has_healthcheck = has_healthcheck
        self.user = user

    def is_image_pinned(self) -> bool:
        if not self.image or ":latest" in self.image or ":" not in self.image:
            return False
        return True
