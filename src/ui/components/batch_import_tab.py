"""Batch import tab UI component."""

import streamlit as st
import asyncio
import tempfile
import os
from datetime import datetime
import pandas as pd

from src.integrations.data_sources import CSVAdapter, ExcelAdapter
from src.integrations.batch_processor import BatchProcessor
from src.agents.orchestrator import run_issue_resolver_orchestration
from src.utils.logger import get_logger

logger = get_logger(__name__)


def run_async(coro):
    """Run an async function in the event loop."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


def render_batch_import_tab(run_async_func):
    """Render the batch import UI."""
    
    st.header("📊 Batch Import & Processing")
    
    st.markdown("""
    Upload a **CSV or Excel file** with multiple sync tasks to process them in batch.
    Each task goes through the complete **AI agent pipeline** automatically.
    
    ### 🎯 Features:
    - 📁 **Upload CSV/Excel** files with sync tasks
    - 🤖 **AI-powered processing** for each task
    - 📊 **Real-time progress** tracking
    - 📝 **Activity logs** showing agent execution
    - 💾 **Auto-update** CSV/Excel with results
    - 🔄 **Download results** after completion
    """)
    
    # Template download section
    with st.expander("📝 CSV Template Format", expanded=False):
        st.markdown("""
        Your CSV file should have the following columns:
        
        | Column | Description | Example |
        |--------|-------------|---------|
        | **Task ID** | Unique identifier | TASK-001 |
        | **Priority** | High/Medium/Low | High |
        | **Record ID** | Database ID(s) | 1001 or "1001,1002,1003" |
        | **Source DB** | Source database | SQLServer or CosmosDB |
        | **Targeted DB** | Target database | CosmosDB or SQLServer |
        | **Action** | Operation type | Sync, Update, etc. |
        | **Status** | Current status | Pending (auto-updated) |
        | **Result** | Result message | (auto-updated) |
        | **Description** | Natural language task | "Age missing for ID 1001 sync from sql" |
        
        ### Example CSV Content:
        ```csv
        Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
        TASK-001,High,1001,SQLServer,CosmosDB,Sync,Pending,,Age value missing for Person ID 1001 sync from sql
        TASK-002,High,1002,SQLServer,CosmosDB,Sync,Pending,,Phone number missing for Person ID 1002 sync from sql
        TASK-003,Medium,"1003,1004",SQLServer,CosmosDB,Sync,Pending,,Batch sync for multiple IDs
        ```
        """)
        
        # Sample CSV download
        sample_csv = """Task ID,Priority,Record ID,Source DB,Targeted DB,Action,Status,Result,Description
