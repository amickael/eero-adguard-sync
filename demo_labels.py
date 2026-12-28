#!/usr/bin/env python3
"""
Demo script to showcase the new labeling system
"""

from email_management_agent.email_analyzer import EmailAnalyzer, EmailLabel
from email_management_agent.orchestrator import EmailAgentOrchestrator

def demo_labeling_system():
    print("=" * 60)
    print("EMAIL MANAGEMENT AGENT - LABELING SYSTEM DEMO")
    print("=" * 60)
    
    # Create analyzer
    analyzer = EmailAnalyzer()
    
    # Sample emails for demo
    sample_emails = [
        {
            "id": "1",
            "subject": "URGENT: Meeting Tomorrow at 9AM",
            "from": {"emailAddress": {"address": "boss@company.com"}},
            "body": {"content": "Please review the agenda and come prepared."},
            "receivedDateTime": "2026-12-27T10:00:00Z"
        },
        {
            "id": "2",
            "subject": "Weekly Newsletter - Tech Updates",
            "from": {"emailAddress": {"address": "newsletter@tech.com"}},
            "body": {"content": "This week's top stories and updates."},
            "receivedDateTime": "2026-12-27T09:00:00Z"
        },
        {
            "id": "3",
            "subject": "Invoice #12345 - Payment Due",
            "from": {"emailAddress": {"address": "billing@service.com"}},
            "body": {"content": "Your invoice is due for payment."},
            "receivedDateTime": "2026-12-27T08:30:00Z"
        },
        {
            "id": "4",
            "subject": "Sale - 50% Off Everything!",
            "from": {"emailAddress": {"address": "promo@shop.com"}},
            "body": {"content": "Limited time offer. Shop now!"},
            "receivedDateTime": "2026-12-27T08:00:00Z"
        }
    ]
    
    print("\n📧 Analyzing emails with new labeling system...")
    print("-" * 60)
    
    # Analyze emails
    analyses = analyzer.batch_analyze(sample_emails)
    
    for analysis in analyses:
        print(f"\n📧 Email: {analysis.subject}")
        print(f"   From: {analysis.sender}")
        print(f"   Category: {analysis.category.value}")
        print(f"   Labels: {', '.join([l.value for l in analysis.labels])}")
        print(f"   Needs Action: {analysis.needs_action}")
        print(f"   Noise Score: {analysis.noise_score:.2f}")
    
    print("\n" + "-" * 60)
    print("📊 Label Summary:")
    print("-" * 60)
    
    # Get label summary
    orchestrator = EmailAgentOrchestrator()
    label_summary = orchestrator.get_label_summary(analyses)
    
    print(f"Total Emails: {label_summary['by_category'].get('important', 0) + label_summary['by_category'].get('personal', 0) + label_summary['by_category'].get('newsletter', 0) + label_summary['by_category'].get('promotional', 0)}")
    print(f"High Priority: {label_summary['high_priority']}")
    print(f"Follow Up: {label_summary['follow_up']}")
    print(f"Action Items: {label_summary['action_items']}")
    
    print("\n🏷️ Label Distribution:")
    for label, count in label_summary['by_label'].items():
        if count > 0:
            print(f"   {label}: {count}")
    
    print("\n" + "=" * 60)
    print("✅ Demo complete!")
    print("=" * 60)

if __name__ == "__main__":
    demo_labeling_system()
