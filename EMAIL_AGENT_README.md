# Email Management Agent - User Guide

## Overview
An automated email management system that cleans your inbox, reviews junk folder for false positives, creates ToDo tasks for action items, and provides optimization recommendations.

## Features

### 1. Inbox Analysis & Noise Removal
- Automatically categorizes emails (Important, Newsletter, Promotional, Social, Update, Personal)
- Identifies noise emails (newsletters, promotions, spam)
- Extracts action items from emails
- Generates email summaries

### 2. Junk Email Review
- Reviews junk/spam folder for false positives
- Identifies legitimate emails incorrectly filtered
- Recommends moving legitimate emails back to inbox
- Learns from user feedback

### 3. Review Task Management
- Creates ToDo tasks for emails requiring action
- Integrates with Outlook To Do board
- Prioritizes tasks based on urgency
- Tracks task completion

### 4. Optimization & Recommendations
- Analyzes email patterns and timing
- Identifies top senders
- Recommends auto-label rules
- Suggests unsubscribe opportunities
- Provides noise reduction insights

### 5. Interactive Dashboard
- Web-based Streamlit dashboard
- Real-time email analysis visualization
- Junk folder review interface
- Task management interface
- Optimization recommendations viewer

## Installation

```bash
cd /Users/briankushner/Projects/eero-sync
pip install streamlit schedule pandas numpy
```

## Usage

### Run Demo Mode
```bash
python run_email_agent.py
```

### Run with Dashboard
```bash
streamlit run email_management_agent/dashboard.py
```

### Run Scheduled Agent
```bash
python email_management_agent/scheduler.py
```

## Components

| File | Purpose |
|------|---------|
| `email_analyzer.py` | Email categorization and analysis |
| `junk_reviewer.py` | Junk folder review and false positive detection |
| `review_manager.py` | ToDo task creation and management |
| `optimization_engine.py` | Pattern analysis and recommendations |
| `orchestrator.py` | Main coordination logic |
| `dashboard.py` | Streamlit web interface |
| `scheduler.py` | Scheduled task execution |

## Scheduled Tasks

Three automated schedules have been created:

1. **Daily Email Inbox Analysis** (sched_2fda6bea-1a13-4e26-aabf-acf0ca2851a0)
   - Runs daily at 9:00 AM
   - Analyzes inbox emails for noise and categorization
   - Generates daily analysis reports

2. **Weekly Junk Folder Review** (sched_90c6fc8a-fb37-4dfd-9379-ee0efa29a3a4)
   - Runs every Sunday at 10:00 AM PST
   - Reviews junk folder for false positives
   - Identifies legitimate emails to move to inbox

3. **Weekly Email Optimization Review** (sched_05771106-154f-4b44-8a14-39ad2ac83699)
   - Runs every Monday at 8:00 AM PST
   - Analyzes email patterns from last 30 days
   - Generates optimization recommendations

## Outlook Integration

**Connected Account:** bkushner@outlook.com

The agent uses Outlook API to fetch emails, create ToDo tasks, move emails between folders, and apply labels.

## Gmail Integration (Optional)

To enable Gmail integration, connect using this link:
[Connect Gmail](https://connect.composio.dev/link/lk_IS8TJyBnEm2G)

## Dashboard Access

The dashboard runs on `http://localhost:8501`:

1. **📥 Inbox Analysis** - View all emails with categories, filter by category/date
2. **🗑️ Junk Review** - Review junk folder, move legitimate emails to inbox
3. **✅ Tasks to Review** - View action-required emails, mark complete
4. **📈 Optimizations** - View and implement recommendations

## Configuration

Edit `email_management_agent/config.py` to customize analysis thresholds, junk review period, and dashboard settings.

## API Usage

```python
from email_management_agent import EmailAnalyzer, JunkEmailReviewer, ReviewManager, OptimizationEngine
from email_management_agent.orchestrator import EmailAgentOrchestrator

orchestrator = EmailAgentOrchestrator()
results = orchestrator.process_inbox(emails)
junk_results = orchestrator.review_junk_folder(junk_emails, days=7)
tasks = orchestrator.create_review_tasks(emails)
recommendations = orchestrator.get_optimization_recommendations(emails)
```

## Next Steps

1. ✅ Run demo: `python run_email_agent.py`
2. 📧 Connect Gmail (optional): [Connect Gmail](https://connect.composio.dev/link/lk_IS8TJyBnEm2G)
3. 📊 Start dashboard: `streamlit run email_management_agent/dashboard.py`
4. ⏰ Review scheduled tasks in your Cline dashboard