"""Classification service package."""
from app.services.classification.email_classifier import EmailClassifier
from app.services.classification.sender_analyzer import SenderAnalyzer

__all__ = ["EmailClassifier", "SenderAnalyzer"]