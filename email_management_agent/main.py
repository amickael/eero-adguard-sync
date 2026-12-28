"""
Email Management Agent - Main Entry Point
Integrates with Outlook/Gmail and provides automated email management.
"""
import sys
import os
from typing import Dict, List, Optional
from datetime import datetime

# Import agent modules
from email_management_agent import EmailAnalyzer, JunkEmailReviewer, ReviewManager, OptimizationEngine, OutlookEmailFetcher
from email_management_agent.orchestrator import EmailAgentOrchestrator

def main():
    """Main entry point"""
    print("=" * 60)
    print("Email Management Agent v1.0.0")
    print("=" * 60)
    
    # Initialize Outlook fetcher (if token is available)
    outlook_token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    outlook_fetcher = None
    outlook_configured = False
    
    if outlook_token:
        try:
            outlook_fetcher = OutlookEmailFetcher(access_token=outlook_token)
            connection_status = outlook_fetcher.test_connection()
            
            if connection_status["status"] == "success":
                outlook_configured = True
                print(f"\n✅ Outlook API connected as: {connection_status['display_name']}")
            else:
                print(f"\n⚠️  Outlook API connection failed: {connection_status['message']}")
        except Exception as e:
            print(f"\n⚠️  Failed to initialize Outlook fetcher: {e}")
    else:
        print("\n⚠️  No Outlook access token found. Set OUTLOOK_ACCESS_TOKEN environment variable.")
    
    # Initialize orchestrator with optional Outlook fetcher
    orchestrator = EmailAgentOrchestrator(outlook_fetcher=outlook_fetcher)
    
    print("\n📧 Email Management Agent initialized successfully!")
    print("\nFeatures:")
    print("  • Analyze inbox emails for noise removal")
    print("  • Review junk folder for false positives")
    print("  • Create ToDo tasks for action items")
    print("  • Generate optimization recommendations")
    print("  • Interactive dashboard for management")
    
    if outlook_configured:
        print("\n🔗 Outlook Integration:")
        print("  • Fetch emails from Outlook folders (inbox, junk, sentitems, drafts)")
        print("  • Search emails using OData queries")
        print("  • Specialized Microsoft Family Safety email detection")
        print("\n  Example: orchestrator.fetch_outlook_emails(folder='inbox', limit=50)")
        print("           orchestrator.search_outlook_emails('invoice')")
        print("           orchestrator.get_microsoft_family_safety_emails()")
    
    print("\n" + "=" * 60)
    print("Run 'streamlit run email_management_agent/dashboard.py' to start dashboard")
    print("=" * 60)

if __name__ == "__main__":
    main()