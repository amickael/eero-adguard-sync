"""
Dashboard Module
Provides web interface for email management agent interaction.
"""
import streamlit as st
from datetime import datetime
from typing import Dict, List
from .email_analyzer import EmailAnalyzer, EmailCategory, EmailLabel
from .junk_reviewer import JunkEmailReviewer
from .review_manager import ReviewManager
from .optimization_engine import OptimizationEngine

class EmailDashboard:
    """Streamlit dashboard for email management agent"""
    
    def __init__(self):
        self.analyzer = EmailAnalyzer()
        self.junk_reviewer = JunkEmailReviewer()
        self.review_manager = ReviewManager()
        self.optimization_engine = OptimizationEngine()
        
    def run(self):
        st.set_page_config(page_title="Email Management Agent", page_icon="📧", layout="wide")
        st.title("📧 Email Management Agent")
        st.markdown("---")
        with st.sidebar:
            st.header("Controls")
            if st.button("📥 Analyze Inbox"): st.session_state['analyzing'] = True
            if st.button("🗑️ Review Junk Folder"): st.session_state['reviewing_junk'] = True
            if st.button("✅ Mark Tasks Complete"): st.session_state['completing_tasks'] = True
            st.markdown("---")
            st.info("📊 Dashboard refreshes every 5 minutes")
        self._render_overview()
        tab1, tab2, tab3, tab4 = st.tabs(["📥 Inbox Analysis", "🗑️ Junk Review", "✅ Tasks to Review", "📈 Optimizations"])
        with tab1: self._render_inbox_analysis()
        with tab2: self._render_junk_review()
        with tab3: self._render_tasks()
        with tab4: self._render_optimizations()
    
    def _render_overview(self):
        """Render overview section"""
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Total Emails", "1,247")
        with col2:
            st.metric("Noise Ratio", "23%")
        with col3:
            st.metric("Actions Required", "12")
        with col4:
            st.metric("Junk False Positives", "3")
        
        st.markdown("---")
        st.subheader("🏷️ Label Statistics")
        
        label_cols = st.columns(5)
        with label_cols[0]:
            st.metric("High Priority", "8")
        with label_cols[1]:
            st.metric("Follow Up", "15")
        with label_cols[2]:
            st.metric("Newsletters", "42")
        with label_cols[3]:
            st.metric("Promotional", "67")
        with label_cols[4]:
            st.metric("Custom Labels", "5")
    
    def _render_inbox_analysis(self):
        """Render inbox analysis tab"""
        st.header("Inbox Analysis")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            category_filter = st.selectbox(
                "Filter by Category",
                ["All", "Important", "Action Required", "Newsletter", "Promotional"]
            )
        with col2:
            label_filter = st.multiselect(
                "Filter by Label",
                options=["High Priority", "Follow Up", "Needs Review", "Urgent", "Work", "Personal", "Finance", "Travel", "Newsletter", "Promotional"],
                default=[]
            )
        with col3:
            search_query = st.text_input("Search emails")
        
        st.subheader("Email List")
        
        emails = [
            {"subject": "Meeting Tomorrow", "sender": "boss@company.com", "category": "important", "labels": ["high_priority", "follow_up"]},
            {"subject": "Weekly Newsletter", "sender": "newsletter@company.com", "category": "newsletter", "labels": ["newsletter", "subscription"]},
            {"subject": "Sale - 50% Off", "sender": "promo@shop.com", "category": "promotional", "labels": ["promotional", "shopping"]},
            {"subject": "Invoice #12345", "sender": "billing@service.com", "category": "update", "labels": ["finance", "needs_review"]},
        ]
        
        # Filter emails
        filtered_emails = emails
        if label_filter:
            label_map = {
                "High Priority": "high_priority",
                "Follow Up": "follow_up",
                "Needs Review": "needs_review",
                "Urgent": "urgent",
                "Work": "work",
                "Personal": "personal",
                "Finance": "finance",
                "Travel": "travel",
                "Newsletter": "newsletter",
                "Promotional": "promotional"
            }
            filtered_labels = [label_map[label] for label in label_filter if label in label_map]
            filtered_emails = [e for e in filtered_emails if any(l in filtered_labels for l in e['labels'])]
        
        for email in filtered_emails:
            with st.expander(f"{email['sender']} - {email['subject']}"):
                st.write(f"**From:** {email['sender']}")
                st.write(f"**Category:** {email['category']}")
                
                # Display labels
                if email['labels']:
                    st.write("**Labels:**")
                    cols = st.columns(len(email['labels']))
                    for i, label in enumerate(email['labels']):
                        with cols[i]:
                            st.label(label.replace('_', ' ').title())
                
                st.button("Mark as Read", key=email['subject'])
                st.button("Move to Junk", key=f"junk_{email['subject']}")
    
    def _render_junk_review(self):
        """Render junk review tab"""
        st.header("Junk Folder Review")
        
        st.info("Reviewing last 7 days of junk emails...")
        
        # Filter by label
        label_filter = st.selectbox(
            "Filter by Label",
            ["All", "Newsletter", "Promotional", "Automated", "Social Notification"]
        )
        
        junk_emails = [
            {"subject": "Invoice #12345", "sender": "billing@service.com", "legitimate": True, "labels": ["newsletter"]},
            {"subject": "You've won!", "sender": "winner@scam.com", "legitimate": False, "labels": ["promotional"]},
            {"subject": "Password Reset", "sender": "noreply@platform.com", "legitimate": True, "labels": ["automated"]},
            {"subject": "Someone liked your photo", "sender": "social@network.com", "legitimate": False, "labels": ["social_notification"]},
        ]
        
        # Filter junk emails
        filtered_junk = junk_emails
        if label_filter != "All":
            label_map = {
                "Newsletter": "newsletter",
                "Promotional": "promotional",
                "Automated": "automated",
                "Social Notification": "social_notification"
            }
            target_label = label_map.get(label_filter)
            if target_label:
                filtered_junk = [e for e in junk_emails if target_label in e.get('labels', [])]
        
        for email in filtered_junk:
            with st.expander(f"{email['sender']} - {email['subject']}"):
                st.write(f"**Sender:** {email['sender']}")
                st.write(f"**Legitimate:** {'✅ Yes' if email['legitimate'] else '❌ No'}")
                
                # Display labels
                if email.get('labels'):
                    st.write("**Labels:**")
                    cols = st.columns(len(email['labels']))
                    for i, label in enumerate(email['labels']):
                        with cols[i]:
                            st.label(label.replace('_', ' ').title())
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("Move to Inbox", key=email['subject'], use_container_width=True):
                        st.success(f"Moved {email['subject']} to inbox")
                with col2:
                    if st.button("Keep in Junk", key=f"keep_{email['subject']}"):
                        st.info(f"Kept {email['subject']} in junk")
        
        st.markdown("---")
        st.metric("Legitimate Emails Found", "2")
        st.metric("Spam Confirmed", "1")
    
    def _render_tasks(self):
        """Render tasks tab"""
        st.header("Tasks to Review")
        
        # Filter by label
        label_filter = st.selectbox(
            "Filter by Label",
            ["All", "High Priority", "Follow Up", "Needs Review", "Urgent", "Work", "Personal"]
        )
        
        tasks = [
            {"title": "Meeting Tomorrow", "sender": "boss@company.com", "priority": "high", "status": "pending", "labels": ["high_priority", "follow_up"]},
            {"title": "Review Proposal", "sender": "client@partner.com", "priority": "medium", "status": "pending", "labels": ["needs_review"]},
            {"title": "Approve Budget", "sender": "finance@company.com", "priority": "high", "status": "pending", "labels": ["urgent", "work"]},
        ]
        
        # Filter tasks
        filtered_tasks = tasks
        if label_filter != "All":
            label_map = {
                "High Priority": "high_priority",
                "Follow Up": "follow_up",
                "Needs Review": "needs_review",
                "Urgent": "urgent",
                "Work": "work",
                "Personal": "personal"
            }
            target_label = label_map.get(label_filter)
            if target_label:
                filtered_tasks = [t for t in tasks if target_label in t.get('labels', [])]
        
        for task in filtered_tasks:
            with st.expander(f"{task['title']}"):
                st.write(f"**From:** {task['sender']}")
                st.write(f"**Priority:** {task['priority']}")
                
                # Display task labels
                if task.get('labels'):
                    st.write("**Labels:**")
                    cols = st.columns(len(task['labels']))
                    for i, label in enumerate(task['labels']):
                        with cols[i]:
                            st.label(label.replace('_', ' ').title())
                
                col1, col2, col3 = st.columns(3)
                with col1:
                    if st.button("✅ Complete", key=f"complete_{task['title']}"):
                        st.success("Task marked complete")
                with col2:
                    if st.button("⏳ Defer", key=f"defer_{task['title']}"):
                        st.info("Task deferred")
                with col3:
                    if st.button("📝 Note", key=f"note_{task['title']}"):
                        st.text_input("Add note", key=f"input_{task['title']}")
    
    def _render_optimizations(self):
        """Render optimizations tab"""
        st.header("Optimization Recommendations")
        
        # Filter by type
        rec_filter = st.selectbox(
            "Filter by Type",
            ["All", "Cleanup", "Filter", "Noise Reduction", "Auto-label", "Label Management"]
        )
        
        recommendations = [
            {"type": "cleanup", "title": "Auto-Archive Old Emails", "description": "Set up automatic archiving for emails older than 30 days", "impact": "medium"},
            {"type": "filter", "title": "Filter Emails from boss@company.com", "description": "This sender sent 15 emails. Create a filter.", "impact": "high"},
            {"type": "noise_reduction", "title": "Reduce Email Noise", "description": "23% of emails are noise. Review unsubscribe options.", "impact": "medium"},
            {"type": "auto_label", "title": "Auto-label Promotional Emails", "description": "Automatically label emails with promotional content as 'Promotional'", "impact": "high"},
            {"type": "label_management", "title": "Review Label Usage", "description": "Analyze which labels are most used and suggest improvements", "impact": "medium"},
        ]
        
        # Filter recommendations
        filtered_recs = recommendations
        if rec_filter != "All":
            filtered_recs = [r for r in recommendations if r['type'] == rec_filter.lower().replace(' ', '_')]
        
        for rec in filtered_recs:
            with st.expander(f"📋 {rec['title']}"):
                st.write(f"**Type:** {rec['type']}")
                st.write(f"**Description:** {rec['description']}")
                st.write(f"**Impact:** {rec['impact']}")
                
                col1, col2 = st.columns(2)
                with col1:
                    if st.button("🚀 Implement", key=f"implement_{rec['title']}"):
                        st.success(f"Implemented: {rec['title']}")
                with col2:
                    if st.button("⏭️ Skip", key=f"skip_{rec['title']}"):
                        st.info(f"Skipped: {rec['title']}")
        
        st.markdown("---")
        st.metric("Total Recommendations", len(filtered_recs))
        st.metric("Implemented", "0")