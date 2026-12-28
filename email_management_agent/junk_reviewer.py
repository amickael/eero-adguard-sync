"""
Junk Email Reviewer Module
Reviews junk/spam folder to ensure no legitimate emails were filtered.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from .email_analyzer import EmailAnalyzer, EmailCategory

@dataclass
class JunkReviewResult:
    """Result of junk email review"""
    message_id: str
    subject: str
    sender: str
    received_date: datetime
    is_legitimate: bool
    confidence: float
    reason: str
    action_taken: Optional[str] = None

class JunkEmailReviewer:
    """Reviews junk emails to identify false positives"""
    
    def __init__(self):
        self.analyzer = EmailAnalyzer()
        self.legitimate_senders = set()
        self.blocked_senders = set()
    
    def review_junk_emails(self, junk_emails: List[Dict], days_to_review: int = 7) -> List[JunkReviewResult]:
        """Review junk emails from the last N days"""
        cutoff_date = datetime.now() - timedelta(days=days_to_review)
        results = []
        
        for email in junk_emails:
            received_date = email.get('receivedDateTime', '')
            try:
                received_dt = datetime.fromisoformat(received_date.replace('Z', '+00:00'))
            except:
                received_dt = datetime.now()
            
            if received_dt < cutoff_date:
                continue
            
            analysis = self.analyzer.analyze_email(email)
            is_legitimate, confidence, reason = self._determine_legitimacy(email, analysis)
            
            result = JunkReviewResult(
                message_id=email.get('id', ''),
                subject=analysis.subject,
                sender=analysis.sender,
                received_date=received_dt,
                is_legitimate=is_legitimate,
                confidence=confidence,
                reason=reason
            )
            results.append(result)
        
        return results
    
    def _determine_legitimacy(self, email: Dict, analysis) -> Tuple[bool, float, str]:
        """Determine if a junk email is actually legitimate"""
        subject = email.get('subject', '').lower()
        body = email.get('body', {}).get('content', '').lower()
        sender = email.get('from', {}).get('emailAddress', {}).get('address', '').lower()
        sender_name = email.get('from', {}).get('emailAddress', {}).get('name', '').lower()
        
        text = f"{subject} {body}"
        
        legitimate_indicators = [
            r'@company\.com$', r'@outlook\.com$', r'@gmail\.com$',
            r'@microsoft\.com', r'@amazon\.com', r'@paypal\.com',
            r'@bank', r'@account', r'@invoice', r'@order'
        ]
        
        if sender in self.legitimate_senders:
            return True, 0.95, "Sender in legitimate list"
        
        legitimate_count = sum(1 for pattern in legitimate_indicators 
                            if sender and sender.endswith(pattern.replace(r'$', '').replace(r'\.', '.')))
        
        if sender_name and self._is_likely_personal(sender_name):
            return True, 0.85, "Likely personal contact"
        
        important_keywords = [
            'invoice', 'payment', 'account', 'security', 'password',
            'order', 'shipping', 'delivery', 'meeting', 'appointment'
        ]
        
        important_count = sum(1 for keyword in important_keywords if keyword in text)
        
        if important_count >= 3:
            return True, 0.80, f"Contains {important_count} important keywords"
        elif important_count >= 1:
            return True, 0.65, f"Contains {important_count} important keyword(s)"
        
        spam_indicators = [
            r'winner', r'congratulations', r'free money', r'click here',
            r'limited time', r'act now', r'urgent action'
        ]
        
        spam_count = sum(1 for pattern in spam_indicators if pattern in text)
        
        if spam_count >= 2:
            self.blocked_senders.add(sender)
            return False, 0.85, f"Contains {spam_count} spam indicators"
        
        return True, 0.50, "No clear spam indicators"
    
    def _is_likely_personal(self, name: str) -> bool:
        """Check if sender name looks like a personal contact"""
        if ' ' in name and len(name.split()) >= 2:
            generic_names = ['support', 'noreply', 'newsletter', 'admin', 'service']
            if not any(generic in name.lower() for generic in generic_names):
                return True
        return False
    
    def review_and_move(self, junk_emails: List[Dict], days_to_review: int = 7) -> Dict:
        """Review junk emails and return move recommendations"""
        results = self.review_junk_emails(junk_emails, days_to_review)
        
        to_move = [r for r in results if r.is_legitimate and r.confidence > 0.7]
        to_keep = [r for r in results if not r.is_legitimate or r.confidence <= 0.7]
        
        return {
            'total_reviewed': len(results),
            'legitimate_found': len(to_move),
            'recommendations': {
                'move_to_inbox': to_move,
                'keep_in_junk': to_keep
            },
            'summary': {
                'total_emails': len(results),
                'legitimate_count': len(to_move),
                'spam_count': len(to_keep),
                'legitimate_percentage': (len(to_move) / len(results) * 100) if results else 0
            }
        }