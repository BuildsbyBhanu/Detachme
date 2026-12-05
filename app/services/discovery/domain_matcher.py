import json
from pathlib import Path
from typing import List, Dict, Optional, Any

_DB_PATH = Path(__file__).parent.parent.parent.parent / "app" / "services" / "discovery" / "service_database.json"


class DomainMatcher:
    """Match a discovered domain against the local service database."""

    def __init__(self, db_path: Optional[Path] = None):
        self._db_path = db_path or _DB_PATH
        self._services: List[Dict[str, Any]] = []
        self._domain_index: Dict[str, int] = {}
        self._reload()

    def _reload(self):
        try:
            with open(self._db_path, encoding="utf-8") as f:
                raw = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            raw = []
        self._services = raw
        self._domain_index = {}
        for idx, svc in enumerate(raw):
            domains_to_index = [svc.get("domain", "")]
            alt = svc.get("alternative_domains") or []
            if isinstance(alt, list):
                domains_to_index.extend(alt)
            for d in domains_to_index:
                if d:
                    self._domain_index[d.lower()] = idx

    def match(self, domain: str) -> Optional[Dict[str, Any]]:
        """Return the service dict whose domain matches *domain*, else None."""
        return self._services[self._domain_index.get(domain.lower())] if domain.lower() in self._domain_index else None

    def match_multiple(self, domains: List[str]) -> List[Dict[str, Any]]:
        return [s for s in (self.match(d) for d in domains) if s is not None]

    def get_all(self) -> List[Dict[str, Any]]:
        return self._services

    def reload(self):
        self._reload()
