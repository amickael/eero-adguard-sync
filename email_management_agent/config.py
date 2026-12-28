"""
Configuration settings for Email Management Agent
"""
import os
from datetime import timedelta

# Email Configuration
EMAIL_CONFIG = {
    # Outlook connection (already configured)
    "outlook_email": "bkushner@outlook.com",
    
    # Gmail connection (to be configured via OAuth)
    "gmail_enabled": False,
    "gmail_client_id": os.getenv("GMAIL_CLIENT_ID", ""),
    "gmail_client_secret": os.getenv("GMAIL_CLIENT_SECRET", ""),
    
    # Email folders
    "folders": {
        "inbox": "inbox",
        "junk": "junkemail",
        "sent": "sentitems",
        "drafts": "drafts"
    },
    
    # Analysis settings
    "analysis": {
        "noise_keywords": [
            "unsubscribe", "promotional", "newsletter", "offer",
            "discount", "sale", "limited time", "act now"
        ],
        "priority_indicators": [
            "urgent", "asap", "important", "priority", "action required"
        ],
        "auto_clean_threshold": 0.7  # Confidence threshold for auto-cleaning
    },
    
    # Junk email settings
    "junk_review": {
        "days_to_review": 7,  # Review last 7 days of junk
        "auto_move_threshold": 0.8  # Auto-move spam if confidence > 80%
    },
    
    # Review items
    "review": {
        "todo_list_name": "Email Management",
        "default_priority": "medium",
        "reminder_days_before": 1
    },
    
    # Dashboard settings
    "dashboard": {
        "port": 8501,
        "host": "0.0.0.0",
        "refresh_interval": 300  # 5 minutes
    },
    
    # Optimization settings
    "optimization": {
        "auto_label_enabled": True,
        "auto_archive_days": 30,  # Auto-archive emails older than 30 days
        "cleanup_frequency": "daily"  # daily, weekly, monthly
    },
    
    # Label configuration
    "labels": {
        "enabled": True,
        "auto_apply": True,
        "color_mapping": {
            "high_priority": "#FF4444",  # Red
            "medium_priority": "#FFA500",  # Orange
            "low_priority": "#4444FF",  # Blue
            "unread": "#FFFFFF",  # White
            "read": "#E0E0E0",  # Light gray
            "replied": "#00C853",  # Green
            "follow_up": "#FFD600",  # Yellow
            "needs_review": "#FF6E00",  # Dark orange
            "waiting_on_others": "#7E57C2",  # Purple
            "pending_approval": "#F48FB1",  # Pink
            "urgent": "#D50000",  # Dark red
            "work": "#1976D2",  # Blue
            "personal": "#388E3C",  # Green
            "finance": "#388E3C",  # Green
            "travel": "#00838F",  # Teal
            "healthcare": "#E91E63",  # Pink
            "shopping": "#FF5722",  # Deep orange
            "subscription": "#9E9E9E",  # Gray
            "newsletter": "#607D8B",  # Blue gray
            "promotional": "#FF5722",  # Deep orange
            "automated": "#BDBDBD",  # Gray
            "social_notification": "#FFC107",  # Amber
            "custom_1": "#8E24AA",  # Purple
            "custom_2": "#00BCD4",  # Cyan
            "custom_3": "#FF9800",  # Orange
            "custom_4": "#4CAF50",  # Green
            "custom_5": "#212121"  # Black
        },
        "default_labels": [
            "low_priority",
            "unread"
        ],
        "custom_rules": [
            {
                "name": "Finance emails",
                "condition": "subject contains invoice OR receipt OR payment OR billing",
                "labels": ["finance", "needs_review"]
            },
            {
                "name": "Travel emails",
                "condition": "subject contains flight OR hotel OR booking OR reservation",
                "labels": ["travel", "subscription"]
            },
            {
                "name": "Healthcare emails",
                "condition": "subject contains appointment OR medication OR prescription OR lab",
                "labels": ["healthcare", "important"]
            }
        ]
    }
}

# Outlook connection details (already active)
OUTLOOK_CONNECTION = {
    "status": "active",
    "email": "bkushner@outlook.com",
    "display_name": "Brian Kushner"
}