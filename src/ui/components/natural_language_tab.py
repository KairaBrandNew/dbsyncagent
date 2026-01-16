"""Natural Language Sync tab component."""

import streamlit as st
import asyncio
from datetime import datetime

from src.agents.orchestrator import run_issue_resolver_orchestration, analyze_conflicts_with_ai
from src.utils.logger import logger


def run_async(coro):
    """Run an async function in the event loop."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


def render_natural_language_tab(run_async_func):
    """Render the Natural Language Sync tab."""
    st.header("💬 AI-Powered Database Synchronization")
    
    st.markdown("""
    Describe your database issue in **natural language**, and our AI agents will:
    - 🔍 Analyze the problem
    - 📊 Query the databases
    - ⚡ Generate optimized sync queries
    - ✅ Validate for safety
    - 🚀 Execute synchronization
    """)
    
    # AI Agent Pipeline Info
    with st.expander("🤖 How It Works: 5-Agent Pipeline", expanded=False):
        st.markdown("""
        Your request goes through **5 intelligent AI agents** working together:
        
        **1. 🔍 Analyzer Agent** - *Issue Triage Specialist*
        - Analyzes your natural language description
        - Identifies the sync problem and required actions
        - Determines which databases are involved
        - **Output:** Structured analysis of the issue
        
        **2. 🔄 DBSync Agent** - *Data Requirements Planner*
        - Plans which databases need to be queried
        - Identifies what data needs to be retrieved
        - Emits query markers (COSMOS_QUERY/SQL_QUERY hints)
        - **Output:** Data retrieval strategy
        
        **3. ⚡ Optimizer Agent** - *Query Generation Expert*
        - Takes DBSync hints and generates actual queries
        - Optimizes SQL and Cosmos queries for performance
        - Ensures queries are efficient and targeted
        - **Output:** Executable database queries
        
        **4. ✅ Reviewer Agent** - *Safety & Validation Guardian*
        - Reviews all generated queries for safety
        - Validates against dangerous operations (DROP, DELETE without WHERE, etc.)
        - Approves or rejects queries
        - **Output:** Approval status and safety report
        
        **5. 🚀 Sync Executor** - *Database Synchronization Specialist*
        - Executes approved queries on both databases
        - Compares retrieved data
        - Performs intelligent synchronization
        - **Output:** Sync summary with updates and changes
        
        ---
        
        **Why Multiple Agents?**
        - ✅ **Separation of Concerns:** Each agent has a specific expertise
        - ✅ **Safety:** Multiple validation layers prevent errors
        - ✅ **Transparency:** You see exactly what each agent does
        - ✅ **Flexibility:** Agents can be improved independently
        """)
    
    # Example templates
    with st.expander("📝 See example templates"):
        st.markdown("""
        **Sync Examples:**
        - `Name is missing in Cosmos DB for ID 4, get it from SQL and update`
        - `Address field is NULL in SQL for ID 3, sync from Cosmos`
        - `Check data consistency for ID 5 in both databases`
        - `Sync all fields from SQL to Cosmos for ID 10`
        
        **Or just chat with me:**
        - `Hi, how are you?`
        - `What can you do?`
        - `Help me understand this tool`
        - `Tell me about yourself`
        """)
    
    # Input area
    issue_description = st.text_area(
        "Issue Description (or just chat!):",
        placeholder="Example: Address is missing in SQL for ID 4, get the value from Cosmos DB and update SQL...\nOr try: Hi, how are you?",
        height=120,
        key="issue_text"
    )
    
    col1, col2 = st.columns([3, 1])
    with col1:
        analyze_button = st.button("🔍 Analyze & Sync", type="primary", use_container_width=True)
    with col2:
        clear_button = st.button("🗑️ Clear", use_container_width=True)
    
    if clear_button:
        st.session_state.issue_text = ""
        st.session_state.ai_orchestration_result = None
        st.rerun()
    
    if analyze_button and issue_description:
        st.markdown("---")
        
        # First, analyze the intent using AI
        with st.spinner("🤖 AI is analyzing your request..."):
            try:
                intent_prompt = f"""Analyze this user input and determine if it's a conversational greeting/question or a database sync request.

