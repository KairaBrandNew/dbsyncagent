"""Batch processor for handling multiple sync operations."""

import asyncio
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime
from src.utils.logger import get_logger
from src.agents.orchestrator import analyze_conflicts_with_ai
from src.database.sync_engine import sync_engine
import json
import os

logger = get_logger(__name__)


class BatchProcessor:
    """Process multiple sync operations from external data sources."""
    
    def __init__(self, data_source, ai_orchestrator_function):
        """
        Initialize batch processor.
        
        Args:
            data_source: DataSourceAdapter instance (CSV, Excel, etc.)
            ai_orchestrator_function: Async function that takes a natural language
                                      command and returns sync results
        """
        self.data_source = data_source
        self.ai_orchestrator = ai_orchestrator_function
    
    async def process_all_issues(
        self,
        auto_approve: bool = False,
        dry_run: bool = False,
        progress_callback: Optional[Callable] = None,
        activity_callback: Optional[Callable] = None
    ) -> Dict[str, Any]:
        """
        Process all issues from external data source.
        
        Args:
            auto_approve: If True, execute without human approval
            dry_run: If True, preview only without executing
            progress_callback: Function(current, total, issue) for progress updates
            activity_callback: Function(log_entry) for agent activity updates
        
        Returns:
            Summary dict with total, successful, failed counts and detailed results
        """
        # Fetch issues
        issues = self.data_source.fetch_issues()
        
        if not issues:
            logger.info("ℹ️  No issues to process")
            return {
                "total": 0,
                "successful": 0,
                "failed": 0,
                "skipped": 0,
                "results": []
            }
        
        total = len(issues)
        successful = 0
        failed = 0
        skipped = 0
        results = []
        
        logger.info(f"🚀 Starting batch processing: {total} tasks")
        
        for i, issue in enumerate(issues):
            try:
                issue_id = issue['issue_id']
                record_id = issue['record_id']
                source_db = issue.get('source_db', '')
                targeted_db = issue.get('targeted_db', '')
                action = issue['action']
                
                logger.info(f"📝 Processing {i+1}/{total}: {issue_id} (Record: {record_id}, {source_db}→{targeted_db})")
                
                # Progress callback
                if progress_callback:
                    # Provide initial progress update (UI may use extended stats)
                    try:
                        progress_callback(i + 1, total, issue, {
                            "successful": successful,
                            "failed": failed,
                            "skipped": skipped
                        })
                    except TypeError:
                        # Fallback for callbacks that don't accept stats
                        progress_callback(i + 1, total, issue)
                
                # Log task start
                if activity_callback:
                    activity_callback({
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                        "task_id": issue_id,
                        "agent": "BatchProcessor",
                        "status": "started",
                        "message": f"🚀 Started processing {issue_id}"
                    })
                
                # Convert issue to natural language command
                command = self._issue_to_command(issue)
                logger.info(f"   Command: {command}")
                
                if activity_callback:
                    activity_callback({
                        "timestamp": datetime.now().strftime("%H:%M:%S"),
                        "task_id": issue_id,
                        "agent": "CommandGenerator",
                        "status": "completed",
                        "message": f"📝 Generated command: {command[:50]}..."
                    })
                
                if dry_run:
                    # Dry run - just preview
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "command": command,
                        "status": "preview",
                        "message": "Dry run - not executed"
                    })
                    skipped += 1
                    # Update progress with latest stats
                    if progress_callback:
                        try:
                            progress_callback(i + 1, total, issue, {
                                "successful": successful,
                                "failed": failed,
                                "skipped": skipped
                            })
                        except TypeError:
                            progress_callback(i + 1, total, issue)
                    continue
                
                # Execute sync via AI orchestrator
                result = None
                try:
                    result = await self.ai_orchestrator(command)
                except Exception as e:
                    # Orchestrator raised an exception; treat as failed
                    failed += 1
                    error_msg = f"Orchestrator error: {str(e)}"
                    logger.error(f"❌ Orchestrator exception for {issue_id}: {error_msg}")
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "status": "error",
                        "error": error_msg,
                        "message": f"❌ Exception: {error_msg}"
                    })
                    try:
                        self.data_source.update_issue_status(issue_id, "Error", error_msg)
                    except:
                        pass
                    continue

                # Defensive: if orchestrator returned no result
                if not result:
                    failed += 1
                    error_msg = "No response from AI orchestrator"
                    logger.error(f"❌ Empty orchestrator result for {issue_id}")
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "status": "error",
                        "error": error_msg,
                        "message": f"❌ {error_msg}"
                    })
                    try:
                        self.data_source.update_issue_status(issue_id, "Error", error_msg)
                    except:
                        pass
                    continue

                # If sync_summary exists, interpret totals and errors
                sync_summary = result.get('sync_summary') if isinstance(result, dict) else None
                if sync_summary is not None:
                    cosmos_updates = sync_summary.get('cosmos_updates', 0)
                    sql_updates = sync_summary.get('sql_updates', 0)
                    total_updates = cosmos_updates + sql_updates
                    has_errors = bool(sync_summary.get('errors'))

                    if has_errors:
                        failed += 1
                        status = "Failed"
                        message = f"❌ Sync errors: {sync_summary.get('errors')}"
                        if activity_callback:
                            activity_callback({
                                "timestamp": datetime.now().strftime("%H:%M:%S"),
                                "task_id": issue_id,
                                "agent": "SyncEngine",
                                "status": "error",
                                "message": message,
                                "details": sync_summary
                            })
                        try:
                            self.data_source.update_issue_status(issue_id, status, message)
                        except:
                            pass
                        results.append({
                            "issue_id": issue_id,
                            "record_id": record_id,
                            "status": "failed",
                            "error": sync_summary.get('errors'),
                            "message": message,
                            "result": result
                        })
                    elif total_updates == 0:
                        # No updates needed -> already synchronized
                        successful += 1
                        status = "Completed"
                        message = "ℹ️ No sync needed - data already synchronized"
                        if activity_callback:
                            activity_callback({
                                "timestamp": datetime.now().strftime("%H:%M:%S"),
                                "task_id": issue_id,
                                "agent": "SyncEngine",
                                "status": "completed",
                                "message": message,
                                "details": sync_summary
                            })
                        try:
                            self.data_source.update_issue_status(issue_id, status, message)
                        except:
                            pass
                        results.append({
                            "issue_id": issue_id,
                            "record_id": record_id,
                            "status": "success",
                            "result": result,
                            "message": message
                        })
                    else:
                        # Normal success with updates
                        successful += 1
                        status = "Completed"
                        message = f"✅ Success: {cosmos_updates} Cosmos, {sql_updates} SQL updates"
                        if activity_callback:
                            activity_callback({
                                "timestamp": datetime.now().strftime("%H:%M:%S"),
                                "task_id": issue_id,
                                "agent": "SyncEngine",
                                "status": "completed",
                                "message": f"✅ Task completed successfully",
                                "details": sync_summary
                            })
                        try:
                            self.data_source.update_issue_status(issue_id, status, message)
                        except:
                            pass
                        results.append({
                            "issue_id": issue_id,
                            "record_id": record_id,
                            "status": "success",
                            "result": result,
                            "message": message
                        })
                    continue

                # If execution_results exist, inspect for already_synchronized or errors
                exec_results = result.get('execution_results') if isinstance(result, dict) else None
                if exec_results:
                    handled = False
                    for exec_result in exec_results:
                        sync_status = exec_result.get('sync_status')
                        if sync_status == 'already_synchronized':
                            successful += 1
                            status = "Completed"
                            message = "ℹ️ No sync needed - data already synchronized"
                            if activity_callback:
                                activity_callback({
                                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                                    "task_id": issue_id,
                                    "agent": "SyncEngine",
                                    "status": "completed",
                                    "message": message,
                                    "details": exec_result
                                })
                            try:
                                self.data_source.update_issue_status(issue_id, status, message)
                            except:
                                pass
                            results.append({
                                "issue_id": issue_id,
                                "record_id": record_id,
                                "status": "success",
                                "result": result,
                                "message": message
                            })
                            handled = True
                            break
                        elif exec_result.get('sync_errors'):
                            failed += 1
                            status = "Failed"
                            err = exec_result.get('sync_errors')
                            message = f"❌ Execution errors: {err}"
                            if activity_callback:
                                activity_callback({
                                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                                    "task_id": issue_id,
                                    "agent": "ErrorHandler",
                                    "status": "error",
                                    "message": message,
                                    "error": err
                                })
                            try:
                                self.data_source.update_issue_status(issue_id, status, message)
                            except:
                                pass
                            results.append({
                                "issue_id": issue_id,
                                "record_id": record_id,
                                "status": "failed",
                                "error": err,
                                "message": message
                            })
                            handled = True
                            break
                        elif sync_status == 'conflicts_detected':
                            # Use AI to analyze detected conflicts and attach recommendations
                            try:
                                conflicts = sync_engine.get_field_conflicts()
                                if conflicts:
                                    # Run AI conflict analysis (async)
                                    ai_recs = await analyze_conflicts_with_ai(conflicts)
                                    # Attach AI recommendations to each conflict entry
                                    for c in ai_recs:
                                        # merge back any ai fields already present
                                        # ensure minimal representation in result
                                        pass
                                    # Update status/message
                                    failed += 1
                                    status = "Conflicts"
                                    message = f"⚠️ Field conflicts detected ({len(conflicts)}). AI recommendations attached." 
                                    if activity_callback:
                                        activity_callback({
                                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                                            "task_id": issue_id,
                                            "agent": "ConflictResolver",
                                            "status": "warning",
                                            "message": message,
                                            "details": {"conflicts_count": len(conflicts)}
                                        })
                                    try:
                                        self.data_source.update_issue_status(issue_id, status, message)
                                    except:
                                        pass
                                    results.append({
                                        "issue_id": issue_id,
                                        "record_id": record_id,
                                        "status": "conflict",
                                        "conflicts": ai_recs,
                                        "message": message
                                    })
                                    handled = True
                                    break
                            except Exception as e:
                                logger.error(f"Error analyzing conflicts with AI for {issue_id}: {e}")
                                # fallthrough to generic handling
                    if handled:
                        continue

                # Fallback: inspect success flag or error
                if isinstance(result, dict) and result.get('success'):
                    successful += 1
                    status = "Completed"
                    message = "✅ Success"
                    try:
                        self.data_source.update_issue_status(issue_id, status, message)
                    except:
                        pass
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "status": "success",
                        "result": result,
                        "message": message
                    })
                    # Update progress with latest stats
                    if progress_callback:
                        try:
                            progress_callback(i + 1, total, issue, {
                                "successful": successful,
                                "failed": failed,
                                "skipped": skipped
                            })
                        except TypeError:
                            progress_callback(i + 1, total, issue)
                else:
                    failed += 1
                    status = "Failed"
                    error_msg = (result.get('error') if isinstance(result, dict) else None) or 'Unknown error'
                    message = f"❌ Failed: {error_msg}"
                    if activity_callback:
                        activity_callback({
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "task_id": issue_id,
                            "agent": "ErrorHandler",
                            "status": "error",
                            "message": f"❌ Task failed",
                            "error": error_msg
                        })
                    try:
                        self.data_source.update_issue_status(issue_id, status, message)
                    except:
                        pass
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "status": "failed",
                        "error": error_msg,
                        "message": message
                    })
                    # Update progress with latest stats
                    if progress_callback:
                        try:
                            progress_callback(i + 1, total, issue, {
                                "successful": successful,
                                "failed": failed,
                                "skipped": skipped
                            })
                        except TypeError:
                            progress_callback(i + 1, total, issue)
                
            except Exception as e:
                failed += 1
                error_msg = str(e)
                logger.error(f"❌ Error processing {issue.get('issue_id')}: {error_msg}")

                results.append({
                    "issue_id": issue.get('issue_id', 'unknown'),
                    "record_id": issue.get('record_id', 'unknown'),
                    "status": "error",
                    "error": error_msg,
                    "message": f"❌ Exception: {error_msg}"
                })

                # Try to update status
                try:
                    self.data_source.update_issue_status(
                        issue.get('issue_id', ''),
                        "Error",
                        error_msg
                    )
                except:
                    pass
            finally:
                # Always emit live stats after each issue so UI metrics update in real time
                if progress_callback:
                    try:
                        progress_callback(i + 1, total, issue, {
                            "successful": successful,
                            "failed": failed,
                            "skipped": skipped
                        })
                    except TypeError:
                        try:
                            progress_callback(i + 1, total, issue)
                        except Exception:
                            pass
                # Note: temporary debug logging removed in cleanup; live stats still emitted
        
        summary = {
            "total": total,
            "successful": successful,
            "failed": failed,
            "skipped": skipped,
            "results": results
        }

        # Compute unique-task level summary (deduplicate by issue_id)
        # Build a map of unique tasks. Use the LAST result for each issue_id so
        # the representative status matches what the detailed results show.
        unique_map = {}
        for r in results:
            iid = r.get('issue_id')
            if not iid:
                continue
            # Overwrite so the last occurrence is the representative
            unique_map[iid] = r

        unique_total = len(unique_map)
        unique_successful = sum(1 for v in unique_map.values() if v.get('status') == 'success')
        unique_failed = sum(1 for v in unique_map.values() if v.get('status') in ('failed', 'error'))
        unique_skipped = sum(1 for v in unique_map.values() if v.get('status') in ('preview', 'skipped'))

        # Preserve the original per-record (expanded) counts for auditing
        summary.update({
            "expanded_total": summary["total"],
            "expanded_successful": summary["successful"],
            "expanded_failed": summary["failed"],
            "expanded_skipped": summary["skipped"],
            "unique_total": unique_total,
            "unique_successful": unique_successful,
            "unique_failed": unique_failed,
            "unique_skipped": unique_skipped
        })

        # Update main summary fields to use deduplicated (unique) counts so
        # UI displays task-level numbers rather than expanded record-level counts.
        summary["total"] = unique_total
        summary["successful"] = unique_successful
        summary["failed"] = unique_failed
        summary["skipped"] = unique_skipped
        
        logger.info(f"\n🎉 Batch processing complete!")
        logger.info(f"   Total: {total} | ✅ Success: {successful} | ❌ Failed: {failed} | ⏭️ Skipped: {skipped}")
        
        return summary
    
    def _issue_to_command(self, issue: Dict) -> str:
        """
        Convert issue dictionary to natural language command.
        
        Args:
            issue: Issue dictionary from CSV
            
        Returns:
            Natural language command string
        """
        record_id = issue['record_id']
        description = issue.get('description', '')
        source_db = issue.get('source_db', '').lower()
        targeted_db = issue.get('targeted_db', '').lower()
        
        # Build natural language command
        # Example: "Age value missing for Person ID 1001 sync from sql"
        # Already has good format from CSV description
        
        # Enhance with source/target info if not already in description
        command = description
        
        if source_db and 'from' not in description.lower():
            if 'sql' in source_db:
                command += " from SQL"
            elif 'cosmos' in source_db:
                command += " from Cosmos"
        
        if targeted_db and 'to' not in description.lower():
            if 'cosmos' in targeted_db:
                command += " to Cosmos"
            elif 'sql' in targeted_db:
                command += " to SQL"
        
        return command
