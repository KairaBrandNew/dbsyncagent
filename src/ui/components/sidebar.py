"""Sidebar component for database status and configuration."""

import streamlit as st
import asyncio

from config.settings import settings
from src.database.cosmos_client import cosmos_client
from src.database.sql_client import sql_client


def run_async(coro):
    """Run an async function in the event loop."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


def render_sidebar():
    """Render the sidebar with database status and configuration."""
    with st.sidebar:
        st.title("⚙️ Configuration")
        st.markdown("---")
        
        # Check if environment variables are loaded
        env_missing = False
        if not settings.COSMOS_URI or not settings.COSMOS_KEY or not settings.COSMOS_DB:
            st.warning("⚠️ Cosmos DB credentials not configured")
            env_missing = True
        
        if not settings.SQL_SERVER or not settings.SQL_DATABASE:
            st.warning("⚠️ SQL Server credentials not configured")
            env_missing = True
        
        if env_missing:
            st.error("""
            **Missing Environment Variables!**
            
            Please create a `.env` file in the project root with your credentials.
            
            See `.env.template` for the required format.
            """)
            st.markdown("---")
        
        # Database Status Section
        st.subheader("📊 Database Status")
        
        # Test connections button
        if st.button("🔄 Test Connections", use_container_width=True):
            with st.spinner("Testing Cosmos DB..."):
                cosmos_ok = run_async(cosmos_client.test_connection())
                st.session_state.cosmos_connected = cosmos_ok
            
            with st.spinner("Testing SQL Server..."):
                sql_ok = run_async(sql_client.test_connection())
                st.session_state.sql_connected = sql_ok
        
        # Display Cosmos DB status
        if st.session_state.cosmos_connected is True:
            st.markdown(
                '<div class="status-box status-connected">🟢 Cosmos DB: Connected</div>',
                unsafe_allow_html=True
            )
            cosmos_container = cosmos_client.get_container_name()
            if cosmos_container:
                st.caption(f"Container: `{cosmos_container}`")
        elif st.session_state.cosmos_connected is False:
            st.markdown(
                '<div class="status-box status-disconnected">🔴 Cosmos DB: Disconnected</div>',
                unsafe_allow_html=True
            )
        else:
            st.info("Click 'Test Connections' to check status")
        
        # Display SQL Server status
        if st.session_state.sql_connected is True:
            st.markdown(
                '<div class="status-box status-connected">🟢 SQL Server: Connected</div>',
                unsafe_allow_html=True
            )
            sql_table = sql_client.get_table_name()
            if sql_table:
                st.caption(f"Table: `{sql_table}`")
        elif st.session_state.sql_connected is False:
            st.markdown(
                '<div class="status-box status-disconnected">🔴 SQL Server: Disconnected</div>',
                unsafe_allow_html=True
            )
        else:
            st.info("Click 'Test Connections' to check status")
        
        st.markdown("---")
        
        # Sync Preferences
        st.subheader("🎛️ Sync Preferences")
        auto_sync = st.checkbox("Auto-sync on detection", value=True)
        skip_nulls = st.checkbox("Skip NULL values", value=True)
        case_insensitive = st.checkbox("Case-insensitive matching", value=True)
        
        st.markdown("---")
        
        # Statistics
        st.subheader("📈 Statistics")
        total_syncs = len(st.session_state.sync_history)
        successful_syncs = sum(1 for s in st.session_state.sync_history if s.get('status') == 'success')
        
        st.metric("Total Syncs", total_syncs)
        if total_syncs > 0:
            success_rate = (successful_syncs / total_syncs) * 100
            st.metric("Success Rate", f"{success_rate:.1f}%")
