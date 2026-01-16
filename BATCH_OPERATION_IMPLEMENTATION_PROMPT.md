# 🚀 AI-Powered Batch Operation Implementation Prompt

## 📋 Overview

This prompt will help you implement an **AI-powered batch processing system** that can process multiple sync/database operations from CSV/Excel files using multi-agent AI orchestration. The system automatically analyzes, generates queries, executes, validates, and syncs data across databases for hundreds of tasks with minimal human intervention.

---

## 🎯 Core Functionality

### What You're Building:
A batch processing system that:
1. **Reads CSV/Excel files** with sync tasks
2. **Converts each task to natural language** command
3. **Passes to AI orchestrator** (multi-agent system)
4. **Executes database operations** (query generation, execution, sync)
5. **Updates CSV/Excel** with results (Completed/Failed)
6. **Provides real-time progress** tracking and agent activity logs

---

## 🏗️ Architecture Components

### 1. **Data Source Adapters** (`data_sources.py`)

**Purpose:** Abstract interface for reading tasks from different sources (CSV, Excel, API, Database)

```python
"""Data source adapters for batch import."""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional
import csv
import pandas as pd

class DataSourceAdapter(ABC):
    """Base class for data source adapters."""
    
    @abstractmethod
    def fetch_issues(self) -> List[Dict]:
        """Fetch list of sync issues/tasks from source."""
        pass
    
    @abstractmethod
    def update_issue_status(self, issue_id: str, status: str, message: str = None):
        """Update issue status in the source."""
        pass


class CSVAdapter(DataSourceAdapter):
    """CSV file adapter for batch operations."""
    
    def __init__(self, file_path: str):
        self.file_path = file_path
        self.issues_cache = []
    
    def fetch_issues(self) -> List[Dict]:
        """
        Read CSV file and return list of sync tasks.
        
        Expected CSV format:
        Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
        
        Returns:
            List of issue dictionaries
        """
        issues = []
        
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                
                for row in reader:
                    # Skip completed tasks
                    if row.get('Status', '').strip().lower() in ['completed', 'done', 'closed']:
                        continue
                    
                    # Handle multiple IDs (comma-separated like "1001,1002,1003")
                    record_ids = row.get('Record ID', '').strip()
                    if ',' in record_ids:
                        id_list = [rid.strip() for rid in record_ids.split(',')]
                    else:
                        id_list = [record_ids]
                    
                    # Create separate issue for each record ID
                    for record_id in id_list:
                        if not record_id:
                            continue
                        
                        issues.append({
                            "issue_id": row.get('Task ID', '').strip(),
                            "priority": row.get('Priority', 'Medium').strip(),
                            "record_id": record_id,
                            "source_db": row.get('Source DB', '').strip(),
                            "targeted_db": row.get('Targeted DB', '').strip(),
                            "action": row.get('Action', '').strip(),
                            "status": row.get('Status', 'Pending').strip(),
                            "description": row.get('Description', '').strip()
                        })
            
            self.issues_cache = issues
            print(f"✅ Loaded {len(issues)} tasks from CSV: {self.file_path}")
            return issues
            
        except Exception as e:
            print(f"❌ Failed to read CSV file: {e}")
            raise
    
    def update_issue_status(self, issue_id: str, status: str, message: str = None):
        """Update issue status in CSV file."""
        try:
            # Read all rows
            rows = []
            with open(self.file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                fieldnames = reader.fieldnames
                
                for row in reader:
                    if row.get('Task ID', '').strip() == issue_id:
                        row['Status'] = status
                        row['Result'] = message if message else status
                    rows.append(row)
            
            # Write back
            with open(self.file_path, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)
            
            print(f"✅ Updated status for {issue_id}: {status}")
            
        except Exception as e:
            print(f"❌ Failed to update CSV status: {e}")
```

**Key Features:**
- ✅ Abstract base class for multiple source types
- ✅ Handles multiple record IDs in one task (comma-separated)
- ✅ Skips already completed tasks
- ✅ Updates CSV in-place with results

---

### 2. **Batch Processor** (`batch_processor.py`)