User input: "{issue_description}"

Respond with ONLY ONE WORD:
- "CONVERSATIONAL" if it's a greeting, question about capabilities, help request, or casual chat
- "SYNC" if it's a database synchronization request, data issue, or technical query

Response:"""
                
                intent_result = run_async(run_issue_resolver_orchestration(intent_prompt))
                
                intent_text = ""
                if intent_result.get("analysis"):
                    intent_text = intent_result["analysis"].strip().upper()
                elif intent_result.get("summary"):
                    intent_text = intent_result["summary"].strip().upper()
                
                is_conversational = "CONVERSATIONAL" in intent_text
                
                # Cache the intent result in session state to avoid duplicate orchestration
                st.session_state['last_intent_result'] = intent_result
                st.session_state['last_intent_query'] = issue_description
                
            except Exception as e:
                logger.error(f"Intent detection failed: {e}")
                is_conversational = False
        
        if is_conversational:
            # Handle conversational response
            _handle_conversational_input(issue_description)
        else:
            # Handle sync workflow - pass intent_result to avoid re-running orchestration
            _handle_sync_workflow(issue_description, cached_result=st.session_state.get('last_intent_result'))
    
    # Display AI orchestration results (outside button block)
    if st.session_state.ai_orchestration_result:
        _display_orchestration_results()


def _handle_conversational_input(user_input):
    """Handle conversational AI responses."""
    st.markdown("---")
    
    with st.spinner("🤖 AI Agent is thinking..."):
        try:
            conversational_prompt = f"""You are a friendly AI assistant for a database synchronization tool. 
The user said: "{user_input}"

Respond naturally and helpfully. Introduce yourself as an AI-powered database sync assistant that helps synchronize 
data between Cosmos DB and SQL Server. Explain what you can do in a friendly, conversational way.

Keep your response warm, professional, and informative. Include examples of how users can interact with you for 
database sync tasks."""
            
            result = run_async(run_issue_resolver_orchestration(conversational_prompt))
            
            if result.get("analysis"):
                st.success("🤖 AI Assistant:")
                st.info(result["analysis"])
            elif result.get("summary"):
                st.success("🤖 AI Assistant:")
                st.info(result["summary"])
            else:
                _show_default_greeting()
            
            with st.expander("💡 Quick Tips for Using This Tool"):
                st.markdown("""
                **For Database Sync Tasks:**
                - Describe the issue in natural language
                - Mention specific record IDs when possible
                - Specify which database has the correct data
                
                **Example Queries:**
                - "Sync customer name from SQL to Cosmos for ID 5"
                - "Address is NULL in SQL for ID 3, get it from Cosmos"
                - "Compare data for ID 10 in both databases"
                """)
                        
        except Exception as e:
            logger.error(f"Conversational response error: {e}")
            st.error(f"Error getting AI response: {str(e)}")
            _show_default_greeting()


def _show_default_greeting():
    """Show default greeting message."""
    st.success("👋 Hey there! I'm doing great, thanks for asking!")
    st.info("""
### 🤖 I'm your AI-Powered Database Sync Assistant!

I'm here to help you intelligently synchronize data between **Cosmos DB** and **SQL Server**.

**What I can do for you:**
- 🔍 **Analyze** database sync issues using natural language
- 📊 **Compare** data differences between Cosmos DB and SQL Server
- ⚡ **Generate** optimized sync queries automatically
- ✅ **Review** sync operations for safety before execution
- 🚀 **Execute** intelligent, multi-agent database synchronization

**How to use me:**
Just describe your issue in plain English! For example:
- "Address is missing in SQL for ID 4, get it from Cosmos"
- "Customer email differs between databases for ID 10"
- "Name field is NULL in Cosmos for ID 5, sync from SQL"