TASK-001,High,1001,SQLServer,CosmosDB,Sync,Pending,,Age value missing for Person ID 1001 sync from sql
TASK-002,High,1002,SQLServer,CosmosDB,Sync,Pending,,Phone number and date of birth missing for Person ID 1002 sync from sql
TASK-003,Medium,1003,SQLServer,CosmosDB,Sync,Pending,,Address missing for Person ID 1003 sync from sql"""
        
        st.download_button(
            "📥 Download Sample CSV Template",
            sample_csv,
            "batch_sync_template.csv",
            "text/csv",
            help="Download a sample CSV file to use as a template"
        )
    
    st.markdown("---")
    
    # File upload
    uploaded_file = st.file_uploader(
        "📁 Upload CSV or Excel File",
        type=['csv', 'xlsx', 'xls'],
        help="Upload a CSV or Excel file with sync tasks"
    )
    
    if uploaded_file:
        # Determine file type
        file_extension = os.path.splitext(uploaded_file.name)[1].lower()
        
        # Save uploaded file to temp location
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension) as tmp_file:
            tmp_file.write(uploaded_file.getvalue())
            file_path = tmp_file.name
        
        try:
            # Preview file
            st.subheader("📋 File Preview")
            
            if file_extension == '.csv':
                df = pd.read_csv(file_path)
            else:
                df = pd.read_excel(file_path)
            
            # Show statistics
            total_tasks = len(df)
            pending_tasks = len(df[df['Status'].str.lower().isin(['pending', 'new', ''])])
            completed_tasks = len(df[df['Status'].str.lower().isin(['completed', 'done'])])
            
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Tasks", total_tasks)
            col2.metric("Pending", pending_tasks, delta=pending_tasks)
            col3.metric("Completed", completed_tasks)
            
            # Show dataframe
            st.dataframe(df, use_container_width=True)
            
            st.markdown("---")
            
            # Processing options
            st.subheader("⚙️ Processing Options")
            
            col1, col2 = st.columns(2)
            with col1:
                dry_run = st.checkbox(
                    "🔍 Dry Run (Preview Only)",
                    value=False,
                    help="Preview commands without executing them"
                )
            with col2:
                auto_approve = st.checkbox(
                    "✅ Auto-approve all tasks",
                    value=True,
                    help="Automatically approve and execute all tasks"
                )
            
            # Process button
            if st.button("🚀 Start Batch Processing", type="primary", use_container_width=True):
                _process_batch_file(file_path, file_extension, dry_run, auto_approve)
        
        except Exception as e:
            st.error(f"❌ Error reading file: {str(e)}")
            logger.error(f"Error reading uploaded file: {e}")
    else:
        # Show instructions when no file uploaded
        st.info("""
        👆 **Upload a CSV or Excel file** to begin batch processing.
        
        Your file should contain sync tasks with the required columns.
        Download the sample template above to get started!
        """)


def _process_batch_file(file_path: str, file_extension: str, dry_run: bool, auto_approve: bool):
    """Process the uploaded batch file."""
    
    # Create appropriate adapter
    if file_extension == '.csv':
        adapter = CSVAdapter(file_path)
    else:
        adapter = ExcelAdapter(file_path)
    
    # Create batch processor
    processor = BatchProcessor(
        data_source=adapter,
        ai_orchestrator_function=run_issue_resolver_orchestration
    )
    
    # Progress tracking UI
    st.markdown("---")
    st.subheader("📊 Processing Progress")
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    # Metrics
    metrics_col1, metrics_col2, metrics_col3, metrics_col4 = st.columns(4)
    total_metric = metrics_col1.empty()
    success_metric = metrics_col2.empty()
    failed_metric = metrics_col3.empty()
    skipped_metric = metrics_col4.empty()
    
    # Activity log
    st.markdown("### 📝 Agent Activity Log")
    activity_log = st.empty()
    
    # Store logs
    logs = []
    
    def progress_callback(current, total, issue, stats=None):
        """Update progress bar, status and live metrics. Stats is an optional dict: {successful, failed, skipped}."""
        # Safely compute progress ratio
        try:
            ratio = float(current) / float(total) if total else 1.0
        except Exception:
            ratio = 0.0
        progress_bar.progress(min(1.0, ratio))

        # Default status text
        status_msg = f"🔄 Processing task {current}/{total}: {issue.get('issue_id')} (Record ID: {issue.get('record_id')})"

        # If the processor supplies live stats, update metric boxes immediately and include counts in status line
        if isinstance(stats, dict):
            s = stats.get('successful', 0)
            f = stats.get('failed', 0)
            sk = stats.get('skipped', 0)
            try:
                success_metric.metric("✅ Successful", s)
                failed_metric.metric("❌ Failed", f)
                skipped_metric.metric("⏭️ Skipped", sk)
            except Exception:
                pass
            status_msg += f"    | ✅ {s}  ❌ {f}  ⏭️ {sk}"

        status_text.text(status_msg)
    
    def activity_callback(log_entry):
        """Update activity log."""
        logs.append(log_entry)
        
        # Show last 15 logs with color coding
        recent = logs[-15:]
        log_lines = []
        for log in recent:
            timestamp = log['timestamp']
            agent = log['agent']
            message = log['message']
            status = log.get('status', '')
            
            # Color code by status
            if status == 'error':
                log_lines.append(f"[{timestamp}] ❌ {agent}: {message}")
            elif status == 'completed':
                log_lines.append(f"[{timestamp}] ✅ {agent}: {message}")
            elif status == 'started':
                log_lines.append(f"[{timestamp}] 🚀 {agent}: {message}")
            else:
                log_lines.append(f"[{timestamp}] 📋 {agent}: {message}")
        
        log_text = "\n".join(log_lines)
        activity_log.code(log_text, language="log")
    
    # Initialize metrics
    total_metric.metric("Total", 0)
    success_metric.metric("✅ Successful", 0)
    failed_metric.metric("❌ Failed", 0)
    skipped_metric.metric("⏭️ Skipped", 0)
    
    # Process with spinner
    with st.spinner("🤖 Processing batch operations..."):
        try:
            result = run_async(
                processor.process_all_issues(
                    auto_approve=auto_approve,
                    dry_run=dry_run,
                    progress_callback=progress_callback,
                    activity_callback=activity_callback
                )
            )
            
            # Update final metrics
            total_metric.metric("Total", result['total'])
            success_metric.metric("✅ Successful", result['successful'], delta=result['successful'])
            failed_metric.metric("❌ Failed", result['failed'], delta=-result['failed'] if result['failed'] > 0 else 0)
            skipped_metric.metric("⏭️ Skipped", result['skipped'])
            
            # Show completion message
            st.markdown("---")
            if result['failed'] == 0:
                st.success(f"🎉 **Batch processing complete!** All {result['successful']} tasks processed successfully.")
            elif result['successful'] > 0:
                st.warning(f"⚠️ **Batch processing complete with errors.** {result['successful']} succeeded, {result['failed']} failed.")
            else:
                st.error(f"❌ **Batch processing failed.** {result['failed']} tasks failed.")
            
            # Show detailed results
            if result['results']:
                with st.expander("📋 Detailed Results", expanded=False):
                    for res in result['results']:
                        status_icon = "✅" if res['status'] == 'success' else "❌" if res['status'] == 'failed' else "⏭️"
                        st.markdown(f"{status_icon} **{res['issue_id']}** (Record: {res['record_id']}): {res['message']}")
            
            # Download updated file
            st.markdown("---")
            st.subheader("📥 Download Results")
            
            try:
                if file_extension == '.csv':
                    df_updated = pd.read_csv(file_path)
                    csv_data = df_updated.to_csv(index=False)
                    st.download_button(
                        "📥 Download Updated CSV",
                        csv_data,
                        f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                        "text/csv",
                        use_container_width=True
                    )
                else:
                    with open(file_path, 'rb') as f:
                        excel_data = f.read()
                    st.download_button(
                        "📥 Download Updated Excel",
                        excel_data,
                        f"batch_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True
                    )
            except Exception as e:
                st.warning(f"⚠️ Could not prepare download: {str(e)}")
            
        except Exception as e:
            st.error(f"❌ Error during batch processing: {str(e)}")
            logger.error(f"Batch processing error: {e}", exc_info=True)
        
        finally:
            # Clean up temp file
            try:
                os.unlink(file_path)
            except:
                pass
