# Email Management Agent

A comprehensive automated email management system that analyzes, cleans, and optimizes your email workflow.

## Features

### 1. **Inbox Analysis & Noise Removal**
- Automatically categorizes emails (Important, Newsletter, Promotional, Social, Update, Personal)
- Identifies noise emails (newsletters, promotions, spam)
- Extracts action items from emails
- Generates email summaries

### 2. **Junk Email Review**
- Reviews junk/spam folder for false positives
- Identifies legitimate emails incorrectly filtered
- Recommends moving legitimate emails back to inbox
- Learns from user feedback

### 3. **Review Task Management**
- Creates ToDo tasks for emails requiring action
- Integrates with Outlook To Do board
- Prioritizes tasks based on urgency
- Tracks task completion

### 4. **Optimization & Recommendations**
- Analyzes email patterns and timing
- Identifies top senders
- Recommends auto-label rules
- Suggests unsubscribe opportunities
- Provides noise reduction insights

### 5. **Interactive Dashboard**
- Web-based Streamlit dashboard
- Real-time email analysis visualization
- Junk folder review interface
- Task management interface
- Optimization recommendations viewer

## Installation

```bash
# Install dependencies
pip install -r email_management_agent/requirements.txt

# Install Streamlit
pip install streamlit
```

## Usage

### Run the Agent

```bash
# Run demo mode
python run_email_agent.py

# Run with dashboard
streamlit run email_management_agent/dashboard.py

# Run scheduled analysis
python email_management_agent/scheduler.py
```

### Dashboard Access

The dashboard runs on `http://localhost:8501` by default.

## Components

- `email_analyzer.py` - Email categorization and analysis
- `junk_reviewer.py` - Junk folder review and false positive detection
- `review_manager.py` - ToDo task creation and management
- `optimization_engine.py` - Pattern analysis and recommendations
- `orchestrator.py` - Main coordination logic
- `dashboard.py` - Streamlit web interface
- `scheduler.py` - Scheduled task execution

## Integration

### Outlook Integration
- Uses Outlook API for email access
- Connected to: bkushner@outlook.com
- Supports inbox, junk, sent folders
- Creates tasks in Outlook To Do

### Gmail Integration (Optional)
- OAuth authentication via Composio
- Same analysis capabilities
- Alternative email source

## Configuration

Edit `email_management_agent/config.py` to customize:
- Analysis thresholds
- Junk review period
- Auto-label rules
- Dashboard settings

## License

MIT License