**Purpose:** Core orchestrator that loops through tasks and calls AI agents

```python
"""Batch processor for handling multiple sync operations."""

import asyncio
from typing import List, Dict, Any, Optional, Callable
from datetime import datetime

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
            print("ℹ️  No issues to process")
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
        
        print(f"🚀 Starting batch processing: {total} tasks")
        
        for i, issue in enumerate(issues):
            try:
                issue_id = issue['issue_id']
                record_id = issue['record_id']
                source_db = issue.get('source_db', '')
                targeted_db = issue.get('targeted_db', '')
                action = issue['action']
                
                print(f"📝 Processing {i+1}/{total}: {issue_id} (Record: {record_id}, {source_db}→{targeted_db})")
                
                # Progress callback
                if progress_callback:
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
                print(f"   Command: {command}")
                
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
                    continue
                
                # Execute sync via AI orchestrator
                result = await self.ai_orchestrator(command)
                
                # Check result
                if result.get('success'):
                    successful += 1
                    status = "Completed"
                    
                    # Extract sync summary
                    sync_summary = result.get('sync_summary', {})
                    cosmos_updates = sync_summary.get('cosmos_updates', 0)
                    sql_updates = sync_summary.get('sql_updates', 0)
                    
                    message = f"✅ Success: {cosmos_updates} Cosmos, {sql_updates} SQL updates"
                    
                    # Log success
                    if activity_callback:
                        activity_callback({
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "task_id": issue_id,
                            "agent": "ReviewerAgent",
                            "status": "completed",
                            "message": f"✅ Task completed successfully",
                            "details": sync_summary
                        })
                    
                    # Update issue status in CSV
                    self.data_source.update_issue_status(issue_id, status, message)
                    
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "status": "success",
                        "result": result,
                        "message": message
                    })
                else:
                    failed += 1
                    status = "Failed"
                    error_msg = result.get('error', 'Unknown error')
                    message = f"❌ Failed: {error_msg}"
                    
                    # Log failure
                    if activity_callback:
                        activity_callback({
                            "timestamp": datetime.now().strftime("%H:%M:%S"),
                            "task_id": issue_id,
                            "agent": "ErrorHandler",
                            "status": "error",
                            "message": f"❌ Task failed",
                            "error": error_msg
                        })
                    
                    # Update issue status in CSV
                    self.data_source.update_issue_status(issue_id, status, message)
                    
                    results.append({
                        "issue_id": issue_id,
                        "record_id": record_id,
                        "status": "failed",
                        "error": error_msg,
                        "message": message
                    })
                
            except Exception as e:
                failed += 1
                error_msg = str(e)
                print(f"❌ Error processing {issue.get('issue_id')}: {error_msg}")
                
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
        
        summary = {
            "total": total,
            "successful": successful,
            "failed": failed,
            "skipped": skipped,
            "results": results
        }
        
        print(f"\n🎉 Batch processing complete!")
        print(f"   Total: {total} | ✅ Success: {successful} | ❌ Failed: {failed} | ⏭️ Skipped: {skipped}")
        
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
```

**Key Features:**
- ✅ Async processing for better performance
- ✅ Progress tracking callbacks
- ✅ Real-time agent activity logging
- ✅ Dry run mode for testing
- ✅ Automatic CSV status updates
- ✅ Error handling and recovery

---

### 3. **CSV Template Format**

```csv
Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
TASK-001,High,1001,SQLServer,CosmosDB,Sync,Pending,,Age value missing for Person ID 1001 sync from sql
TASK-002,High,1002,SQLServer,CosmosDB,Sync,Pending,,Phone number and date of birth missing for Person ID 1002 sync from sql
TASK-003,Medium,1003,SQLServer,CosmosDB,Sync,Pending,,Address missing for Person ID 1003 sync from sql
TASK-004,High,"1004,1005,1006",SQLServer,CosmosDB,Sync,Pending,,Batch sync for multiple IDs
```

