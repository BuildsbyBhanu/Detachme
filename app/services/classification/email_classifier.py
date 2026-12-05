import re
from typing import List, Optional
from collections import Counter


class EmailClassifier:
    """Classify an email by its content and sender into a categorical bucket."""

    CATEGORIES = [
        "Shopping", "Social Media", "Finance", "Education",
        "Entertainment", "Job Portals", "Travel", "Productivity",
        "Health", "News", "Marketing/Spam", "Utilities", "Other",
    ]

    RULES: List[tuple] = [
        # (compiled pattern, category)
        (re.compile(r"\b(order|shipping|delivery|tracking|purchase|receipt)\b", re.I), "Shopping"),
        (re.compile(r"\b(discount|sale|offer|coupon|deal|promo)\b", re.I), "Shopping"),
        (re.compile(r"\b(facebook|instagram|twitter|x\.com|linkedin|tiktok|snapchat|reddit|discord)\b", re.I), "Social Media"),
        (re.compile(r"\b(login|verify|security|alert|unusual)\b", re.I), "Social Media"),
        (re.compile(r"\b(bank|payment|invoice|subscription|billing|paypal|stripe|transfer)\b", re.I), "Finance"),
        (re.compile(r"\b(course|enrollment|grade|tutorial|learning|certificate)\b", re.I), "Education"),
        (re.compile(r"\b(movie|streaming|series|episode|show|music|concert)\b", re.I), "Entertainment"),
        (re.compile(r"\b(job|interview|hiring|application|resume|salary)\b", re.I), "Job Portals"),
        (re.compile(r"\b(flight|hotel|booking|travel|vacation|itinerary)\b", re.I), "Travel"),
        (re.compile(r"\b(slack|zoom|notion|drive|docs|calendar|trello|asana)\b", re.I), "Productivity"),
        (re.compile(r"\b(newsletter|digest|weekly|daily briefing)\b", re.I), "News"),
        (re.compile(r"\b(unsubscribe|promotional|marketing)\b", re.I), "Marketing/Spam"),
    ]

    def classify(self, subject: str, body: str, sender_domain: Optional[str] = None) -> tuple:
        """Return (category, confidence) based on keyword rules."""
        combined = f"{subject} {body}"
        scores: Counter = Counter()
        for pattern, category in self.RULES:
            if pattern.search(combined):
                scores[category] += 1

        if not scores:
            return "Other", 0.15

        top_cat = scores.most_common(1)[0]
        total_hits = sum(scores.values())
        confidence = min(top_cat[1] / max(total_hits, 1), 1.0)
        return top_cat[0], round(confidence, 2)
