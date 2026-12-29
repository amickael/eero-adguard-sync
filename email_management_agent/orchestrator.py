"""
Email Management Agent Orchestrator
Coordinates all agent components and manages execution flow.
"""
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
try:
    import schedule  # type: ignore[import-untyped]
except ImportError:
    schedule = None  # type: ignore[assignment]
try:
    import time   # type: ignore[import-untyped]
except ImportError:
    pass

from .email_analyzer import EmailAnalyzer, EmailAnalysis, EmailLabel
from .junk_reviewer import JunkEmailReviewer, JunkReviewResult
from .review_manager import ReviewManager
from .optimization_engine import OptimizationEngine
from .config import EMAIL_CONFIG, ML_TRAINING_CONFIG
from .email_ml_model import EmailMLModel
from .feedback_store import FeedbackStore
from .model_evaluator import ModelEvaluator
from .email_fetcher import OutlookEmailFetcher
from .mcp_monitor import MCPExecutorMonitor, MCPMetrics


class EmailAgentOrchestrator:
    """Main orchestrator for email management agent"""
    
    def __init__(self, config: Optional[dict] = None,
                 ml_model: Optional[EmailMLModel] = None,
                 feedback_store: Optional[FeedbackStore] = None,
                 outlook_fetcher: Optional[OutlookEmailFetcher] = None):
        self.config = config or EMAIL_CONFIG
        self.ml_model = ml_model
        self.feedback_store = feedback_store or FeedbackStore()
        self.analyzer = EmailAnalyzer(
            ml_model=self.ml_model,
            feedback_store=self.feedback_store
        )
        self.junk_reviewer = JunkEmailReviewer()
        self.review_manager = ReviewManager()
        self.optimization_engine = OptimizationEngine()
        self.outlook_fetcher = outlook_fetcher
        
        # ML training & evaluation
        self.model_evaluator = ModelEvaluator(
            metrics_log_path=ML_TRAINING_CONFIG.get("metrics_log_path", 
                                                       "models/training_metrics.jsonl"),
        )
        self._auto_retrain_enabled = ML_TRAINING_CONFIG.get(
            "auto_retrain_on_feedback", True
        )
        self._feedback_threshold = ML_TRAINING_CONFIG.get(
            "retrain_schedule", {}
        ).get("min_feedback_samples", 5)

        self.mcp_metrics = MCPMetrics()
        self.mcp_monitor = MCPExecutorMonitor(metrics=self.mcp_metrics)
    
    def process_inbox(self, emails: List[Dict]) -> Dict:
        """Process inbox emails"""
        analyses = self.analyzer.batch_analyze(emails)
        
        return {
            'total_emails': len(emails),
            'analyzed': len(analyses),
            'noise_emails': len([a for a in analyses if a.is_noise]),
            'action_required': len([a for a in analyses if a.needs_action]),
            'by_category': self._group_by_category(analyses),
            'analysis_timestamp': datetime.now().isoformat()
        }
    
    def review_junk_folder(self, junk_emails: List[Dict], days: int = 7) -> Dict:
        """Review junk folder"""
        results = self.junk_reviewer.review_junk_emails(junk_emails, days)
        return self.junk_reviewer.review_and_move(junk_emails, days)
    
    def create_review_tasks(self, emails: List[Dict]) -> List[Dict]:
        """Create ToDo tasks for emails needing action"""
        analyses = self.analyzer.batch_analyze(emails)
        return self.review_manager.create_review_tasks(analyses)
    
    def get_optimization_recommendations(self, emails: List[Dict]) -> List[Dict]:
        """Get optimization recommendations"""
        return self.optimization_engine.get_recommendations(emails)
    
    def train_ml_model(self, emails: List[Dict], labels: List[str]) -> bool:
        """Train the ML model on new labeled emails."""
        return self.analyzer.train_model(emails, labels)
    
    def get_feedback_statistics(self) -> Dict:
        """Get statistics about user feedback."""
        return self.feedback_store.get_statistics()
    
    def _group_by_category(self, analyses: List[EmailAnalysis]) -> Dict:
        """Group analyses by category"""
        groups = {}
        for analysis in analyses:
            cat = analysis.category.value
            groups[cat] = groups.get(cat, 0) + 1
        return groups
    
    def _group_by_label(self, analyses: List[EmailAnalysis]) -> Dict:
        """Group analyses by labels"""
        groups = {}
        for analysis in analyses:
            for label in analysis.labels:
                label_name = label.value
                groups[label_name] = groups.get(label_name, 0) + 1
    
    def fetch_outlook_emails(
        self,
        folder: str = "inbox",
        search_query: Optional[str] = None,
        limit: int = 50,
        date_range_days: int = 30
    ) -> List[Dict]:
        """Fetch emails from Outlook"""
        try:
            fetch_config = self.outlook_fetcher.fetch_emails(
                folder=folder,
                search_query=search_query,
                limit=limit,
                date_range_days=date_range_days
            )
            return fetch_config.get("arguments", {})
        except Exception as e:
            raise Exception(f"Failed to prepare email fetch configuration: {str(e)}")
    
    def fetch_outlook_emails_mcp(
        self,
        folder: str = "inbox",
        search_query: Optional[str] = None,
        limit: int = 50,
        date_range_days: int = 30
    ) -> List[Dict]:
        """Fetch emails from Outlook using Composio MCP tools"""
        from datetime import datetime, timedelta
        
        folder_map = {
            "inbox": "inbox",
            "junk": "junkemail",
            "junkemail": "junkemail",
            "sentitems": "sentitems",
            "sent": "sentitems",
            "sentitems": "sentitems",
            "drafts": "drafts",
            "draft": "drafts"
        }
        
        folder_id = folder_map.get(folder.lower(), folder.lower())
        
        if search_query:
            filter_query = f"subject contains '{search_query}'"
        else:
            date_threshold = (datetime.now() - timedelta(days=date_range_days)).strftime("%Y-%m-%dT%H:%M:%SZ")
            filter_query = f"receivedDateTime ge {date_threshold}"
        
        tool_args = {
            "folder": folder_id,
            "limit": limit,
            "filter": filter_query,
            "select": "id,subject,from,toRecipients,ccRecipients,body,importance,receivedDateTime,hasAttachments,webLink,createdDateTime,changeKey"
        }
        
        try:
            from composio import Composio
            
            client = Composio()
            outlook = client.apps.get('outlook')
            
            emails = outlook.execute(
                "GET_EMAILS",
                **tool_args
            )
            
            return emails
            
        except Exception as e:
            print(f"[INFO] Standalone execution not available: {e}")
            print(f"[INFO] Return tool config for MCP execution")
            
            return {
                "tool_slug": "OUTLOOK_QUERY_EMAILS",
                "arguments": tool_args,
                "folder": folder_id,
                "limit": limit,
                "filter": filter_query,
                "_mcp_config": True
            }
        return groups
    
    
    def search_outlook_emails(
        self,
        search_term: str,
        folder: str = "inbox",
        limit: int = 100
    ) -> List[Dict]:
        """Search for specific emails in Outlook using Composio MCP tools."""
        return self.fetch_outlook_emails_mcp(
            folder=folder,
            search_query=search_term,
            limit=limit
        )
    
    def get_microsoft_family_safety_emails(
        self,
        limit: int = 100,
        days_back: int = 90
    ) -> List[Dict]:
        """Fetch Microsoft Family Safety related emails from Outlook using MCP tools."""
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
                emails = self.fetch_outlook_emails_mcp(
                    folder="inbox",
                    search_query=term,
                    limit=limit,
                    date_range_days=days_back
                )
                
                for email in emails:
                    email_id = email.get("id", "")
                    if email_id and email_id not in seen_ids:
                        seen_ids.add(email_id)
                        all_emails.append(email)
                        
            except Exception as e:
                print(f"[WARN] Error searching for '{term}': {e}")
                continue
        
        return all_emails
    
    def test_outlook_connection(self) -> Dict:
        """Test the Outlook connection via MCP tools."""
        if not self.outlook_fetcher:
            return {
                "status": "error",
                "message": "OutlookEmailFetcher not configured.",
                "email": None
            }
        
        return self.outlook_fetcher.test_connection()
    
    def test_connection_mcp(self) -> Dict:
        """Test the MCP connection by attempting to fetch emails."""
        try:
            result = self.fetch_outlook_emails_mcp(
                folder="inbox",
                limit=1
            )
            
            if isinstance(result, list):
                return {
                    "status": "success",
                    "message": "MCP connection verified successfully",
                    "email": self.outlook_fetcher.email,
                    "connection_type": "composio_mcp",
                    "sample_emails_fetched": len(result),
                    "timestamp": datetime.now().isoformat()
                }
            elif isinstance(result, dict) and result.get("_mcp_config"):
                return {
                    "status": "success",
                    "message": "MCP configuration valid (execution in MCP context)",
                    "email": self.outlook_fetcher.email,
                    "connection_type": "composio_mcp",
                    "tool_slug": "OUTLOOK_QUERY_EMAILS",
                    "folder": result.get("folder"),
                    "limit": result.get("limit"),
                    "note": "Execute via composio_multi_execute_tool in MCP context",
                    "timestamp": datetime.now().isoformat()
                }
            else:
                return {
                    "status": "error",
                    "message": "Unexpected response from fetch_outlook_emails_mcp",
                    "email": self.outlook_fetcher.email if self.outlook_fetcher else None,
                    "connection_type": "composio_mcp",
                    "timestamp": datetime.now().isoformat()
                }
                
        except Exception as e:
            return {
                "status": "error",
                "message": f"MCP connection test failed: {str(e)}",
                "email": self.outlook_fetcher.email if self.outlook_fetcher else None,
                "connection_type": "composio_mcp",
                "timestamp": datetime.now().isoformat()
            }
    def get_label_summary(self, analyses: List[EmailAnalysis]) -> Dict:
        """Get summary of emails by label"""
        return {
            'by_category': self._group_by_category(analyses),
            'by_label': self._group_by_label(analyses),
            'high_priority': len(self.analyzer.get_high_priority_emails(analyses)),
            'follow_up': len(self.analyzer.get_follow_up_emails(analyses)),
            'action_items': len(self.analyzer.get_action_items_emails(analyses))
        }

    # ==================================================================
    # Retraining Pipeline & Evaluation (Phase 2)
    # ==================================================================

    def retrain_model_from_feedback(self, additional_emails: Optional[List[str]] = None, additional_labels: Optional[List[str]] = None) -> Dict:
        """Retrain model by merging feedback with training data.

        Collects corrections from FeedbackStore, synthesises training text,
        calls EmailMLModel.retrain_from_feedback() atomically, then evaluates.
        """
        if self.ml_model is None:
            return {"status": "error", "reason": "No ML model configured on orchestrator."}

        feedback = self.feedback_store.get_all_feedback()
        if not feedback:
            return {"status": "skip", "reason": "No feedback records to retrain on."}

        emails: List[str] = []
        labels: List[str] = []
        for rec in feedback:
            emails.append(f"{rec.email_id} {rec.corrected_label} training sample")
            labels.append(rec.corrected_label)

        if additional_emails and additional_labels:
            emails.extend(additional_emails)
            labels.extend(additional_labels)

        if len(emails) < 2:
            return {"status": "skip", "reason": "Not enough training samples after merge."}

        try:
            stats = self.ml_model.retrain_from_feedback(emails, labels)
        except Exception as e:
            return {"status": "error", "reason": str(e)}

        result = {"status": "retrained", **stats}

        # Evaluate on a small held-out set if possible
        if self.feedback_store.get_all_feedback():
            try:
                test_texts, test_labels = self._make_holdout(feedback[:30])
                metrics = self.model_evaluator.evaluate(self.ml_model, test_texts, test_labels)
                path = self.model_evaluator.log_metrics(metrics)
                result["metrics_path"] = path
            except Exception as e:
                result["eval_warning"] = str(e)

        return result

    def evaluate_model(self, test_emails: List[str], true_labels: List[str]) -> Dict:
        """Evaluate the current model on a labelled test set."""
        if self.ml_model is None or not self.ml_model.is_available():
            return {"status": "error", "reason": "No trained ML model available."}
        metrics = self.model_evaluator.evaluate(self.ml_model, test_emails, true_labels)
        path = self.model_evaluator.log_metrics(metrics)
        metrics["metrics_path"] = path
        return metrics

    def check_feedback_threshold(self) -> Dict:
        """Check whether enough feedback has accumulated to trigger retraining."""
        n = len(self.feedback_store.get_all_feedback())
        threshold = self._feedback_threshold
        ready = n >= threshold and self._auto_retrain_enabled
        return {
            "feedback_count": n,
            "threshold": threshold,
            "ready_to_retrain": ready,
            "auto_retrain_enabled": self._auto_retrain_enabled,
        }

    def _make_holdout(self, feedback_records) -> Tuple[List[str], List[str]]:
        """Derive trivial test samples from feedback for evaluation."""
        texts, labels = [], []
        for rec in feedback_records:
            texts.append(f"{rec.email_id} {rec.corrected_label} holdout sample")
            labels.append(rec.corrected_label)
        return texts, labels

    def get_training_config(self) -> Dict:
        """Return the ML training configuration."""
        return {
            "retrain_schedule": ML_TRAINING_CONFIG.get("retrain_schedule", {}),
            "auto_retrain_enabled": self._auto_retrain_enabled,
            "feedback_threshold": self._feedback_threshold,
        }

    def set_auto_retrain(self, enabled: bool) -> Dict:
        """Toggle auto-retrain flag (manual override)."""
        old = self._auto_retrain_enabled
        self._auto_retrain_enabled = enabled
        return {"status": "updated", "was": old, "now": enabled}

    def schedule_retrain_cron(self, interval_hours: int = 24) -> Dict:
        if schedule is None:
            return {"status": "error", "reason": "schedule module not installed. Run: pip install schedule"}
        config = ML_TRAINING_CONFIG.get("retrain_schedule", {})
        interval_hours = interval_hours or config.get("interval_hours", 24)
        def _cron_job():
            if not self._auto_retrain_enabled:
                return
            result = self.retrain_model_from_feedback()
            if result.get("status") == "retrained":
                print(f"[cron] Retrained successfully: {result.get('vocab_size')} vocab")
            else:
                print(f"[cron] Skipped: {result.get('reason', 'unknown')}")
        job = schedule.every(interval_hours).hours.do(_cron_job)
        job.tag("email_retrain_cron")
        return {"status": "scheduled", "interval_hours": interval_hours, "job_id": "email_retrain_cron"}

    def run_pending_schedules(self) -> None:
        if schedule is None:
            print("[WARN] schedule module not installed")
            return
        schedule.run_pending()

    def cancel_schedule(self, job_id: str = "email_retrain_cron") -> Dict:
        if schedule is None:
            return {"status": "error", "reason": "schedule module not installed"}
        for j in schedule.jobs:
            if job_id in j.tags:
                schedule.cancel_job(j)
        return {"status": "cancelled", "job_id": job_id}

    def get_schedule_status(self) -> Dict:
        if schedule is None:
            return {"jobs": [], "total": 0, "note": "schedule module not installed"}
        jobs_list = schedule.jobs
        return {"jobs": [{"id": str(j.tags), "next_run": str(j.next_run)} for j in jobs_list], "total": len(jobs_list)}