Or use the **Manual Query & Compare** tab to run custom queries and compare data manually.

**I'm ready to help solve your database sync challenges!** 😊

Just describe what you need synced or what issue you're facing.
""")


def _handle_sync_workflow(issue_description, cached_result=None):
    """Handle the AI sync workflow with agent pipeline."""
    st.markdown("---")
    st.subheader("⏳ AI Agent Orchestration Pipeline")
    
    # Create agent status indicators
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        analyzer_status = st.empty()
        analyzer_status.info("🔍 Analyzer")
        st.caption("Issue Triage")
    with col2:
        dbsync_status = st.empty()
        dbsync_status.info("🔄 DBSync")
        st.caption("Query Planning")
    with col3:
        optimizer_status = st.empty()
        optimizer_status.info("⚡ Optimizer")
        st.caption("Query Generation")
    with col4:
        reviewer_status = st.empty()
        reviewer_status.info("✅ Reviewer")
        st.caption("Safety Check")
    with col5:
        executor_status = st.empty()
        executor_status.info("🚀 Execute")
        st.caption("Sync Data")
    
    progress_bar = st.progress(0)
    
    try:
        # Step 1: Analyzing
        analyzer_status.warning("🔍 Analyzing...")
        progress_bar.progress(15)
        
        # Use cached result if available (from intent detection) to avoid duplicate orchestration
        if cached_result and st.session_state.get('last_intent_query') == issue_description:
            print("📦 Using cached orchestration result from intent detection")
            result = cached_result
        else:
            print("🔄 Running fresh orchestration (no cache available)")
            result = run_async(run_issue_resolver_orchestration(issue_description))
        
        # Step 2: DBSync/Optimizer
        analyzer_status.success("🔍 ✓ Analyzer Agent")
        dbsync_status.warning("🔄 Processing...")
        optimizer_status.warning("⚡ Generating...")
        progress_bar.progress(40)
        
        # Step 3: Review
        dbsync_status.success("🔄 ✓ DBSync Agent")
        optimizer_status.success("⚡ ✓ Optimizer Agent")
        reviewer_status.warning("✅ Reviewing...")
        progress_bar.progress(70)
        
        # Step 4: Execute
        reviewer_status.success("✅ ✓ Reviewer Agent")
        executor_status.warning("🚀 Executing...")
        progress_bar.progress(90)
        
        # Store result
        st.session_state.ai_orchestration_result = result
        
        # Add to sync history
        _add_to_sync_history(result)
        
        # Complete
        executor_status.success("🚀 ✓ Complete")
        progress_bar.progress(100)
        
        # Check for conflicts and optionally run AI analysis
        conflicts = st.session_state.sync_engine.get_field_conflicts()
        if conflicts:
            st.warning(
                f"⚠️ **{len(conflicts)} field conflict(s) detected!**",
                icon="⚠️"
            )
            
            # Offer automatic AI analysis
            col1, col2 = st.columns(2)
            with col1:
                if st.button("🤖 Analyze Conflicts with AI", type="primary", use_container_width=True, key="natural_lang_tab_ai_analyze"):
                    with st.spinner("🤖 AI is analyzing conflicts..."):
                        try:
                            enhanced_conflicts = run_async(analyze_conflicts_with_ai(conflicts))
                            st.session_state.sync_engine.field_conflicts = enhanced_conflicts
                            st.success(f"✅ AI analyzed {len(conflicts)} conflicts! Go to **🔧 Conflict Resolution** tab to review.")
                        except Exception as e:
                            st.error(f"❌ AI analysis failed: {str(e)}")
            
            with col2:
                st.info("👉 Or go to the **🔧 Conflict Resolution** tab to review manually.")
        
    except Exception as e:
        logger.error(f"Orchestration error: {e}")
        st.error(f"❌ Error during orchestration: {str(e)}")
        st.session_state.ai_orchestration_result = {"error": str(e)}


def _add_to_sync_history(result):
    """Add orchestration result to sync history."""
    if result.get("sync_summary"):
        sync_summary = result["sync_summary"]
        st.session_state.sync_history.append({
            'timestamp': datetime.now(),
            'cosmos_updates': sync_summary.get('cosmos_updates', 0),
            'sql_updates': sync_summary.get('sql_updates', 0),
            'status': 'success' if not sync_summary.get('errors') else 'failed',
            'details': sync_summary.get('details', []),
            'errors': sync_summary.get('errors', []),
            'source': 'AI Orchestration'
        })
    elif result.get("execution_results"):
        for exec_result in result["execution_results"]:
            if "sync_status" in exec_result:
                sync_status = exec_result.get("sync_status")
                st.session_state.sync_history.append({
                    'timestamp': datetime.now(),
                    'cosmos_updates': 0,
                    'sql_updates': 0,
                    'status': 'already_synchronized' if sync_status == 'already_synchronized' else 'no_sync',
                    'details': [],
                    'errors': [],
                    'source': 'AI Orchestration',
                    'note': f'Status: {sync_status}'
                })
                break
            elif "sync_errors" in exec_result:
                st.session_state.sync_history.append({
                    'timestamp': datetime.now(),
                    'cosmos_updates': 0,
                    'sql_updates': 0,
                    'status': 'failed',
                    'details': [],
                    'errors': exec_result.get("sync_errors", []),
                    'source': 'AI Orchestration'
                })
                break


def _display_orchestration_results():
    """Display AI orchestration results."""
    st.markdown("---")
    st.subheader("🤖 AI Agent Results")
    
    result = st.session_state.ai_orchestration_result
    
    if result.get("error"):
        st.error(f"❌ Error: {result['error']}")
    elif result.get("success"):
        st.success("✅ AI orchestration completed successfully!")
        
        # Agent outputs in expandable sections
        agent_col1, agent_col2 = st.columns(2)
        
        with agent_col1:
            _show_analyzer_output(result)
            _show_optimizer_output(result)
        
        with agent_col2:
            _show_reviewer_output(result)
            _show_sync_output(result)
        
        st.markdown("---")
        
        # Full execution results
        if result.get("execution_results"):
            with st.expander("⚙️ **Execution Results** - Database Query Outputs"):
                for exec_result in result["execution_results"]:
                    st.json(exec_result)
        
        # Rejected queries
        if result.get("rejected_reasons"):
            with st.expander("⚠️ Rejected Queries"):
                for reason in result["rejected_reasons"]:
                    st.warning(reason)
        
        # Sync details
        if result.get("sync_summary"):
            sync_summary = result["sync_summary"]
            
            if sync_summary.get("details"):
                with st.expander("📋 **Sync Details** - Field-level Changes"):
                    for detail in sync_summary["details"]:
                        st.json(detail)
            
            if sync_summary.get("errors"):
                with st.expander("❌ Sync Errors"):
                    for error in sync_summary["errors"]:
                        st.error(error)
        
        # Full summary
        if result.get("summary"):
            with st.expander("📄 Complete Orchestration Log"):
                st.text(result["summary"])
        
        # Clear button
        if st.button("🗑️ Clear AI Results"):
            st.session_state.ai_orchestration_result = None
            st.rerun()


def _show_analyzer_output(result):
    """Show Analyzer agent output."""
    if result.get("analysis"):
        with st.expander("🔍 **Analyzer Agent** - Issue Triage", expanded=True):
            st.markdown("**Role:** Analyzes the issue and identifies required actions")
            st.markdown("---")
            st.markdown(result["analysis"])


def _show_optimizer_output(result):
    """Show Optimizer agent output."""
    if result.get("execution_results"):
        queries = []
        for exec_result in result["execution_results"]:
            if "cosmos_query" in exec_result:
                queries.append(("Cosmos", exec_result["cosmos_query"]))
            elif "sql_query" in exec_result:
                queries.append(("SQL", exec_result["sql_query"]))
        
        if queries:
            with st.expander("⚡ **Optimizer Agent** - Query Generation", expanded=True):
                st.markdown("**Role:** Generates optimized database queries")
                st.markdown("---")
                for db_type, query in queries:
                    st.code(query, language="sql")
                    st.caption(f"Target: {db_type} Database")


def _show_reviewer_output(result):
    """Show Reviewer agent output."""
    if result.get("rejected_reasons"):
        with st.expander("✅ **Reviewer Agent** - Safety Check", expanded=False):
            st.markdown("**Role:** Validates queries for safety and correctness")
            st.markdown("---")
            for reason in result["rejected_reasons"]:
                st.warning(f"❌ Rejected: {reason}")
    else:
        with st.expander("✅ **Reviewer Agent** - Safety Check", expanded=True):
            st.markdown("**Role:** Validates queries for safety and correctness")
            st.markdown("---")
            st.success("✓ All queries approved")


def _show_sync_output(result):
    """Show Sync agent output."""
    with st.expander("🔄 **Sync Agent** - Database Synchronization", expanded=True):
        st.markdown("**Role:** Synchronizes data between Cosmos DB and SQL Server")
        st.markdown("---")
        
        # Check for field conflicts
        conflicts = st.session_state.sync_engine.get_field_conflicts()
        if conflicts:
            st.warning(
                f"⚠️ **{len(conflicts)} FIELD CONFLICT(S) DETECTED!**\n\n"
                f"Similar field names found with different values. "
                f"Please go to the **🔧 Conflict Resolution** tab to review and resolve them."
            )
            st.markdown("---")
        
        if result.get("sync_summary"):
            sync_summary = result["sync_summary"]
            
            total_updates = sync_summary.get("cosmos_updates", 0) + sync_summary.get("sql_updates", 0)
            has_errors = bool(sync_summary.get("errors"))
            
            if has_errors:
                st.error("❌ **SYNC FAILED** - Errors occurred during synchronization")
            elif total_updates > 0:
                st.success(f"✅ **SYNC SUCCEEDED** - {total_updates} record(s) synchronized")
            else:
                st.info("ℹ️ **NO SYNC NEEDED** - Data already synchronized")
            
            st.markdown("---")
            
            metric_col1, metric_col2 = st.columns(2)
            with metric_col1:
                st.metric("Cosmos Updates", sync_summary.get("cosmos_updates", 0))
            with metric_col2:
                st.metric("SQL Updates", sync_summary.get("sql_updates", 0))
            
            if sync_summary.get("details"):
                st.markdown("**Sync Operations:**")
                for detail in sync_summary["details"][:5]:
                    action = detail.get("action", "Unknown")
                    record_id = detail.get("id", "N/A")
                    if "SQL->Cosmos" in action:
                        st.info(f"📥 ID {record_id}: {action}")
                    elif "Cosmos->SQL" in action:
                        st.info(f"📤 ID {record_id}: {action}")
                    else:
                        st.info(f"🔄 ID {record_id}: {action}")
            
            if has_errors:
                st.markdown("**Errors:**")
                for error in sync_summary.get("errors", []):
                    st.error(f"⚠️ {error}")
        elif result.get("execution_results"):
            # Check for conflicts_detected status
            for exec_result in result["execution_results"]:
                if exec_result.get("sync_status") == "conflicts_detected":
                    st.warning(f"⚠️ **CONFLICTS DETECTED** - {exec_result.get('message', 'Field name conflicts require resolution')}")
                    break
                elif exec_result.get("sync_status") == "already_synchronized":
                    st.info("ℹ️ **NO SYNC NEEDED** - Data already synchronized")
                    break
        else:
            st.warning("⚠️ **SYNC NOT EXECUTED** - No sync data available")
