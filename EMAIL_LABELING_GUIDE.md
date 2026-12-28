# Email Management Agent - Labeling System Guide

## Overview

The Email Management Agent now includes a comprehensive **labeling system** to help you organize, categorize, and prioritize your emails more effectively. Labels provide an additional layer of organization beyond basic categorization.

## Label Categories

### 1. Priority Labels
- **High Priority** (`high_priority`) - Red - Important emails requiring immediate attention
- **Medium Priority** (`medium_priority`) - Orange - Standard priority items
- **Low Priority** (`low_priority`) - Blue - General correspondence

### 2. Status Labels
- **Unread** (`unread`) - White - Emails not yet read
- **Read** (`read`) - Light Gray - Emails already reviewed
- **Replied** (`replied`) - Green - Emails you've responded to
- **Follow Up** (`follow_up`) - Yellow - Emails requiring follow-up action
- **Archived** (`archived`) - Gray - Emails moved to archive

### 3. Action Labels
- **Needs Review** (`needs_review`) - Dark Orange - Requires your attention
- **Waiting on Others** (`waiting_on_others`) - Purple - Awaiting response from others
- **Pending Approval** (`pending_approval`) - Pink - Awaiting approval
- **Urgent** (`urgent`) - Dark Red - Time-sensitive items

### 4. Category Labels
- **Work** (`work`) - Blue - Professional emails
- **Personal** (`personal`) - Green - Personal correspondence
- **Finance** (`finance`) - Green - Financial matters
- **Travel** (`travel`) - Teal - Travel-related emails
- **Healthcare** (`healthcare`) - Pink - Medical/health related
- **Shopping** (`shopping`) - Deep Orange - Retail/promotional
- **Subscription** (`subscription`) - Gray - Newsletter subscriptions

### 5. Noise Labels
- **Newsletter** (`newsletter`) - Blue Gray - Newsletter content
- **Promotional** (`promotional`) - Deep Orange - Marketing/sales
- **Automated** (`automated`) - Gray - System-generated emails
- **Social Notification** (`social_notification`) - Amber - Social media updates

### 6. Custom Labels
- **Custom 1-5** - Various colors - User-defined labels

## Automatic Label Assignment

The system automatically assigns labels based on:

1. **Email Category**
   - Important emails → High Priority + Follow Up
   - Action Required → Medium Priority + Needs Review
   - Newsletters → Newsletter + Subscription
   - Promotional → Promotional + Shopping
   - Social → Social Notification
   - Updates → Automated

2. **Content Analysis**
   - Urgent/asap keywords → Urgent label
   - Action requests → Follow Up label
   - Finance keywords → Finance label
   - Travel keywords → Travel label

## Dashboard Features

### Inbox Analysis Tab
- **Filter by Label**: Select multiple labels to filter emails
- **Label Display**: Each email shows its assigned labels
- **Quick Actions**: Add/remove labels from email view

### Tasks Tab
- **Label Filter**: View tasks by label (High Priority, Follow Up, etc.)
- **Label Display**: Tasks show their associated labels
- **Priority Sorting**: Sort by label priority

### Junk Review Tab
- **Label Filter**: Filter junk by type (Newsletter, Promotional, etc.)
- **Label Display**: See labels on potential false positives
- **Smart Moving**: Move to inbox with appropriate labels

### Optimizations Tab
- **Auto-label Recommendations**: Suggestions for labeling rules
- **Label Management**: Review and optimize label usage
- **Type Filter**: Filter recommendations by category

## Configuration

### Enable/Disable Labels
```python
# config.py
"labels": {
    "enabled": True,  # Set to False to disable labeling
    "auto_apply": True  # Auto-apply labels to all emails
}
```

### Custom Label Rules
```python
"custom_rules": [
    {
        "name": "Finance emails",
        "condition": "subject contains invoice OR receipt",
        "labels": ["finance", "needs_review"]
    },
    {
        "name": "Travel emails",
        "condition": "subject contains flight OR hotel",

## Getting Started

1. **Enable Labels**: Ensure `"enabled": True` in config.py
2. **Review Auto-labels**: Check inbox to see automatic labels
3. **Customize**: Add custom rules for your needs
4. **Use Dashboard**: Explore label filtering options
5. **Monitor**: Track label usage in overview statistics

## Tips

- Use **High Priority** for time-sensitive items
- Apply **Follow Up** to emails requiring response
- Mark **Promotional** emails to easily unsubscribe
- Use **Custom Labels** for project-specific organization
- Review **Newsletters** weekly to manage subscriptions

## Label Colors Reference

| Label | Color | Usage |
|-------|-------|-------|
| High Priority | 🔴 Red | Urgent matters |
| Medium Priority | 🟠 Orange | Standard priority |
| Low Priority | 🔵 Blue | General items |
| Follow Up | 🟡 Yellow | Needs action |
| Urgent | ⚫ Dark Red | Time-sensitive |
| Work | 🔵 Blue | Professional |
| Personal | 🟢 Green | Personal |
| Finance | 🟢 Green | Financial |
| Newsletter | ⚪ Gray | Subscriptions |
| Promotional | 🟠 Orange | Marketing |

---

**Note**: Labels are automatically applied based on email analysis. You can customize the behavior in `config.py` and the dashboard provides easy filtering and management.
        "labels": ["travel", "subscription"]
    }
]
```

### Color Customization
```python
"color_mapping": {
    "high_priority": "#FF4444",  # Customize colors
    "follow_up": "#FFD600",
    # ... add your custom colors
}
```

## Usage Examples

### Viewing High Priority Emails
1. Go to Inbox Analysis tab
2. Select "High Priority" from label filter
3. View only high priority emails

### Filtering Follow-up Items
1. Select "Follow Up" label
2. See all emails requiring your action
3. Mark complete when done

### Creating Custom Labels
1. Use Custom 1-5 labels in config.py
2. Define custom rules for automatic assignment
3. Dashboard will apply labels automatically

## Best Practices

1. **Review High Priority Regularly**: Check daily for urgent items
2. **Clear Follow-ups**: Process follow-up emails weekly
3. **Archive Completed**: Move completed items to Archived
4. **Use Categories**: Organize by Work/Personal/Finance
5. **Customize**: Add custom labels for your specific needs