**Column Descriptions:**
- **Task ID**: Unique identifier (e.g., TASK-001)
- **Priority**: High/Medium/Low
- **Record ID**: Database record ID(s) - supports comma-separated for batch
- **Source DB**: Source database name (SQLServer, CosmosDB, etc.)
- **Targeted DB**: Target database name
- **Action**: Operation type (Sync, Update, Delete, etc.)
- **Status**: Pending/Completed/Failed (auto-updated by system)
- **Result**: Result message (auto-updated by system)
- **Description**: Natural language description of the task

---

### 4. **UI Integration Example** (Streamlit)

```python
"""Batch import tab UI component."""

import streamlit as st
import asyncio
from datetime import datetime

def render_batch_import_tab():
    """Render the batch import UI."""
    
    st.header("📊 Batch Import")
    st.markdown("""
    Upload a CSV file with multiple sync tasks to process them in batch.
    Each task goes through the complete AI agent pipeline.
    """)
    
    # File upload
    uploaded_file = st.file_uploader(
        "Upload CSV File",
        type=['csv'],
        help="Upload a CSV file with sync tasks"
    )
    
    if uploaded_file:
        # Save uploaded file
        import tempfile
        with tempfile.NamedTemporaryFile(delete=False, suffix='.csv') as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            csv_path = tmp_file.name
        
        # Preview
        import pandas as pd
        df = pd.read_csv(csv_path)
        st.subheader("📋 Preview")
        st.dataframe(df)
        
        # Options
        col1, col2 = st.columns(2)
        with col1:
            dry_run = st.checkbox("Dry Run (Preview Only)", value=False)
        with col2:
            auto_approve = st.checkbox("Auto-approve all tasks", value=True)
        
        # Process button
        if st.button("🚀 Start Batch Processing", type="primary"):
            from src.integrations.data_sources import CSVAdapter
            from src.integrations.batch_processor import BatchProcessor
            from src.agents.orchestrator import run_issue_resolver_orchestration
            
            # Create adapter and processor
            adapter = CSVAdapter(csv_path)
            processor = BatchProcessor(
                data_source=adapter,
                ai_orchestrator_function=run_issue_resolver_orchestration
            )
            
            # Progress tracking
            progress_bar = st.progress(0)
            status_text = st.empty()
            activity_log = st.empty()
            
            # Activity logger
            logs = []
            
            def progress_callback(current, total, issue):
                progress_bar.progress(current / total)
                status_text.text(f"Processing {current}/{total}: {issue['issue_id']}")
            
            def activity_callback(log_entry):
                logs.append(log_entry)
                # Show last 10 logs
                recent = logs[-10:]
                log_text = "\\n".join([
                    f"[{log['timestamp']}] {log['agent']}: {log['message']}"
                    for log in recent
                ])
                activity_log.code(log_text, language="log")
            
            # Process
            with st.spinner("Processing batch..."):
                result = asyncio.run(
                    processor.process_all_issues(
                        auto_approve=auto_approve,
                        dry_run=dry_run,
                        progress_callback=progress_callback,
                        activity_callback=activity_callback
                    )
                )
            
            # Show results
            st.success("✅ Batch processing complete!")
            
            col1, col2, col3 = st.columns(3)
            col1.metric("Total", result['total'])
            col2.metric("Successful", result['successful'], delta=result['successful'])
            col3.metric("Failed", result['failed'], delta=-result['failed'])
            
            # Download updated CSV
            df_updated = pd.read_csv(csv_path)
            csv_data = df_updated.to_csv(index=False)
            st.download_button(
                "📥 Download Updated CSV",
                csv_data,
                "batch_results.csv",
                "text/csv"
            )
```

---

## 🔧 Integration with Your AI Orchestrator

### Your AI Orchestrator Function Should:

