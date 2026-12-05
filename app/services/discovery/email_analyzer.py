import re
from typing import List, Dict, Optional, Any
from dataclasses import dataclass


@dataclass
class RegistrationEvidence:
    email: str
    domain: Optional[str]
    evidence_type: str
    confidence_score: float
    metadata: Dict[str, Any]


class EmailAnalyzer:
    """Analyse received emails to find evidence of account registrations on third‑party services."""

    # Patterns that indicate a registration / signup flow
    _SIGNUP_PATTERNS = [
        re.compile(r"welcome\s+to\s+[^\s]+", re.IGNORECASE),
        re.compile(r"your\s+(account|username|login)\s+is\s+", re.IGNORECASE),
        re.compile(r"verify\s+your\s+email", re.IGNORECASE),
        re.compile(r"confirm\s+your\s+email", re.IGNORECASE),
        re.compile(r"signup", re.IGNORECASE),
        re.compile(r"registration", re.IGNORECASE),
        re.compile(r"create\s+password", re.IGNORECASE),
        re.compile(r"you\'?ve\s+been\s+invited", re.IGNORECASE),
        re.compile(r"activate\s+your\s+account", re.IGNORECASE),
        re.compile(r"please\s+verify", re.IGNORECASE),
    ]

    # Patterns indicating a login / auth email
    _LOGIN_PATTERNS = [
        re.compile(r"your\s+verification\s+code", re.IGNORECASE),
        re.compile(r"log\s+in\s+code", re.IGNORECASE),
        re.compile(r"sign\s+in\s+code", re.IGNORECASE),
        re.compile(r"authentication\s+code", re.IGNORECASE),
        re.compile(r"one\s?time\s+passcode", re.IGNORECASE),
    ]

    # Common patterns for extracting the service name from an email subject or body
    _SERVICE_NAME_PATTERN = re.compile(
        r"^\[([^\]]+)\]\s*|^(.*?)[?:]\s*",
        re.IGNORECASE,
    )

    def __init__(self):
        self._service_cache: Dict[str, RegistrationEvidence] = {}

    def analyze_email(self, subject: str, body: str, sender_domain: Optional[str]) -> List[RegistrationEvidence]:
        """Return list of possible registration evidence found in a single email."""
        evidence_list: List[RegistrationEvidence] = []
        combined_text = f"{subject} {body}"

        for pattern in self._SIGNUP_PATTERNS:
            if pattern.search(combined_text):
                svc = self._extract_service_name(subject, sender_domain)
                evidence_list.append(RegistrationEvidence(
                    email="",
                    domain=sender_domain,
                    evidence_type="email_confirmation",
                    confidence_score=0.85,
                    metadata={"pattern_matched": pattern.pattern, "context": combined_text[:200]},
                ))
                break  # one strong signal is enough per email

        for pattern in self._LOGIN_PATTERNS:
            if pattern.search(combined_text):
                svc = self._extract_service_name(subject, sender_domain)
                evidence_list.append(RegistrationEvidence(
                    email="",
                    domain=sender_domain,
                    evidence_type="login_activity",
                    confidence_score=0.60,
                    metadata={"pattern_matched": pattern.pattern},
                ))
                break

        return evidence_list

    def _extract_service_name(self, subject: str, sender_domain: Optional[str]) -> str:
        """Attempt to pull the service name from subject line; fall back to domain."""
        m = self._SERVICE_NAME_PATTERN.match(subject.strip())
        if m:
            return m.group(1) or (sender_domain or "unknown")
        if sender_domain:
            return sender_domain.split(".")[0]
        return "unknown"

    def clear_cache(self):
        self._service_cache.clear()
