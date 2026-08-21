from typing import Dict, Any, List
from src.core.compose_model import ComposeService

class ComposeParser:
    @staticmethod
    def parse_mock_yaml(text: str) -> List[ComposeService]:
        services = []
        current_service = None
        for line in text.splitlines():
            line = line.strip()
            if line.endswith(":") and not line.startswith("-") and not line.startswith("version") and not line.startswith("services"):
                s_name = line[:-1]
                current_service = ComposeService(name=s_name)
                services.append(current_service)
            elif current_service and line.startswith("image:"):
                current_service.image = line.split(":", 1)[1].strip()
            elif current_service and line.startswith("- "") and ":" in line:
                current_service.ports.append(line.strip("- \""))
        return services
