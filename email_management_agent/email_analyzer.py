"""
Email Analyzer Module
Analyzes emails to remove noise, categorize, and clean up inbox.
"""
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class EmailCategory(Enum):
    """Email categorization enum"""
    IMPORTANT = "important"
    ACTION_REQUIRED = "action_required"
    NEWSLETTER = "newsletter"
    PROMOTIONAL = "promotional"
    SOCIAL = "social"
    UPDATE = "update"
    PERSONAL = "personal"
    NOISE = "noise"
    UNKNOWN = "unknown"


class EmailLabel(Enum):
    """Email labeling system for better organization"""
    # Priority Labels
    HIGH_PRIORITY = "high_priority"
    MEDIUM_PRIORITY = "medium_priority"
    LOW_PRIORITY = "low_priority"
    
    # Status Labels
    UNREAD = "unread"
    READ = "read"
    REPLIED = "replied"
    FOLLOW_UP = "follow_up"
    ARCHIVED = "archived"
    
    # Action Labels
    NEEDS_REVIEW = "needs_review"
    WAITING_ON_OTHERS = "waiting_on_others"
    PENDING_APPROVAL = "pending_approval"
    URGENT = "urgent"
    
    # Category Labels
    WORK = "work"
    PERSONAL = "personal"
    FINANCE = "finance"
    TRAVEL = "travel"
    HEALTHCARE = "healthcare"
    SHOPPING = "shopping"
    SUBSCRIPTION = "subscription"
    
    # Noise Labels
    NEWSLETTER = "newsletter"
    PROMOTIONAL = "promotional"
    AUTOMATED = "automated"
    SOCIAL_NOTIFICATION = "social_notification"
    
    # Custom Labels
    CUSTOM_1 = "custom_1"
    CUSTOM_2 = "custom_2"
    CUSTOM_3 = "custom_3"
    CUSTOM_4 = "custom_4"
    CUSTOM_5 = "custom_5"

@dataclass
class EmailAnalysis:
    """Represents analyzed email data"""
    message_id: str
    subject: str
    sender: str
    received_date: datetime
    category: EmailCategory
    confidence: float
    needs_action: bool
    action_items: List[str]
    is_noise: bool
    noise_score: float
    summary: str
    labels: List[EmailLabel] = None
    
    def __post_init__(self):
        if self.labels is None:
            self.labels = []
    
