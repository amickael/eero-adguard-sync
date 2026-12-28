"""
Outlook Setup Helper
Helps configure Outlook API access for the Email Management Agent.
"""
import os
import sys
from dotenv import load_dotenv, set_key, find_dotenv


def setup_outlook_token():
    """Interactive setup for Outlook API token"""
    print("\n" + "=" * 60)
    print("  Outlook API Setup Helper")
    print("=" * 60)
    
    # Load existing .env file
    env_file = find_dotenv()
    if not env_file:
        print("\n⚠️  No .env file found. Creating one...")
        set_key(".env", "OUTLOOK_EMAIL", "bkushner@outlook.com")
        env_file = ".env"
    
    print(f"\n📄 Using .env file: {env_file}")
    
    # Check if token already exists
    existing_token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    if existing_token:
        print("\n✅ Outlook token already configured!")
        print(f"   Token length: {len(existing_token)} characters")
        print("\nWould you like to update it?")
        response = input("Enter 'y' to update or press Enter to skip: ").lower()
        if response != 'y':
            return
    
    # Get token from user
    print("\n📋 How to get your Outlook API token:")
    print("\n  Option 1: Microsoft Graph Explorer (Recommended for testing)")
    print("    1. Visit: https://developer.microsoft.com/en-us/graph/graph-explorer")
    print("    2. Click 'Sign in' and sign in with your Microsoft account")
    print("    3. Click 'Consent' to grant Mail.Read permission")
    print("    4. Copy the access token from the 'Access token' header")
    print("\n  Option 2: Azure AD App Registration (Production)")
    print("    1. Go to: https://portal.azure.com")
    print("    2. Navigate to Azure AD → App registrations")
    print("    3. Create new registration")
    print("    4. Add Mail.Read permission")
    print("    5. Create client secret")
    
    print("\n" + "-" * 60)
    token = input("\nEnter your Outlook API access token: ").strip()
    
    if not token:
        print("\n❌ No token provided. Setup cancelled.")
        return
    
    # Save token to .env file
    set_key(env_file, "OUTLOOK_ACCESS_TOKEN", token)
    print(f"\n✅ Token saved to {env_file}")
    
    # Test the connection
    print("\n🔍 Testing connection...")
    from email_management_agent import OutlookEmailFetcher
    
    fetcher = OutlookEmailFetcher(access_token=token)
    result = fetcher.test_connection()
    
    if result["status"] == "success":
        print(f"\n✅ Connection successful!")
        print(f"   Email: {result['email']}")
        print(f"   Display Name: {result['display_name']}")
        print("\n🎉 Setup complete! You can now use the Email Management Agent.")
        print("\n  Run: python test_outlook_integration.py")
        print("  Or:  python email_management_agent/main.py")
    else:
        print(f"\n⚠️  Connection failed: {result['message']}")
        print("\nPlease check:")
        print("  1. Token is valid and not expired")
        print("  2. Token has Mail.Read permission")
        print("  3. Account has valid license")


def show_status():
    """Show current Outlook configuration status"""
    print("\n" + "=" * 60)
    print("  Outlook Configuration Status")
    print("=" * 60)
    
    token = os.getenv("OUTLOOK_ACCESS_TOKEN")
    email = os.getenv("OUTLOOK_EMAIL", "Not set")
    
    print(f"\n📧 Email: {email}")
    
    if token:
        print(f"✅ Token: Configured ({len(token)} chars)")
        
        # Test connection
        from email_management_agent import OutlookEmailFetcher
        fetcher = OutlookEmailFetcher(access_token=token)
        result = fetcher.test_connection()
        
        if result["status"] == "success":
            print(f"✅ Connection: Active")
            print(f"   Connected as: {result['display_name']}")
        else:
            print(f"⚠️  Connection: Failed")
            print(f"   Error: {result['message']}")
    else:
        print("❌ Token: Not configured")
        print("\nTo configure, run: python setup_outlook.py")


def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command in ["status", "check"]:
            show_status()
        elif command in ["setup", "configure", "token"]:
            setup_outlook_token()
        else:
            print(f"Unknown command: {command}")
            print("Available commands:")
            print("  python setup_outlook.py setup  - Set up Outlook token")
            print("  python setup_outlook.py status - Check configuration status")
    else:
        # Show menu
        print("\n" + "=" * 60)
        print("  Outlook Setup Helper")
        print("=" * 60)
        print("\nAvailable commands:")
        print("  python setup_outlook.py setup  - Set up Outlook token")
        print("  python setup_outlook.py status - Check configuration status")
        print("\n" + "-" * 60)
        
        choice = input("\nChoose an option [setup/status]: ").lower().strip()
        
        if choice == "setup":
            setup_outlook_token()
        elif choice == "status":
            show_status()
        else:
            print("\n❌ Invalid choice")


if __name__ == "__main__":
    main()