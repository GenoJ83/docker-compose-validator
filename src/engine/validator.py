from typing import List, Dict, Any
from src.core.compose_model import ComposeService

class ComposeValidator:
    @staticmethod
    def validate_services(services: List[ComposeService]) -> List[str]:
        issues = []
        allocated_ports = set()
        for svc in services:
            if not svc.is_image_pinned():
                issues.append(f"Service '{svc.name}' uses unpinned image tag '{svc.image}'")
            for p in svc.ports:
                host_port = p.split(":")[0] if ":" in p else p
                if host_port in allocated_ports:
                    issues.append(f"Port collision detected for host port {host_port} in service '{svc.name}'")
                allocated_ports.add(host_port)
        return issues