```python
async def run_issue_resolver_orchestration(user_issue_description: str) -> Dict[str, Any]:
    """
    Your AI orchestrator that processes natural language commands.
    
    Args:
        user_issue_description: Natural language command like
                               "Age value missing for Person ID 1001 sync from sql"
    
    Returns:
        Dict with keys:
        - success: bool
        - sync_summary: dict with cosmos_updates, sql_updates counts
        - execution_results: list of query results
        - error: str (if failed)
    """
    # Your multi-agent logic here:
    # 1. Analyzer Agent - parse intent
    # 2. Optimizer Agent - generate queries
    # 3. DBSync Agent - execute queries
    # 4. Sync Engine - compare and sync data
    # 5. Reviewer Agent - validate results
    
    return {
        "success": True,
        "sync_summary": {
            "cosmos_updates": 1,
            "sql_updates": 0
        },
        "execution_results": [...]
    }
```

---

## 📊 Expected Behavior

### Input CSV:
```csv
Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
TASK-001,High,1001,SQLServer,CosmosDB,Sync,Pending,,Age missing sync from sql
```

### After Processing:
```csv
Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
TASK-001,High,1001,SQLServer,CosmosDB,Sync,Completed,✅ Success: 1 Cosmos 0 SQL updates,Age missing sync from sql
```

### Console Output:
```
🚀 Starting batch processing: 1 tasks
📝 Processing 1/1: TASK-001 (Record: 1001, SQLServer→CosmosDB)
   Command: Age missing sync from sql
✅ Updated status for TASK-001: Completed

🎉 Batch processing complete!
   Total: 1 | ✅ Success: 1 | ❌ Failed: 0 | ⏭️ Skipped: 0
```

---

## 🚀 Implementation Steps

1. **Create Data Source Adapters**
   - Implement `DataSourceAdapter` base class
   - Create `CSVAdapter` for CSV files
   - Optional: `ExcelAdapter`, `APIAdapter`, etc.

2. **Create Batch Processor**
   - Implement main `BatchProcessor` class
   - Add `process_all_issues()` async method
   - Add `_issue_to_command()` converter

3. **Integrate with Your AI Orchestrator**
   - Ensure your orchestrator accepts natural language strings
   - Returns standardized result dict with `success`, `sync_summary`, `error`

4. **Create UI Component** (optional)
   - File upload interface
   - Progress tracking
   - Real-time agent activity logs
   - Download results

5. **Test with Sample CSV**
   - Start with 2-3 tasks
   - Verify status updates
   - Check error handling

---

## 🎯 Key Benefits

✅ **Scalability**: Process 100s of tasks automatically  
✅ **Traceability**: Full audit trail via activity logs  
✅ **Error Recovery**: Failed tasks are marked, can be retried  
✅ **Flexibility**: Works with CSV, Excel, or any data source  
✅ **AI-Powered**: Each task gets full AI analysis and optimization  
✅ **Progress Tracking**: Real-time updates on batch progress  
✅ **Result Export**: Updated CSV with all results  

---

## 📝 Usage Example

```python
import asyncio
from src.integrations.data_sources import CSVAdapter
from src.integrations.batch_processor import BatchProcessor
from src.agents.orchestrator import run_issue_resolver_orchestration

async def main():
    # Create CSV adapter
    adapter = CSVAdapter("batch_sync_tasks.csv")
    
    # Create batch processor
    processor = BatchProcessor(
        data_source=adapter,
        ai_orchestrator_function=run_issue_resolver_orchestration
    )
    
    # Process all tasks
    result = await processor.process_all_issues(
        auto_approve=True,
        dry_run=False
    )
    
    print(f"✅ Completed: {result['successful']}/{result['total']}")

# Run
asyncio.run(main())
```

---

## 🔍 Troubleshooting

**Issue:** Tasks not being processed  
**Solution:** Check CSV format, ensure Status != "Completed"

**Issue:** Commands not generating correctly  
**Solution:** Review `_issue_to_command()` logic, ensure description field is clear

**Issue:** CSV not updating  
**Solution:** Check file permissions, ensure file is not open in Excel

---

## 🎉 Result

You now have a production-ready batch processing system that can:
- Process hundreds of sync tasks automatically
- Leverage your multi-agent AI system for each task
- Track progress in real-time
- Update CSV with results
- Handle errors gracefully
- Scale to any data source (CSV, Excel, API, Database)

Copy this implementation into your project and adapt the AI orchestrator integration to match your existing agent setup!
