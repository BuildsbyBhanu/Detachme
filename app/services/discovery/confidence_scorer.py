from typing import List, Optional, Dict, Any


class ConfidenceScorer:
    """Combine multiple signals into a final detection confidence score (0.0–1.0)."""

    WEIGHTS = {
        "known_service_match": 0.40,
        "evidence_signal": 0.25,
        "domain_popularity": 0.15,
        "category_specificity": 0.10,
        "recency_boost": 0.10,
    }

    KNOWN_DOMAINS = {
        "facebook.com", "instagram.com", "twitter.com", "x.com", "linkedin.com",
        "tiktok.com", "snapchat.com", "reddit.com", "discord.com", "twitch.tv",
        "amazon.com", "ebay.com", "etsy.com", "aliexpress.com", "walmart.com",
        "netflix.com", "hulu.com", "spotify.com", "youtube.com", "apple.com",
        "google.com", "microsoft.com", "github.com", "gitlab.com", "stackoverflow.com",
        "paypal.com", "stripe.com", "chase.com", "bankofamerica.com", "wellsfargo.com",
        "indeed.com", "linkedin.com/jobs", "glassdoor.com", "upwork.com", "fiverr.com",
        "expedia.com", "airbnb.com", "booking.com", "kayak.com",
        "slack.com", "notion.so", "dropbox.com", "zoom.us", "adobe.com",
    }

    HIGH_CONFIDENCE_CATEGORIES = {"Shopping", "Social Media", "Finance", "Job Portals"}
    MEDIUM_CONFIDENCE_CATEGORIES = {"Education", "Entertainment", "Travel", "Productivity"}

    def score(
        self,
        *,
        service_match: bool,
        evidence_signals: int = 0,
        is_popular_domain: bool = True,
        category: Optional[str] = None,
        recency_days: int = 365,
    ) -> float:
        total = 0.0
        w = self.WEIGHTS

        # Known service match
        total += w["known_service_match"] if service_match else 0.0

        # Evidence signals – scale linearly up to 3
        evidence_score = min(evidence_signals / 3.0, 1.0)
        total += w["evidence_signal"] * evidence_score

        # Domain popularity
        total += w["domain_popularity"] if is_popular_domain else 0.3

        # Category specificity
        if category in self.HIGH_CONFIDENCE_CATEGORIES:
            total += w["category_specificity"]
        elif category in self.MEDIUM_CONFIDENCE_CATEGORIES:
            total += w["category_specificity"] * 0.6
        else:
            total += w["category_specificity"] * 0.3

        # Recency boost
        recency_factor = max(0.0, min(1.0, 1.0 - (recency_days / 365.0)))
        total += w["recency_boost"] * recency_factor

        return round(min(total, 1.0), 2)

    @staticmethod
    def classify_confidence(score: float) -> str:
        if score >= 0.80:
            return "high"
        if score >= 0.50:
            return "medium"
        return "low"

    @staticmethod
    def get_threshold(level: str) -> float:
        thresholds = {"high": 0.80, "medium": 0.50, "low": 0.20}
        return thresholds[level]
