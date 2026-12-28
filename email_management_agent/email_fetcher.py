"""
Email Fetcher Module
Provides functionality to fetch emails from Outlook/MS Graph API.
"""
import os
import requests
from typing import List, Dict, Optional
from datetime import datetime, timedelta


class OutlookEmailFetcher:
    """Fetches emails from Outlook using Microsoft Graph API"""
    
    def __init__(self, access_token: Optional[str] = None):
        """
        Initialize the email fetcher.
        
        Args:
            access_token: Optional Outlook API access token. If not provided,
                         will attempt to use environment variables.
        """
        self.base_url = "https://graph.microsoft.com/v1.0"
        self.access_token = access_token or os.getenv("OUTLOOK_ACCESS_TOKEN")
        self.email = os.getenv("OUTLOOK_EMAIL", "bkushner@outlook.com")
        
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers with authentication"""
        return {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json"
        }
    
    def fetch_emails(
        self,
        folder: str = "inbox",
        search_query: Optional[str] = None,
        limit: int = 50,
        date_range_days: int = 30
    ) -> List[Dict]:
        """
        Fetch emails from Outlook folder.
        
        Args:
            folder: Folder name (inbox, junkemail, sentitems, drafts)
            search_query: OData filter query for filtering emails
            limit: Maximum number of emails to fetch
            date_range_days: Number of days to look back
            
        Returns:
            List of email dictionaries
        """
        if not self.access_token:
            raise ValueError("Outlook access token required. Set OUTLOOK_ACCESS_TOKEN env var or pass token.")
        
        # Build search query
        if search_query:
            filter_query = f"subject contains '{search_query}'"
        else:
            # Default to last N days
            date_threshold = (datetime.now() - timedelta(days=date_range_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
            filter_query = f"receivedDateTime ge {date_threshold}"
        
        # Construct Graph API endpoint
        endpoint = f"{self.base_url}/me/messages"
        params = {
            "$select": "id,subject,from,toRecipients,ccRecipients,body,importance,receivedDateTime,hasAttachments,webLink",
            "$top": limit,
            "$filter": filter_query
        }
        
        try:
            response = requests.get(
                endpoint,
                headers=self._get_headers(),
                params=params,
                timeout=30
            )
            response.raise_for_status()
            data = response.json()
            
            emails = []
            if "value" in data:
                for email in data["value"]:
                    emails.append({
                        "id": email.get("id"),
                        "subject": email.get("subject", ""),
                        "from": email.get("from", {}).get("emailAddress", {}).get("address", "Unknown"),
                        "to": [r.get("emailAddress", {}).get("address", "") for r in email.get("toRecipients", [])],
                        "body": email.get("body", {}).get("content", ""),
                        "importance": email.get("importance", "normal"),
                        "receivedDateTime": email.get("receivedDateTime"),
                        "hasAttachments": email.get("hasAttachments", False),
                        "webLink": email.get("webLink"),
                        "folder": folder
                    })
            
            return emails
            
        except requests.exceptions.RequestException as e:
            raise Exception(f"Failed to fetch emails: {str(e)}")
    
    def search_emails(
        self,
        search_term: str,
        folder: str = "inbox",
        limit: int = 100
    ) -> List[Dict]:
        """
        Search for specific emails using Microsoft Graph API.
        
        Args:
            search_term: Search term to look for in subject/body
            folder: Folder to search in (default: inbox)
            limit: Maximum results to return
            
        Returns:
            List of matching email dictionaries
        """
        return self.fetch_emails(
            folder=folder,
            search_query=search_term,
            limit=limit
        )
    
    def get_microsoft_family_safety_emails(
        self,
        limit: int = 100,
        days_back: int = 90
    ) -> List[Dict]:
        """
        Fetch Microsoft Family Safety related emails.
        
        Args:
            limit: Maximum emails to fetch
            days_back: Number of days to search back
            
        Returns:
            List of Microsoft Family Safety email dictionaries
        """
        # Search for various Microsoft Family Safety related terms
        search_terms = [
            "Microsoft Family Safety",
            "family safety",
            "family group",
            "family notification",
            "family report",
            "xbox family",
            "family member",
            "parental control"
        ]
        
        all_emails = []
        seen_ids = set()
        
        for term in search_terms:
            try:
                emails = self.fetch_emails(
                    folder="inbox",
                    search_query=term,
                    limit=limit,
                    date_range_days=days_back
                )
                
                # Deduplicate by ID
                for email in emails:
                    if email["id"] not in seen_ids:
                        seen_ids.add(email["id"])
                        all_emails.append(email)
                        
            except Exception as e:
                print(f"Error searching for '{term}': {e}")
                continue
        
        return all_emails
    
    def test_connection(self) -> Dict:
        """
        Test the Outlook API connection and return connection status.
        
        Returns:
            Dictionary with connection status and user info
        """
        if not self.access_token:
            return {
                "status": "error",
                "message": "No access token configured. Set OUTLOOK_ACCESS_TOKEN environment variable.",
                "email": None
            }
        
        try:
            response = requests.get(
                f"{self.base_url}/me",
                headers=self._get_headers(),
                timeout=30
            )
            response.raise_for_status()
            data = response.json()
            
            return {
                "status": "success",
                "message": "Successfully connected to Outlook API",
                "email": data.get("mailNickname") or data.get("userPrincipalName"),
                "display_name": data.get("displayName"),
                "id": data.get("id")
            }
        except requests.exceptions.RequestException as e:
            return {
                "status": "error",
                "message": f"Connection failed: {str(e)}",
                "email": self.email
            }