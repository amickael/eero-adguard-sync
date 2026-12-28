"""
Optimization Engine Module
Analyzes email patterns and provides recommendations for improvement.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from .email_analyzer import EmailAnalyzer, EmailAnalysis, EmailCategory, EmailLabel

class OptimizationEngine:
    """Analyzes email patterns and provides optimization recommendations"""
    
    def __init__(self):
        self.analyzer = EmailAnalyzer()
        self.recommendations = []
    
    def analyze_email_patterns(self, emails: List[Dict]) -> Dict:
        """Analyze email patterns and generate insights"""
        analyses = self.analyzer.batch_analyze(emails)
        
        category_counts = {}
        for analysis in analyses:
            cat = analysis.category.value
            category_counts[cat] = category_counts.get(cat, 0) + 1
        
        noise_count = len([a for a in analyses if a.is_noise])
        noise_ratio = noise_count / len(analyses) if analyses else 0
        
        sender_counts = {}
        for analysis in analyses:
            sender = analysis.sender
            sender_counts[sender] = sender_counts.get(sender, 0) + 1
        
        top_senders = sorted(sender_counts.items(), key=lambda x: x[1], reverse=True)[:10]
        
        timing_analysis = self._analyze_timing(analyses)
        
        return {
            'total_emails': len(analyses),
            'category_distribution': category_counts,
            'noise_ratio': noise_ratio,
            'top_senders': top_senders,
            'timing_analysis': timing_analysis,
            'insights': self._generate_insights(category_counts, noise_ratio)
        }
    
    def _analyze_timing(self, analyses: List[EmailAnalysis]) -> Dict:
        """Analyze email timing patterns"""
        if not analyses:
            return {}
        
        hour_counts = {i: 0 for i in range(24)}
        day_counts = {i: 0 for i in range(7)}
        
        for analysis in analyses:
            hour = analysis.received_date.hour
            day = analysis.received_date.weekday()
            hour_counts[hour] = hour_counts.get(hour, 0) + 1
            day_counts[day] = day_counts.get(day, 0) + 1
        
        peak_hour = max(hour_counts.items(), key=lambda x: x[1])
        peak_day = max(day_counts.items(), key=lambda x: x[1])
        
        return {
            'peak_hour': peak_hour[0],
            'peak_hour_count': peak_hour[1],
            'peak_day': peak_day[0],
            'peak_day_name': self._day_name(peak_day[0]),
            'hour_distribution': hour_counts,
            'day_distribution': day_counts
        }
    
    def _day_name(self, day_num: int) -> str:
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        return days[day_num]
    
    def _generate_insights(self, category_counts: Dict, noise_ratio: float) -> List[Dict]:
        """Generate insights from email patterns"""
        insights = []
        
        if noise_ratio > 0.5:
            insights.append({
                'type': 'warning',
                'title': 'High Noise Ratio',
                'message': f'{noise_ratio:.1%} of emails are noise.',
                'priority': 'high'
            })
        elif noise_ratio > 0.3:
            insights.append({
                'type': 'info',
                'title': 'Moderate Noise',
                'message': f'{noise_ratio:.1%} of emails are noise.',
                'priority': 'medium'
            })
        
        important_count = category_counts.get('important', 0)
        if important_count > 0:
            insights.append({
                'type': 'info',
                'title': 'Important Emails',
                'message': f'Found {important_count} important emails.',
                'priority': 'high'
            })
        
        return insights
    
    def get_recommendations(self, emails: List[Dict]) -> List[Dict]:
        """Get optimization recommendations"""
        patterns = self.analyze_email_patterns(emails)
        recommendations = []
        
        recommendations.append({
            'type': 'cleanup',
            'title': 'Auto-Archive Old Emails',
            'description': 'Set up automatic archiving for emails older than 30 days',
            'action': 'create_auto_archive_rule',
            'impact': 'medium'
        })
        
        top_senders = patterns['top_senders'][:5]
        for sender, count in top_senders:
            if count > 10:
                recommendations.append({
                    'type': 'filter',
                    'title': f'Filter Emails from {sender.split("@")[0]}',
                    'description': f'This sender sent {count} emails.',
                    'action': 'create_sender_filter',
                    'sender': sender
                })
        
        if patterns['noise_ratio'] > 0.3:
            recommendations.append({
                'type': 'noise_reduction',
                'title': 'Reduce Email Noise',
                'description': f'{patterns["noise_ratio"]:.1%} of emails are noise.',
                'action': 'review_unsubscribes'
            })
        
        return recommendations
    
    def create_auto_label_rules(self, emails: List[Dict]) -> List[Dict]:
        """Create auto-label rules based on email patterns"""
        patterns = self.analyze_email_patterns(emails)
        rules = []
        
        if patterns['category_distribution'].get('promotional', 0) > 5:
            rules.append({
                'name': 'Auto-label Promotional',
                'condition': 'subject contains "promo" OR "sale"',
                'action': 'label as "Promotions"',
                'enabled': True
            })
        
        if patterns['category_distribution'].get('newsletter', 0) > 3:
            rules.append({
                'name': 'Auto-label Newsletters',
                'condition': 'subject contains "newsletter"',
                'action': 'label as "Newsletters"',
                'enabled': True
            })
        
        if patterns['category_distribution'].get('important', 0) > 0:
            rules.append({
                'name': 'Flag Important Emails',
                'condition': 'subject contains "urgent" OR "asap"',
                'action': 'star and label "Important"',
                'enabled': True
            })
        
        # Add label-based rules
        if patterns['category_distribution'].get('newsletter', 0) > 5:
            rules.append({
                'name': 'Auto-label Newsletters',
                'condition': 'sender matches newsletter pattern',
                'action': 'label as "Newsletter" and "Subscription"',
                'enabled': True
            })
        
        if patterns['category_distribution'].get('promotional', 0) > 3:
            rules.append({
                'name': 'Auto-label Promotions',
                'condition': 'subject contains sale/discount/promo',
                'action': 'label as "Promotional" and "Shopping"',
                'enabled': True
            })
        
        # Priority-based labeling
        action_required = patterns['category_distribution'].get('action_required', 0)
        if action_required > 0:
            rules.append({
                'name': 'Action Items Labeling',
                'condition': 'email contains action request',
                'action': 'label as "Needs Review" and "Follow Up"',
                'enabled': True
            })
        
        return rules