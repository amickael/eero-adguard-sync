#!/usr/bin/env python3
"""
Email Management Agent - Main Runner
Integrates with Outlook API for email management.
"""
import sys
import os
from datetime import datetime
from typing import Dict, List, Optional

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from email_management_agent import (
        EmailAnalyzer,
        JunkEmailReviewer,
        ReviewManager,
        OptimizationEngine,
        EmailDashboard
    )
    from email_management_agent.orchestrator import EmailAgentOrchestrator
    DASHBOARD_AVAILABLE = True
except ImportError as e:
    print(f"Warning: Some modules not available: {e}")
    print("Running in basic mode without dashboard...")
    from email_management_agent import EmailAnalyzer, JunkEmailReviewer, ReviewManager, OptimizationEngine
    from email_management_agent.orchestrator import EmailAgentOrchestrator
    DASHBOARD_AVAILABLE = False

def main():
    """Main entry point with Outlook integration"""
    print("=" * 70)
    print("📧 Email Management Agent - Outlook Integration")
    print("=" * 70)
    
    # Initialize components
    orchestrator = EmailAgentOrchestrator()
    
    print("\n✅ Email Management Agent initialized!")
    print("\n📊 Agent Capabilities:")
    print("   1. Analyze inbox emails for noise removal")
    print("   2. Review junk folder for false positives")
    print("   3. Create ToDo tasks for action items")
    print("   4. Generate optimization recommendations")
    print("   5. Interactive dashboard for management")
    
    print("\n" + "=" * 70)
    print("🚀 Starting Email Management Agent...")
    print("=" * 70)
    
    # Demo mode - show what would happen
    print("\n📋 Demo Mode (no actual emails fetched)")
    print("-" * 70)
    
    # Simulate email analysis
    sample_emails = [
        {
            "id": "1",
            "subject": "Meeting Tomorrow at 3PM",
            "from": {"emailAddress": {"address": "boss@company.com"}},
            "body": {"content": "Please prepare for tomorrow's meeting. We need to discuss the project timeline and action items."},
            "receivedDateTime": "2026-12-27T10:00:00Z"
        },
        {
            "id": "2",
            "subject": "Weekly Newsletter - Tech Updates",
            "from": {"emailAddress": {"address": "newsletter@tech.com"}},
            "body": {"content": "This week's top tech stories and updates. Subscribe to continue receiving."},
            "receivedDateTime": "2026-12-27T08:00:00Z"
        },
        {
            "id": "3",
            "subject": "Invoice #12345 - Payment Due",
            "from": {"emailAddress": {"address": "billing@service.com"}},
            "body": {"content": "Your invoice is due. Please review and process payment by end of month."},
            "receivedDateTime": "2026-12-26T14:00:00Z"
        },
        {
            "id": "4",
            "subject": "You've won a $1000 gift card!",
            "from": {"emailAddress": {"address": "winner@scam.com"}},
            "body": {"content": "Click here to claim your prize now! Limited time offer."},
            "receivedDateTime": "2026-12-25T12:00:00Z"
        }
    ]
    
    # Analyze emails
    print("\n📥 Analyzing emails...")
    analyses = orchestrator.analyzer.batch_analyze(sample_emails)
    
    for analysis in analyses:
        print(f"\n  📧 {analysis.subject}")
        print(f"     From: {analysis.sender}")
        print(f"     Category: {analysis.category.value}")
        print(f"     Confidence: {analysis.confidence:.1%}")
        print(f"     Needs Action: {analysis.needs_action}")
        print(f"     Noise: {analysis.is_noise}")
    
    # Process inbox
    print("\n📊 Processing inbox...")
    results = orchestrator.process_inbox(sample_emails)
    print(f"   Total emails: {results['total_emails']}")
    print(f"   Noise emails: {results['noise_emails']}")
    print(f"   Action required: {results['action_required']}")
    
    # Create review tasks
    print("\n✅ Creating review tasks...")
    tasks = orchestrator.create_review_tasks(sample_emails)
    print(f"   Created {len(tasks)} tasks")
    
    # Get optimization recommendations
    print("\n📈 Generating optimization recommendations...")
    recommendations = orchestrator.get_optimization_recommendations(sample_emails)
    print(f"   Found {len(recommendations)} recommendations")
    
    for rec in recommendations:
        print(f"   - {rec['title']} ({rec['impact']} impact)")
    
    print("\n" + "=" * 70)
    print("✅ Email Management Agent demo complete!")
    print("=" * 70)
    
    print("\n📱 To use the full dashboard, run:")
    print("   streamlit run email_management_agent/dashboard.py")
    
    print("\n🔧 To run scheduled analysis, run:")
    print("   python email_management_agent/scheduler.py")

if __name__ == "__main__":
    main()