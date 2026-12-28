"""
Email Management Agent System
A comprehensive solution for email analysis, cleanup, and optimization.
"""

__version__ = "1.0.0"
__author__ = "Email Management Agent"

from .email_analyzer import EmailAnalyzer, EmailCategory
from .junk_reviewer import JunkEmailReviewer
from .review_manager import ReviewManager
from .optimization_engine import OptimizationEngine
from .email_fetcher import OutlookEmailFetcher

# Optional dashboard import
try:
    from .dashboard import EmailDashboard
    __all__ = [
        "EmailAnalyzer",
        "EmailCategory",
        "JunkEmailReviewer",
        "ReviewManager",
        "OptimizationEngine",
        "OutlookEmailFetcher",
        "EmailDashboard"
    ]
except ImportError:
    __all__ = [
        "EmailAnalyzer",
        "EmailCategory",
        "JunkEmailReviewer",
        "ReviewManager",
        "OptimizationEngine",
        "OutlookEmailFetcher"
    ]