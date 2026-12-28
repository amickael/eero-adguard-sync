# Outlook Email Integration Setup Guide

This guide walks you through setting up Outlook email fetching for the Email Management Agent.

## Quick Start

### Step 1: Get Microsoft Graph API Access Token

**Option A: Microsoft Graph Explorer (Quickest)**

1. Visit [Microsoft Graph Explorer](https://developer.microsoft.com/en-us/graph/graph-explorer)
2. Click **Sign in** and sign in with your Microsoft account
3. Click **Consent** to grant `Mail.Read` permission
4. Copy the access token from the "Access token" header in the left panel
5. Save this token - you'll need it for the next step

**Option B: Azure AD App Registration (Production)**

1. Go to [Azure Portal](https://portal.azure.com)
2. Navigate to **Azure Active Directory** → **App registrations**
3. Click **New registration**
   - Name: `EmailManagementAgent`
   - Supported account types: `Accounts in this organizational directory only`
4. After registration, go to **API permissions**
5. Click **Add a permission** → **Microsoft Graph** → **Delegated permissions**
6. Add `Mail.Read` permission
7. Click **Grant admin consent**
8. Go to **Certificates & secrets** → **New client secret**
   - Description: `EmailManagementSecret`
   - Expires: `12 months`
   - Click **Add**
9. Copy the secret value immediately (you won't see it again!)

### Step 2: Configure Environment Variable

Add to your `.env` file or export in terminal:

```bash
# For testing (Graph Explorer token)
export OUTLOOK_ACCESS_TOKEN="eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiIs..."

# For production (App registration)
export OUTLOOK_ACCESS_TOKEN="your-client-secret-value"
export OUTLOOK_EMAIL="bkushner@outlook.com"
```

### Step 3: Test the Connection

Run the test script:

```bash
python test_outlook_integration.py
```

Expected output:
```
🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀
  Outlook Email Integration Test Suite
🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀🚀

✅ Access token found in environment
✅ Connected successfully!
   Email: bkushner@outlook.com
   Display Name: Brian Kushner
...
```

## Troubleshooting

### Issue: "No access token configured"
**Solution:** Make sure you exported `OUTLOOK_ACCESS_TOKEN` in your current shell session.

### Issue: "Connection failed: 401 Client Error"
**Solution:** Your token may be expired or invalid. Get a fresh token from Graph Explorer or regenerate your client secret.

### Issue: "Insufficient privileges"
**Solution:** Ensure the app has `Mail.Read` delegated permission granted by an admin.

### Issue: Token expires after 1 hour
**Solution:** Implement token refresh logic using refresh tokens (see Advanced Setup below).

## Advanced Setup: Token Refresh

For production use, implement automatic token refresh:

```python
from email_management_agent import OutlookEmailFetcher
import requests
import time

class RefreshableOutlookFetcher(OutlookEmailFetcher):
    def __init__(self, access_token, refresh_token, client_id, tenant_id):
        super().__init__(access_token=access_token)
        self.refresh_token = refresh_token
        self.client_id = client_id
        self.tenant_id = tenant_id
        self.token_expiry = time.time() + 3500  # Refresh 50 seconds before expiry
    
    def refresh_access_token(self):
        """Refresh access token using refresh token"""
        url = "https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
        data = {
            "grant_type": "refresh_token",
            "refresh_token": self.refresh_token,
            "client_id": self.client_id,
            "scope": "https://graph.microsoft.com/.default"
        }
        
        response = requests.post(url, data=data)
        response.raise_for_status()
        
        token_data = response.json()
        self.access_token = token_data["access_token"]
        self.token_expiry = time.time() + token_data["expires_in"]
        
        return self.access_token
    
    def get_valid_token(self):
        """Get valid token, refreshing if necessary"""
        if time.time() > self.token_expiry:
            return self.refresh_access_token()
        return self.access_token
```

## Next Steps

1. ✅ Test connection with `test_outlook_integration.py`
2. 📧 Fetch your emails using `fetcher.fetch_emails()`
3. 🔍 Search for Microsoft Family Safety emails
4. 📊 Integrate with the EmailAgentOrchestrator
5. 🎨 Customize the dashboard for your needs

## Resources

- [Microsoft Graph API Documentation](https://docs.microsoft.com/en-us/graph/api/overview)
- [Outlook REST API Reference](https://docs.microsoft.com/en-us/graph/api/overview)
- [Azure AD Authentication Guide](https://docs.microsoft.com/en-us/azure/active-directory/develop/)
- [Microsoft Graph Explorer](https://developer.microsoft.com/en-us/graph/graph-explorer)