class EmailAnalyzer:
    """Analyzes emails for noise removal and categorization"""
    
    def __init__(self):
        self.noise_patterns = [
            r'unsubscribe', r'promotional', r'newsletter', r'offer',
            r'discount', r'sale', r'limited time', r'act now'
        ]
        self.priority_patterns = [
            r'urgent', r'asap', r'important', r'priority', r'action required'
        ]
        self.sender_patterns = {}
    
    def analyze_email(self, email_data: Dict) -> EmailAnalysis:
        """Analyze a single email and return analysis results"""
        subject = email_data.get('subject', '')
        sender = email_data.get('from', {}).get('emailAddress', {}).get('address', '')
        body = email_data.get('body', {}).get('content', '')
        received_date = email_data.get('receivedDateTime', '')
        
        try:
            received_dt = datetime.fromisoformat(received_date.replace('Z', '+00:00'))
        except:
            received_dt = datetime.now()
        
        noise_score = self._calculate_noise_score(subject, body)
        category, category_confidence = self._categorize_email(subject, body, sender)
        needs_action, action_items = self._extract_action_items(subject, body)
        is_noise = noise_score >= 0.7 or category in [EmailCategory.NOISE, EmailCategory.PROMOTIONAL]
        summary = self._generate_summary(subject, body, category)
        
        # Auto-assign labels based on analysis
        labels = self._assign_labels(category, needs_action, is_noise, subject, body)
        
        return EmailAnalysis(
            message_id=email_data.get('id', ''),
            subject=subject,
            sender=sender,
            received_date=received_dt,
            category=category,
            confidence=category_confidence,
            needs_action=needs_action,
            action_items=action_items,
            is_noise=is_noise,
            noise_score=noise_score,
            summary=summary,
            labels=labels
        )
    
    def _calculate_noise_score(self, subject: str, body: str) -> float:
        """Calculate noise score based on patterns"""
        score = 0.0
        text = f"{subject} {body}".lower()
        
        for pattern in self.noise_patterns:
            if re.search(pattern, text):
                score += 0.15
        
        if 'unsubscribe' in text:
            score += 0.2
        
        return min(score, 1.0)
    
    def _categorize_email(self, subject: str, body: str, sender: str) -> Tuple[EmailCategory, float]:
        """Categorize email and return confidence score"""
        text = f"{subject} {body}".lower()
        
        if self._matches_patterns(text, [r'promo', r'sale', r'discount']):
            return EmailCategory.PROMOTIONAL, 0.85
        if self._matches_patterns(text, [r'newsletter', r'weekly update', r'monthly digest']):
            return EmailCategory.NEWSLETTER, 0.8
        if self._matches_patterns(text, [r'follows you', r'liked your', r'commented on']):
            return EmailCategory.SOCIAL, 0.75
        if self._matches_patterns(text, [r'your account', r'security', r'password', r'notification']):
            return EmailCategory.UPDATE, 0.85
        if self._matches_patterns(text, self.priority_patterns):
            return EmailCategory.IMPORTANT, 0.9
        
        sender_category = self._get_sender_category(sender)
        if sender_category:
            return sender_category, 0.7
        
        return EmailCategory.PERSONAL, 0.6
    
    def _matches_patterns(self, text: str, patterns: List[str]) -> bool:
        """Check if text matches any of the given patterns"""
        for pattern in patterns:
            if re.search(pattern, text):
                return True
        return False
    
    def _get_sender_category(self, sender: str) -> Optional[EmailCategory]:
        """Get cached category for sender"""
        if sender in self.sender_patterns:
            return self.sender_patterns[sender]
        
        if '@' not in sender:
            return EmailCategory.NOISE
        
        if any(domain in sender for domain in ['@company.com', '@corp.', '@business.']):
            self.sender_patterns[sender] = EmailCategory.PERSONAL
            return EmailCategory.PERSONAL
        
        self.sender_patterns[sender] = EmailCategory.UNKNOWN
        return EmailCategory.UNKNOWN
    
    def _extract_action_items(self, subject: str, body: str) -> Tuple[bool, List[str]]:
        """Extract action items from email"""
        text = f"{subject} {body}"
        action_items = []
        needs_action = False
        
        action_patterns = [
            r'please\s+(respond|reply|action|review|approve)',
            r'kindly\s+(provide|send|confirm)',
            r'need\s+(your|a|an)\s+\w+',
            r'response\s+(required|needed|requested)',
        ]
        
        for pattern in action_patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            if matches:
                needs_action = True
                for match in matches:
                    if isinstance(match, tuple):
                        action_items.extend([m for m in match if m])
                    else:
                        action_items.append(match)
        
        return needs_action, list(set(action_items))[:5]
    
    def _generate_summary(self, subject: str, body: str, category: EmailCategory) -> str:
        """Generate a brief summary of the email"""
        body_preview = body[:200] + "..." if len(body) > 200 else body
        return f"[{category.value}] {subject}\n\n{body_preview}"
    
    def batch_analyze(self, emails: List[Dict]) -> List[EmailAnalysis]:
        """Analyze multiple emails at once"""
        return [self.analyze_email(email) for email in emails]
    
    def get_noise_emails(self, analyses: List[EmailAnalysis]) -> List[EmailAnalysis]:
        """Filter out noise emails"""
        return [a for a in analyses if a.is_noise]
    
    def get_action_required(self, analyses: List[EmailAnalysis]) -> List[EmailAnalysis]:
        """Filter emails that need action"""
        return [a for a in analyses if a.needs_action]
    
    def get_by_category(self, analyses: List[EmailAnalysis], category: EmailCategory) -> List[EmailAnalysis]:
        """Filter emails by category"""
        return [a for a in analyses if a.category == category]
    
    def _assign_labels(self, category: EmailCategory, needs_action: bool, is_noise: bool, 
                       subject: str, body: str) -> List[EmailLabel]:
        """Assign appropriate labels to an email based on its characteristics"""
        labels = []
        text = f"{subject} {body}".lower()
        
        # Priority labels based on category and urgency
        if category == EmailCategory.IMPORTANT:
            labels.append(EmailLabel.HIGH_PRIORITY)
            if any(word in text for word in ['urgent', 'asap', 'priority']):
                labels.append(EmailLabel.URGENT)
        elif category == EmailCategory.ACTION_REQUIRED:
            labels.append(EmailLabel.MEDIUM_PRIORITY)
            labels.append(EmailLabel.NEEDS_REVIEW)
        else:
            labels.append(EmailLabel.LOW_PRIORITY)
        
        # Status labels
        if needs_action:
            labels.append(EmailLabel.FOLLOW_UP)
        
        # Category-based labels
        if category == EmailCategory.NEWSLETTER:
            labels.append(EmailLabel.NEWSLETTER)
            labels.append(EmailLabel.SUBSCRIPTION)
        elif category == EmailCategory.PROMOTIONAL:
            labels.append(EmailLabel.PROMOTIONAL)
            labels.append(EmailLabel.SHOPPING)
        elif category == EmailCategory.SOCIAL:
            labels.append(EmailLabel.SOCIAL_NOTIFICATION)
        elif category == EmailCategory.UPDATE:
            labels.append(EmailLabel.AUTOMATED)
        elif category == EmailCategory.PERSONAL:
            labels.append(EmailLabel.PERSONAL)
        elif category == EmailCategory.IMPORTANT:
            labels.append(EmailLabel.WORK)
        
        # Noise labels
        if is_noise:
            if EmailLabel.NEWSLETTER not in labels:
                labels.append(EmailLabel.NEWSLETTER)
            if EmailLabel.PROMOTIONAL not in labels:
                labels.append(EmailLabel.PROMOTIONAL)
        
        return list(set(labels))  # Remove duplicates
    
    def add_label(self, analysis: EmailAnalysis, label: EmailLabel) -> None:
        """Add a label to an email analysis"""
        if label not in analysis.labels:
            analysis.labels.append(label)
    
    def remove_label(self, analysis: EmailAnalysis, label: EmailLabel) -> None:
        """Remove a label from an email analysis"""
        if label in analysis.labels:
            analysis.labels.remove(label)
    
    def get_emails_by_label(self, analyses: List[EmailAnalysis], label: EmailLabel) -> List[EmailAnalysis]:
        """Filter emails by label"""
        return [a for a in analyses if label in a.labels]
    
    def get_emails_with_labels(self, analyses: List[EmailAnalysis], labels: List[EmailLabel]) -> List[EmailAnalysis]:
        """Filter emails that have any of the specified labels"""
        return [a for a in analyses if any(label in a.labels for label in labels)]
    
    def get_high_priority_emails(self, analyses: List[EmailAnalysis]) -> List[EmailAnalysis]:
        """Get all high priority emails"""
        return self.get_emails_by_label(analyses, EmailLabel.HIGH_PRIORITY)
    
    def get_follow_up_emails(self, analyses: List[EmailAnalysis]) -> List[EmailAnalysis]:
        """Get all emails requiring follow-up"""
        return self.get_emails_by_label(analyses, EmailLabel.FOLLOW_UP)
    
    def get_action_items_emails(self, analyses: List[EmailAnalysis]) -> List[EmailAnalysis]:
        """Get emails that need action with their labels"""
        return [a for a in analyses if a.needs_action and EmailLabel.NEEDS_REVIEW in a.labels]