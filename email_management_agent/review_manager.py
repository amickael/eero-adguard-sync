"""
Review Manager Module
Creates and manages ToDo tasks for emails that need review/action.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from dataclasses import dataclass
from .email_analyzer import EmailAnalysis, EmailCategory

class ReviewManager:
    """Manages ToDo tasks for email review and action items"""
    
    def __init__(self):
        self.todo_list_name = "Email Management"
        self.task_cache = {}
        
    def create_review_tasks(self, analyses: List[EmailAnalysis]) -> List[Dict]:
        """
        Create ToDo tasks for emails that need action
        
        Args:
            analyses: List of email analyses
            
        Returns:
            List of created task dictionaries
        """
        tasks = []
        
        for analysis in analyses:
            if analysis.needs_action:
                task = self._create_task_from_email(analysis)
                task['id'] = f"task_{analysis.message_id}"  # Generate ID
                tasks.append(task)
                self.task_cache[analysis.message_id] = task['id']
        
        return tasks
    
    def _create_task_from_email(self, analysis: EmailAnalysis) -> Dict:
        """Create a ToDo task from email analysis"""
        task_title = self._format_task_title(analysis)
        task_body = self._format_task_body(analysis)
        
        # Determine due date based on urgency
        due_date = self._calculate_due_date(analysis)
        
        # Determine priority
        priority = self._determine_priority(analysis)
        
        return {
            'title': task_title,
            'body': task_body,
            'due_date': due_date,
            'priority': priority,
            'email_id': analysis.message_id,
            'category': analysis.category.value,
            'sender': analysis.sender,
            'created_at': datetime.now().isoformat()
        }
    
    def _format_task_title(self, analysis: EmailAnalysis) -> str:
        """Format task title from email"""
        subject = analysis.subject
        sender = analysis.sender.split('@')[-1] if '@' in analysis.sender else analysis.sender
        
        # Add prefix based on category
        prefix = ""
        if analysis.category == EmailCategory.IMPORTANT:
            prefix = "[URGENT] "
        elif analysis.category == EmailCategory.ACTION_REQUIRED:
            prefix = "[ACTION] "
        elif analysis.category == EmailCategory.PROMOTIONAL:
            prefix = "[PROMO] "
        
        return f"{prefix}{subject}"
    
    def _format_task_body(self, analysis: EmailAnalysis) -> str:
        """Format task body from email analysis"""
        body = f"""
Email Review Required
=====================

Subject: {analysis.subject}
Sender: {analysis.sender}
Received: {analysis.received_date}
Category: {analysis.category.value}

Summary:
{analysis.summary}

Action Items:
"""
        
        if analysis.action_items:
            for i, item in enumerate(analysis.action_items, 1):
                body += f"{i}. {item}\n"
        else:
            body += "- No specific action items identified\n"
        
        body += f"""
Confidence: {analysis.confidence:.1%}
"""
        
        return body.strip()
    
    def _calculate_due_date(self, analysis: EmailAnalysis) -> Optional[str]:
        """Calculate due date for task"""
        # Handle timezone-aware datetimes
        received = analysis.received_date
        if received.tzinfo is not None:
            received = received.replace(tzinfo=None)
        
        days_old = (datetime.now() - received).days
        
        if days_old > 7:
            # Urgent - due today
            return datetime.now().replace(hour=17, minute=0, second=0, microsecond=0).isoformat()
        elif days_old > 3:
            # Due in 2 days
            due = datetime.now() + timedelta(days=2)
            return due.replace(hour=17, minute=0, second=0, microsecond=0).isoformat()
        else:
            # Due in 5 days
            due = datetime.now() + timedelta(days=5)
            return due.replace(hour=17, minute=0, second=0, microsecond=0).isoformat()
    
    def _determine_priority(self, analysis: EmailAnalysis) -> str:
        """Determine task priority"""
        if analysis.category == EmailCategory.IMPORTANT:
            return "high"
        elif analysis.category == EmailCategory.ACTION_REQUIRED:
            return "medium"
        else:
            return "low"
    
    def get_pending_tasks(self) -> List[Dict]:
        """Get all pending tasks"""
        return [task for task in self.task_cache.values() 
                if task.get('status') != 'completed']
    
    def mark_task_complete(self, email_id: str) -> bool:
        """Mark a task as complete"""
        if email_id in self.task_cache:
            self.task_cache[email_id]['status'] = 'completed'
            return True
        return False
    
    def get_tasks_by_category(self, category: EmailCategory) -> List[Dict]:
        """Get tasks by email category"""
        return [task for task in self.task_cache.values() 
                if task.get('category') == category.value]
    
    def get_overdue_tasks(self) -> List[Dict]:
        """Get tasks that are overdue"""
        overdue = []
        now = datetime.now()
        
        for task in self.task_cache.values():
            due_date_str = task.get('due_date')
            if due_date_str:
                try:
                    due_date = datetime.fromisoformat(due_date_str.replace('Z', '+00:00'))
                    if due_date < now and task.get('status') != 'completed':
                        overdue.append(task)
                except:
                    pass
        
        return overdue