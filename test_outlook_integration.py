"""
Test Script for Outlook Email Integration
Demonstrates how to use the OutlookEmailFetcher and EmailAgentOrchestrator.
"""
import os
import sys

# Add site-packages to path if needed
site_packages = '/Users/briankushner/Library/Python/3.12/lib/python/site-packages'
if site_packages not in sys.path:
    sys.path.insert(0, site_packages)

from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import email management modules
from email_management_agent import OutlookEmailFetcher
from email_management_agent.orchestrator import EmailAgentOrchestrator


def test_connection():
    """Test Outlook API connection"""
    print("\n" + "=" * 60)
    print("Testing Outlook API Connection")
    print("=" * 60)
    
    # Get access token from environment
    access_token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    
    if not access_token:
        print("❌ OUTLOOK_ACCESS_TOKEN not configured!")
        print("\nTo configure:")
        print("  1. Register an app in Azure AD: https://portal.azure.com")
        print("  2. Add API permission: Mail.Read")
        print("  3. Generate a client secret or use certificate")
        print("  4. Get access token using OAuth 2.0 flow")
        print("  5. Export: export OUTLOOK_ACCESS_TOKEN='your-token'")
        return False
    
    print("✅ Access token found in environment")
    
    # Create fetcher and test connection
    fetcher = OutlookEmailFetcher(access_token=access_token)
    result = fetcher.test_connection()
    
    if result["status"] == "success":
        print(f"✅ Connected successfully!")
        print(f"   Email: {result['email']}")
        print(f"   Display Name: {result['display_name']}")
        return True
    else:
        print(f"❌ Connection failed: {result['message']}")
        return False


def fetch_emails():
    """Fetch emails from Outlook"""
    print("\n" + "=" * 60)
    print("Fetching Emails from Outlook")
    print("=" * 60)
    
    access_token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    if not access_token:
        print("❌ No access token configured")
        return
    
    fetcher = OutlookEmailFetcher(access_token=access_token)
    
    # Fetch inbox emails
    print("\n📥 Fetching inbox emails (last 30 days)...")
    try:
        emails = fetcher.fetch_emails(folder="inbox", limit=10)
        print(f"✅ Found {len(emails)} emails")
        
        for i, email in enumerate(emails[:3], 1):
            print(f"\n  {i}. {email['subject']}")
            print(f"     From: {email['from']}")
            print(f"     Date: {email['receivedDateTime']}")
            print(f"     Importance: {email['importance']}")
            if email['hasAttachments']:
                print(f"     📎 Has attachments")
        
        if len(emails) > 3:
            print(f"\n... and {len(emails) - 3} more emails")
            
    except Exception as e:
        print(f"❌ Error fetching emails: {e}")


def search_emails():
    """Search for specific emails"""
    print("\n" + "=" * 60)
    print("Searching Emails")
    print("=" * 60)
    
    access_token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    if not access_token:
        print("❌ No access token configured")
        return
    
    fetcher = OutlookEmailFetcher(access_token=access_token)
    
    # Search for Microsoft Family Safety emails
    print("\n🔍 Searching for Microsoft Family Safety emails...")
    try:
        emails = fetcher.get_microsoft_family_safety_emails(limit=20, days_back=90)
        print(f"✅ Found {len(emails)} Family Safety related emails")
        
        for i, email in enumerate(emails[:5], 1):
            print(f"\n  {i}. {email['subject']}")
            print(f"     From: {email['from']}")
            print(f"     Date: {email['receivedDateTime']}")
        
        if len(emails) > 5:
            print(f"\n... and {len(emails) - 5} more emails")
            
    except Exception as e:
        print(f"❌ Error searching emails: {e}")


def test_orchestrator():
    """Test orchestrator with Outlook integration"""
    print("\n" + "=" * 60)
    print("Testing EmailAgentOrchestrator with Outlook")
    print("=" * 60)
    
    access_token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    if not access_token:
        print("❌ No access token configured")
        return
    
    # Create fetcher and orchestrator
    fetcher = OutlookEmailFetcher(access_token=access_token)
    orchestrator = EmailAgentOrchestrator(outlook_fetcher=fetcher)
    
    # Test fetching emails through orchestrator
    print("\n📧 Fetching emails through orchestrator...")
    try:
        emails = orchestrator.fetch_outlook_emails(folder="inbox", limit=5)
        print(f"✅ Orchestrator fetched {len(emails)} emails")
    except Exception as e:
        print(f"❌ Error: {e}")
    
    # Test Microsoft Family Safety search
    print("\n🔍 Searching for Family Safety emails through orchestrator...")
    try:
        emails = orchestrator.get_microsoft_family_safety_emails(limit=10)
        print(f"✅ Found {len(emails)} Family Safety emails")
    except Exception as e:
        print(f"❌ Error: {e}")


def main():
    """Run all tests"""
    print("\n" + "🚀" * 30)
    print("  Outlook Email Integration Test Suite")
    print("🚀" * 30)
    
    # Test connection
    if not test_connection():
        print("\n⚠️  Skipping remaining tests due to connection failure")
        return
    
    # Run all tests
    fetch_emails()
    search_emails()
    test_orchestrator()
    
    print("\n" + "=" * 60)
    print("✅ All tests completed!")
    print("=" * 60)


if __name__ == "__main__":
    main()