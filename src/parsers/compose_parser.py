"""Indentation-aware zero-dependency Docker Compose YAML parser."""
from __future__ import annotations

import pathlib
from typing import List

from src.core.compose_model import ComposeService


def _unquote(val: str) -> str:
    v = val.strip()
    if len(v) >= 2 and v[0] == v[-1] and v[0] in ("'", '"'):
        return v[1:-1]
    return v


class ComposeParser:
    @staticmethod
    def parse_yaml(text: str) -> List[ComposeService]:
        services: List[ComposeService] = []
        in_services = False
        services_indent = -1
        svc_indent = -1
        current: ComposeService | None = None
        section: str | None = None

        for raw in text.splitlines():
            if not raw.strip() or raw.lstrip().startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            stripped = raw.strip()

            if stripped == "services:":
                in_services = True
                services_indent = indent
                current = None
                section = None
                continue
            if in_services and indent <= services_indent and not stripped.startswith("-"):
                in_services = False
                current = None
                section = None
                continue
            if not in_services:
                continue

            if svc_indent == -1 or (indent == svc_indent and stripped.endswith(":") and not stripped.startswith("-")):
                if stripped.endswith(":") and not stripped.startswith("-"):
                    svc_indent = indent
                    current = ComposeService(name=stripped[:-1].strip())
                    services.append(current)
                    section = None
                    continue

            if current is None:
                continue

            if indent > svc_indent:
                if stripped.startswith("- "):
                    item = _unquote(stripped[2:].strip())
                    if section == "ports":
                        current.ports.append(item)
                    elif section == "volumes":
                        current.volumes.append(item)
                    elif section == "environment" and "=" in item:
                        k, v = item.split("=", 1)
                        current.environment[k.strip()] = _unquote(v)
                elif ":" in stripped:
                    key, val = stripped.split(":", 1)
                    key = key.strip()
                    val = _unquote(val.strip())
                    if section == "environment" and indent > svc_indent + 2 and val:
                        current.environment[key] = val
                        continue
                    if key in ("ports", "volumes", "environment", "healthcheck"):
                        section = key
                        if key == "healthcheck":
                            current.has_healthcheck = True
                    elif key == "image":
                        current.image = val
                        section = None
                    elif key == "privileged":
                        current.privileged = val.lower() == "true"
                        section = None
                    elif key == "network_mode":
                        current.network_mode = val
                        section = None
                    elif key == "restart":
                        current.restart = val
                        section = None
                    elif key == "user":
                        current.user = val
                        section = None
                    elif indent == svc_indent + 2:
                        section = key
        return services

    @classmethod
    def parse_mock_yaml(cls, text: str) -> List[ComposeService]:
        """Backward-compatible parser supporting both real Compose YAML and flat mock snippets."""
        parsed = cls.parse_yaml(text)
        if parsed:
            return parsed
        services: List[ComposeService] = []
        current_service: ComposeService | None = None
        for line in text.splitlines():
            s = line.strip()
            if s.endswith(":") and not s.startswith("-") and not s.startswith("version") and not s.startswith("services"):
                current_service = ComposeService(name=s[:-1])
                services.append(current_service)
            elif current_service and s.startswith("image:"):
                current_service.image = _unquote(s.split(":", 1)[1])
            elif current_service and s.startswith("-") and ":" in s:
                cleaned_port = "".join(ch for ch in s if ch not in ("-", '"', "'")).strip()
                current_service.ports.append(cleaned_port)
        return services

    @classmethod
    def parse_file(cls, path: str | pathlib.Path) -> List[ComposeService]:
        return cls.parse_yaml(pathlib.Path(path).read_text(encoding="utf-8"))
