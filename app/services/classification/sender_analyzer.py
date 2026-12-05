from typing import List, Dict, Optional, Any
from collections import defaultdict
import re


SENDER_PATTERNS = [
    (re.compile(r"newsletter"), "Marketing/Spam"),
    (re.compile(r"no[-_]?reply"), "Notification"),
    (re.compile(r"noreply"), "Notification"),
    (re.compile(r"support|helpdesk"), "Support"),
    (re.compile(r"billing|invoice|payment"), "Finance"),
    (re.compile(r"security|alert|notify"), "Security"),
    (re.compile(r"offers|deals|promo"), "Marketing/Spam"),
    (re.compile(r"notifications?"), "Notification"),
    (re.compile(r"updates?|digest"), "Newsletter"),
    (re.compile(r"(linkedin|email|newsletter)\.com"), "Professional"),
]


class SenderAnalyzer:
    """Analyze senders to detect patterns and assign sub-categories."""

    def __init__(self):
        self._user_patterns: Dict[str, List[Dict[str, Any]]] = defaultdict(list)

    def analyze_sender(
        self,
        sender_email: str,
        display_name: Optional[str] = None,
        sender_domain: Optional[str] = None,
    ) -> dict:
        """Return analysis result for a single sender."""
        base_category, confidence = "Other", 0.5

        sub = "other"
        check_text = f"{sender_email} {display_name or ''}".lower()
        for pattern, cat in SENDER_PATTERNS:
            if pattern.search(check_text):
                sub = cat
                confidence = 0.85
                break

        # Heuristic: long random-looking username often indicates marketing/spam
        user_part = sender_email.split("@")[0] if "@" in sender_email else ""
        if len(user_part) > 20 or re.search(r"[0-9]{4,}", user_part):
            sub = "Marketing/Spam"
            confidence = max(confidence, 0.70)

        return {
            "sender_email": sender_email,
            "display_name": display_name,
            "sender_domain": sender_domain,
            "sub_category": sub,
            "classification_confidence": round(confidence, 2),
            "is_known_marketing": sub == "Marketing/Spam",
            "is_notification": sub == "Notification",
        }

    def update_user_profile(self, user_id: str, sender_analysis: dict):
        self._user_patterns[user_id].append(sender_analysis)

    def get_user_patterns(self, user_id: str) -> List[Dict[str, Any]]:
        return self._user_patterns.get(user_id, [])

    def get_frequent_senders(self, user_id: str, limit: int = 10) -> List[dict]:
        freq: Dict[str, int] = defaultdict(int)
        for entry in self._user_patterns.get(user_id, []):
            freq[entry["sender_email"]] += 1
        return sorted(freq.items(), key=lambda x: x[1], reverse=True)[:limit]
