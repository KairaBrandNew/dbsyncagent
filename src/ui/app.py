"""
AI-Powered Database Synchronization - Streamlit UI
Main application entry point
"""

import streamlit as st
import asyncio
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from src.ui.components import (
    render_sidebar,
    render_natural_language_tab,
    render_manual_query_tab,
    render_history_tab,
    render_dashboard_tab,
    render_architecture_tab,
    render_batch_import_tab
)
from src.ui.components.conflict_resolution_tab import render_conflict_resolution_tab
from src.database.sync_engine import sync_engine  # Use the global instance
from config.constants import APP_TITLE, APP_ICON, PAGE_LAYOUT
from config.settings import settings

# Setup environment variables for dependent libraries
settings.setup_environment()

# Page configuration
st.set_page_config(
    page_title=APP_TITLE,
    page_icon=APP_ICON,
    layout=PAGE_LAYOUT,
    initial_sidebar_state="expanded"
)

# Load custom CSS
css_path = os.path.join(os.path.dirname(__file__), 'styles', 'custom.css')
if os.path.exists(css_path):
    with open(css_path) as f:
        st.markdown(f'<style>{f.read()}</style>', unsafe_allow_html=True)

# Initialize session state
if 'sync_history' not in st.session_state:
    st.session_state.sync_history = []
if 'cosmos_connected' not in st.session_state:
    st.session_state.cosmos_connected = None
if 'sql_connected' not in st.session_state:
    st.session_state.sql_connected = None
if 'last_cosmos_data' not in st.session_state:
    st.session_state.last_cosmos_data = None
if 'last_sql_data' not in st.session_state:
    st.session_state.last_sql_data = None
if 'last_sync_result' not in st.session_state:
    st.session_state.last_sync_result = None
if 'ai_orchestration_result' not in st.session_state:
    st.session_state.ai_orchestration_result = None
if 'sync_engine' not in st.session_state:
    st.session_state.sync_engine = sync_engine  # Use the global instance

# Helper function to run async functions
def run_async(coro):
    """Run an async function in the event loop."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

# Sidebar
render_sidebar()

# Main content area
st.markdown(
    f'<div class="main-header">{APP_ICON} AI-Powered Database Synchronization</div>',
    unsafe_allow_html=True
)

# Create tabs
tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
    "💬 Natural Language Sync",
    "🔍 Manual Query & Compare",
    "📊 Batch Import",
    "🔧 Conflict Resolution",
    "📜 Sync History",
    "📊 Dashboard",
    "📚 About & Architecture"
])

# Render tabs
with tab1:
    render_natural_language_tab(run_async)

with tab2:
    render_manual_query_tab(run_async)

with tab3:
    render_batch_import_tab(run_async)

with tab4:
    render_conflict_resolution_tab(st.session_state.sync_engine)

with tab5:
    render_history_tab()

with tab6:
    render_dashboard_tab()

with tab7:
    render_architecture_tab()

# Footer
st.markdown("---")
st.caption("🤖 Powered by Azure OpenAI Multi-Agent Framework | Built with Streamlit")
