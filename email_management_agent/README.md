# Email Management Agent

A comprehensive email management solution with Outlook/Gmail integration, providing automated email analysis, cleanup, and optimization.

## Features

- 📧 **Email Fetching** - Fetch emails from Outlook folders (inbox, junk, sentitems, drafts)
- 🔍 **Smart Search** - Search emails using OData queries and keywords
- 🧹 **Noise Detection** - Analyze and categorize emails for noise removal
- 🗑️ **Junk Review** - Review and manage junk folder emails
- ✅ **Task Management** - Create ToDo tasks from emails needing action
- 📊 **Optimization** - Generate recommendations for email management

## Outlook Integration

### Prerequisites

1. **Azure AD App Registration**
   - Go to [Azure Portal](https://portal.azure.com)
   - Navigate to **Azure Active Directory** → **App registrations**
   - Click **New registration**
   - Set name (e.g., "Email Management Agent")
   - Set supported account types (Single tenant or Multi-tenant)
   - Click **Register**

2. **Configure API Permissions**
   - In your app registration, go to **API permissions**
   - Click **Add a permission** → **Microsoft Graph**
   - Select **Delegated permissions**
   - Add `Mail.Read` permission (read user emails)
   - Click **Grant admin consent**

3. **Get Access Token**
   
   **Option A: Using Microsoft Graph Explorer** (Quick test)
   - Visit [Microsoft Graph Explorer](https://developer.microsoft.com/en-us/graph/graph-explorer)
   - Sign in with your Microsoft account
   - Grant `Mail.Read` permission
   - Copy the access token from the "Access token" header
   
   **Option B: Using OAuth 2.0** (Production)
   ```python
   from azure.identity import DefaultAzureCredential
   from azure.core.exceptions import AuthenticationError
   
   credential = DefaultAzureCredential()
   token = credential.get_token("https://graph.microsoft.com/.default")
   access_token = token.token
   ```

4. **Set Environment Variable**
   ```bash
   export OUTLOOK_ACCESS_TOKEN="your-access-token-here"
   export OUTLOOK_EMAIL="your-email@outlook.com"
   ```

### Usage

#### Basic Email Fetching

```python
from email_management_agent import OutlookEmailFetcher

# Initialize fetcher
fetcher = OutlookEmailFetcher(access_token=os.getenv("OUTLOOK_ACCESS_TOKEN"))

# Fetch inbox emails
emails = fetcher.fetch_emails(folder="inbox", limit=50)

# Search for specific emails
emails = fetcher.search_emails("invoice", folder="inbox", limit=100)

# Fetch from other folders
emails = fetcher.fetch_emails(folder="junk")
emails = fetcher.fetch_emails(folder="sentitems")
emails = fetcher.fetch_emails(folder="drafts")
```

#### Microsoft Family Safety Emails

```python
# Get Microsoft Family Safety related emails
family_emails = fetcher.get_microsoft_family_safety_emails(
    limit=100,
    days_back=90
)
```

#### Using with Orchestrator

```python
from email_management_agent import OutlookEmailFetcher
from email_management_agent.orchestrator import EmailAgentOrchestrator

# Create fetcher and orchestrator
fetcher = OutlookEmailFetcher(access_token=access_token)
orchestrator = EmailAgentOrchestrator(outlook_fetcher=fetcher)

# Fetch and analyze emails
emails = orchestrator.fetch_outlook_emails(folder="inbox", limit=50)
analysis = orchestrator.process_inbox(emails)

# Search for specific content
family_emails = orchestrator.get_microsoft_family_safety_emails()
```

### Testing

Run the test script to verify your Outlook integration:

```bash
python test_outlook_integration.py
```

This will:
1. Test the Outlook API connection
2. Fetch sample emails from inbox
3. Search for Microsoft Family Safety emails
4. Test the orchestrator integration

### API Reference

#### `OutlookEmailFetcher`

| Method | Parameters | Returns | Description |
|--------|------------|---------|-------------|
| `fetch_emails()` | folder, search_query, limit, date_range_days | List[Dict] | Fetch emails from Outlook folder |
| `search_emails()` | search_term, folder, limit | List[Dict] | Search emails by keyword |
| `get_microsoft_family_safety_emails()` | limit, days_back | List[Dict] | Get Family Safety related emails |
| `test_connection()` | None | Dict | Test API connection |

#### `EmailAgentOrchestrator`

| Method | Parameters | Returns | Description |
|--------|------------|---------|-------------|
| `fetch_outlook_emails()` | folder, search_query, limit, date_range_days | List[Dict] | Fetch emails via Outlook fetcher |
| `search_outlook_emails()` | search_term, folder, limit | List[Dict] | Search emails via fetcher |
| `get_microsoft_family_safety_emails()` | limit, days_back | List[Dict] | Get Family Safety emails |
| `test_outlook_connection()` | None | Dict | Test Outlook connection |
| `process_inbox()` | emails | Dict | Analyze inbox emails |
| `review_junk_folder()` | junk_emails, days | Dict | Review junk folder |
| `create_review_tasks()` | emails | List[Dict] | Create tasks from emails |
| `get_optimization_recommendations()` | emails | List[Dict] | Get optimization suggestions |

## Installation

```bash
# Install dependencies
pip install -r email_management_agent/requirements.txt

# Set environment variables
export OUTLOOK_ACCESS_TOKEN="your-token"
export OUTLOOK_EMAIL="your-email@outlook.com"

# Run the agent
python email_management_agent/main.py

# Or run the dashboard
streamlit run email_management_agent/dashboard.py
```

## Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `OUTLOOK_ACCESS_TOKEN` | Microsoft Graph API access token | For Outlook integration |
| `OUTLOOK_EMAIL` | Outlook email address | Optional |

## License

MIT License