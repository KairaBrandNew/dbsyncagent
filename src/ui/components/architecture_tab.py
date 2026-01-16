"""About & Architecture tab component."""

import streamlit as st


def render_architecture_tab():
    """Render the About & Architecture tab."""
    st.header("📚 About & Architecture")
    
    # Introduction
    st.markdown("""
    ## 🔄 AI-Powered Database Synchronization Tool
    
    This tool uses **multi-agent AI orchestration** to intelligently synchronize data between 
    **Azure Cosmos DB** and **SQL Server** using natural language commands.
    """)
    
    st.markdown("---")
    
    # Architecture Overview
    st.subheader("🏗️ System Architecture")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.markdown("""
        ### Multi-Agent Orchestration Pipeline
        
        The system employs **5 specialized AI agents** working in sequence, each with a distinct responsibility:
        
        ```
        User Input (Natural Language)
                ↓
        ┌───────────────────────────────┐
        │  🔍 Analyzer Agent            │  ← Analyzes issue & identifies actions
        └───────────────────────────────┘
                ↓
        ┌───────────────────────────────┐
        │  🔄 DBSync Agent              │  ← Plans data retrieval strategy
        └───────────────────────────────┘
                ↓
        ┌───────────────────────────────┐
        │  ⚡ Optimizer Agent            │  ← Generates optimized queries
        └───────────────────────────────┘
                ↓
        ┌───────────────────────────────┐
        │  ✅ Reviewer Agent             │  ← Validates query safety
        └───────────────────────────────┘
                ↓
        ┌───────────────────────────────┐
        │  🚀 Python Executor            │  ← Executes approved queries
        └───────────────────────────────┘
                ↓
        Database Synchronization Complete ✅
        ```
        """)
    
    with col2:
        st.info("""
        **Key Benefits:**
        
        ✅ Natural language interface
        
        ✅ Multi-layer validation
        
        ✅ Transparent workflow
        
        ✅ Safe query execution
        
        ✅ Audit trail
        """)
    
    st.markdown("---")
    
    # Detailed Agent Roles
    st.subheader("🤖 Agent Roles & Responsibilities")
    
    agents_info = [
        {
            "icon": "🔍",
            "name": "Analyzer Agent",
            "role": "Issue Triage Specialist",
            "responsibilities": [
                "Parses natural language input from users",
                "Identifies the type of sync issue (missing data, NULL values, inconsistencies)",
                "Determines which databases are involved (Cosmos, SQL, or both)",
                "Creates a structured analysis for downstream agents"
            ],
            "output": "Detailed issue analysis with actionable steps",
            "db_access": "❌ No - Only analyzes text"
        },
        {
            "icon": "🔄",
            "name": "DBSync Agent",
            "role": "Data Requirements Planner",
            "responsibilities": [
                "Plans which databases need to be queried",
                "Identifies specific data that needs to be retrieved",
                "Emits query markers (COSMOS_QUERY:/SQL_QUERY: hints)",
                "Provides guidance to the Optimizer Agent"
            ],
            "output": "Data retrieval strategy with query hints",
            "db_access": "❌ No - Only generates hints"
        },
        {
            "icon": "⚡",
            "name": "Optimizer Agent",
            "role": "Query Generation Expert",
            "responsibilities": [
                "Takes DBSync hints and generates actual SQL/Cosmos queries",
                "Optimizes queries for performance and efficiency",
                "Ensures queries are targeted and specific (uses WHERE clauses)",
                "Formats queries according to database syntax"
            ],
            "output": "Executable SQL and Cosmos DB query text",
            "db_access": "❌ No - Only generates query text"
        },
        {
            "icon": "✅",
            "name": "Reviewer Agent",
            "role": "Safety & Validation Guardian",
            "responsibilities": [
                "Reviews all generated queries for dangerous operations",
                "Validates against DROP, DELETE without WHERE, UPDATE without WHERE",
                "Checks for potential data loss scenarios",
                "Provides APPROVED: or REJECT: recommendations"
            ],
            "output": "Approval/rejection decision with reasoning",
            "db_access": "❌ No - Only reviews query text"
        },
        {
            "icon": "🚀",
            "name": "Python Executor",
            "role": "Database Synchronization Specialist",
            "responsibilities": [
                "Executes only APPROVED queries on databases",
                "Retrieves data from Cosmos DB and SQL Server",
                "Compares retrieved data and identifies differences",
                "Performs intelligent synchronization operations",
                "Generates detailed sync summary with metrics"
            ],
            "output": "Sync summary with update counts and change details",
            "db_access": "✅ Yes - Has database credentials (enforces approvals)"
        }
    ]
    
    for agent in agents_info:
        with st.expander(f"{agent['icon']} **{agent['name']}** - {agent['role']}", expanded=False):
            st.markdown(f"**Primary Role:** {agent['role']}")
            st.markdown("**Responsibilities:**")
            for resp in agent['responsibilities']:
                st.markdown(f"- {resp}")
            st.markdown(f"**Output:** {agent['output']}")
            st.markdown(f"**Database Access:** {agent['db_access']}")
    
    st.markdown("---")
    
    # Security Architecture
    st.subheader("🔐 Security & Safety Architecture")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        ### Multi-Layer Protection
        
        **1. AI Agents Have NO Database Access**
        - Agents only generate and analyze text
        - Cannot directly execute queries
        - No database credentials available to AI
        
        **2. Reviewer Agent Validation**
        - Reviews all queries before execution
        - Blocks dangerous operations (DROP, DELETE, etc.)
        - Validates query safety and correctness
        
        **3. Python Executor Control**
        - Only approved queries are executed
        - Enforces Reviewer decisions
        - Has exclusive database access
        - Logs all operations
        """)
    
    with col2:
        st.markdown("""
        ### Approval/Rejection Flow
        
        **Who Approves?**
        - ✅ **Reviewer Agent (AI)** generates approval/rejection recommendation
        - ✅ **Python Code** enforces the decision
        
        **Process:**
        ```
        1. Optimizer → Generates query
        2. Reviewer → Analyzes query
        3. Reviewer → Outputs "APPROVED:" or "REJECT:"
        4. Python → Reads recommendation
        5. Python → Executes or blocks query
        ```
        
        **Safety Checks:**
        - ❌ No DROP TABLE/DATABASE
        - ❌ No DELETE without WHERE
        - ❌ No UPDATE without WHERE
        - ✅ Only SELECT and targeted updates
        """)
    
    st.markdown("---")
    
    # Technology Stack
    st.subheader("💻 Technology Stack")
    
    tech_col1, tech_col2, tech_col3 = st.columns(3)
    
    with tech_col1:
        st.markdown("""
        **AI & Agents**
        - Azure OpenAI (GPT-4)
        - Agent Framework SDK
        - Multi-agent orchestration
        - Natural language processing
        """)
    
    with tech_col2:
        st.markdown("""
        **Databases**
        - Azure Cosmos DB (NoSQL)
        - SQL Server (Relational)
        - Cosmos SQL API
        - T-SQL queries
        """)
    
    with tech_col3:
        st.markdown("""
        **UI & Backend**
        - Streamlit (Web UI)
        - Python asyncio
        - Session state management
        - Real-time updates
        """)
    
    st.markdown("---")
    
    # Use Cases
    st.subheader("📋 Common Use Cases")
    
    use_cases_col1, use_cases_col2 = st.columns(2)
    
    with use_cases_col1:
        st.markdown("""
        **Data Synchronization:**
        - Sync missing fields between databases
        - Update NULL values with correct data
        - Ensure data consistency across systems
        - Bi-directional synchronization
        """)
    
    with use_cases_col2:
        st.markdown("""
        **Data Validation:**
        - Compare records across databases
        - Identify data discrepancies
        - Verify sync operations
        - Audit data changes
        """)
    
    st.markdown("---")
    
    # How to Use
    st.subheader("🚀 How to Use This Tool")
    
    st.markdown("""
    ### Option 1: Natural Language Sync (Recommended)
    1. Go to the **💬 Natural Language Sync** tab
    2. Describe your issue in plain English (e.g., "Address is missing in SQL for ID 4, get it from Cosmos")
    3. Click **🔍 Analyze & Sync**
    4. Watch the AI agents work through the pipeline
    5. Review the results and sync summary
    
    ### Option 2: Manual Query & Compare
    1. Go to the **🔍 Manual Query & Compare** tab
    2. Write custom Cosmos DB and SQL queries
    3. Execute queries and view results side-by-side
    4. Click **🔄 Synchronize Databases** to sync manually
    
    ### Option 3: Monitor & Review
    1. Check **📜 Sync History** for all past operations
    2. View **📊 Dashboard** for analytics and success rates
    3. Review detailed sync records and changes
    """)
    
    st.markdown("---")
    
    # Footer Information
    st.info("""
    **💡 Tips for Best Results:**
    - Be specific about record IDs when possible
    - Mention which database has the correct data
    - Use clear, descriptive language
    - Review sync results in the history tab
    """)
    
    st.success("""
    **🎯 Built with Azure OpenAI Multi-Agent Framework**
    
    This tool demonstrates the power of multi-agent AI orchestration for complex database operations,
    combining natural language understanding with safe, validated query execution.
    """)
