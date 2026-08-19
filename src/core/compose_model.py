from typing import Dict, List, Any

class ComposeService:
    def __init__(self, name: str, image: str = "", ports: List[str] = None, volumes: List[str] = None):
        self.name = name
        self.image = image
        self.ports = ports or []
        self.volumes = volumes or []

    def is_image_pinned(self) -> bool:
        if not self.image or ":latest" in self.image or ":" not in self.image:
            return False
        return True
