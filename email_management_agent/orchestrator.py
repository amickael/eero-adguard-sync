"""
Email Management Agent Orchestrator
Coordinates all agent components and manages execution flow.
"""
from typing import Dict, List, Optional
from datetime import datetime
from .email_analyzer import EmailAnalyzer, EmailAnalysis, EmailLabel
from .junk_reviewer import JunkEmailReviewer, JunkReviewResult
from .review_manager import ReviewManager
from .optimization_engine import OptimizationEngine
from .email_fetcher import OutlookEmailFetcher

class EmailAgentOrchestrator:
    """Main orchestrator for email management agent"""
    
    def __init__(self, outlook_fetcher: Optional[OutlookEmailFetcher] = None):
        self.analyzer = EmailAnalyzer()
        self.junk_reviewer = JunkEmailReviewer()
        self.review_manager = ReviewManager()
        self.optimization_engine = OptimizationEngine()
        self.outlook_fetcher = outlook_fetcher
        
    def process_inbox(self, emails: List[Dict]) -> Dict:
        """Process inbox emails"""
        analyses = self.analyzer.batch_analyze(emails)
        
        return {
            'total_emails': len(emails),
            'analyzed': len(analyses),
            'noise_emails': len([a for a in analyses if a.is_noise]),
            'action_required': len([a for a in analyses if a.needs_action]),
            'by_category': self._group_by_category(analyses),
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def review_junk_folder(self, junk_emails: List[Dict], days: int = 7) -> Dict:
        """Review junk folder"""
        results = self.junk_reviewer.review_junk_emails(junk_emails, days)
        
        return self.junk_reviewer.review_and_move(junk_emails, days)
    
    def create_review_tasks(self, emails: List[Dict]) -> List[Dict]:
        """Create ToDo tasks for emails needing action"""
        analyses = self.analyzer.batch_analyze(emails)
        return self.review_manager.create_review_tasks(analyses)
    
    def get_optimization_recommendations(self, emails: List[Dict]) -> List[Dict]:
        """Get optimization recommendations"""
        return self.optimization_engine.get_recommendations(emails)
    
    def _group_by_category(self, analyses: List[EmailAnalysis]) -> Dict:
        """Group analyses by category"""
        groups = {}
        for analysis in analyses:
            cat = analysis.category.value
            groups[cat] = groups.get(cat, 0) + 1
        return groups
    
    def _group_by_label(self, analyses: List[EmailAnalysis]) -> Dict:
        """Group analyses by labels"""
        groups = {}
        for analysis in analyses:
            for label in analysis.labels:
                label_name = label.value
                groups[label_name] = groups.get(label_name, 0) + 1
        return groups
    
    def get_label_summary(self, analyses: List[EmailAnalysis]) -> Dict:
        """Get summary of emails by label"""
        return {
            'by_category': self._group_by_category(analyses),
            'by_label': self._group_by_label(analyses),
            'high_priority': len(self.analyzer.get_high_priority_emails(analyses)),
            'follow_up': len(self.analyzer.get_follow_up_emails(analyses)),
            'action_items': len(self.analyzer.get_action_items_emails(analyses))
        }
    
    def fetch_outlook_emails(
        self,
        folder: str = "inbox",
        search_query: Optional[str] = None,
        limit: int = 50,
        date_range_days: int = 30
    ) -> List[Dict]:
        """
        Fetch emails from Outlook using Graph API.
        
        Args:
            folder: Outlook folder to fetch from (inbox, junk, sentitems, drafts)
            search_query: Optional OData filter for searching
            limit: Maximum number of emails to fetch
            date_range_days: Number of days to look back
            
        Returns:
            List of email dictionaries from Outlook
        """
        if not self.outlook_fetcher:
            raise ValueError("OutlookEmailFetcher not configured. Initialize orchestrator with outlook_fetcher parameter.")
        
        return self.outlook_fetcher.fetch_emails(
            folder=folder,
            search_query=search_query,
            limit=limit,
            date_range_days=date_range_days
        )
    
    def search_outlook_emails(
        self,
        search_term: str,
        folder: str = "inbox",
        limit: int = 100
    ) -> List[Dict]:
        """
        Search for specific emails in Outlook.
        
        Args:
            search_term: Search term to look for in subject/body
            folder: Folder to search in (default: inbox)
            limit: Maximum results to return
            
        Returns:
            List of matching email dictionaries
        """
        if not self.outlook_fetcher:
            raise ValueError("OutlookEmailFetcher not configured.")
        
        return self.outlook_fetcher.search_emails(
            search_term=search_term,
            folder=folder,
            limit=limit
        )
    
    def get_microsoft_family_safety_emails(
        self,
        limit: int = 100,
        days_back: int = 90
    ) -> List[Dict]:
        """
        Fetch Microsoft Family Safety related emails from Outlook.
        
        Args:
            limit: Maximum emails to fetch
            days_back: Number of days to search back
            
        Returns:
            List of Microsoft Family Safety email dictionaries
        """
        if not self.outlook_fetcher:
            raise ValueError("OutlookEmailFetcher not configured.")
        
        return self.outlook_fetcher.get_microsoft_family_safety_emails(
            limit=limit,
            days_back=days_back
        )
    
    def test_outlook_connection(self) -> Dict:
        """
        Test the Outlook API connection.
        
        Returns:
            Dictionary with connection status and user info
        """
        if not self.outlook_fetcher:
            return {
                "status": "error",
                "message": "OutlookEmailFetcher not configured.",
                "email": None
            }
        
        return self.outlook_fetcher.test_connection()