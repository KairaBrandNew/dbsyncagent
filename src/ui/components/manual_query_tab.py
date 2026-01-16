"""Manual Query & Compare tab component."""

import streamlit as st
import asyncio
from datetime import datetime

from src.database.cosmos_client import cosmos_client
from src.database.sql_client import sql_client
from src.database.sync_engine import sync_engine
from src.utils.logger import logger


def run_async(coro):
    """Run an async function in the event loop."""
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)


def render_manual_query_tab(run_async_func):
    """Render the Manual Query & Compare tab."""
    st.header("Direct Database Query & Comparison")
    
    # Query inputs
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("🗄️ Cosmos DB Query")
        cosmos_query = st.text_area(
            "Enter Cosmos SQL API query:",
            value='SELECT * FROM c WHERE c.id = "4"',
            height=100,
            key="cosmos_query"
        )
        execute_cosmos = st.button("▶️ Execute Cosmos Query", use_container_width=True)
    
    with col2:
        st.subheader("📊 SQL Server Query")
        sql_query = st.text_area(
            "Enter T-SQL query:",
            value="SELECT * FROM Person WHERE id = 4",
            height=100,
            key="sql_query"
        )
        execute_sql = st.button("▶️ Execute SQL Query", use_container_width=True)
    
    # Execute queries
    if execute_cosmos:
        with st.spinner("Executing Cosmos query..."):
            try:
                result = cosmos_client.query(cosmos_query)
                st.session_state.last_cosmos_data = result
                st.success(f"✅ Retrieved {len(result)} document(s)")
            except Exception as e:
                logger.error(f"Cosmos query error: {e}")
                st.error(f"❌ Query failed: {str(e)}")
    
    if execute_sql:
        with st.spinner("Executing SQL query..."):
            try:
                result = sql_client.query(sql_query)
                st.session_state.last_sql_data = result
                st.success(f"✅ Retrieved {len(result)} row(s)")
            except Exception as e:
                logger.error(f"SQL query error: {e}")
                st.error(f"❌ Query failed: {str(e)}")
    
    # Display comparison if both results exist
    if st.session_state.last_cosmos_data and st.session_state.last_sql_data:
        st.markdown("---")
        st.subheader("🔍 Data Comparison")
        
        st.info("ℹ️ **Field Normalization Applied:** Field names converted to lowercase, whitespace trimmed, and duplicates removed for cleaner comparison.")
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown('<div class="comparison-header">Cosmos DB Results</div>', unsafe_allow_html=True)
            if st.session_state.last_cosmos_data:
                # Filter out system fields and normalize for cleaner display
                cosmos_display = []
                for doc in st.session_state.last_cosmos_data:
                    # Remove system fields (starting with _)
                    filtered_doc = {k: v for k, v in doc.items() if not k.startswith('_')}
                    # Normalize field names to lowercase for comparison
                    normalized_doc = {}
                    for key, value in filtered_doc.items():
                        # Use lowercase key as canonical
                        canonical_key = key.lower()
                        # Strip whitespace from string values
                        if isinstance(value, str):
                            value = value.strip()
                        # Only add if not already present (prefer first occurrence)
                        if canonical_key not in normalized_doc:
                            normalized_doc[canonical_key] = value
                    cosmos_display.append(normalized_doc)
                st.json(cosmos_display, expanded=True)
        
        with col2:
            st.markdown('<div class="comparison-header">SQL Server Results</div>', unsafe_allow_html=True)
            if st.session_state.last_sql_data:
                # Normalize SQL data similarly
                sql_display = []
                for row in st.session_state.last_sql_data:
                    normalized_row = {}
                    for key, value in row.items():
                        canonical_key = key.lower()
                        # Strip whitespace from string values
                        if isinstance(value, str):
                            value = value.strip()
                        # Only add if not already present
                        if canonical_key not in normalized_row:
                            normalized_row[canonical_key] = value
                    sql_display.append(normalized_row)
                st.json(sql_display, expanded=True)
        
        # Sync button
        st.markdown("---")
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            if st.button("🔄 Synchronize Databases", type="primary", use_container_width=True):
                with st.spinner("Syncing databases..."):
                    try:
                        # Use the shared sync engine from session state
                        sync_engine_instance = st.session_state.sync_engine
                        
                        sync_result = sync_engine_instance.sync(
                            st.session_state.last_cosmos_data,
                            st.session_state.last_sql_data
                        )
                        
                        # Store in session state for display
                        st.session_state.last_sync_result = sync_result
                        
                        # Check for field conflicts
                        conflicts = sync_engine_instance.get_field_conflicts()
                        if conflicts:
                            st.warning(f"⚠️ {len(conflicts)} field conflict(s) detected! Please check the **Conflict Resolution** tab.")
                        
                        # Store in history
                        st.session_state.sync_history.append({
                            'timestamp': datetime.now(),
                            'cosmos_updates': sync_result.get('cosmos_updates', 0),
                            'sql_updates': sync_result.get('sql_updates', 0),
                            'status': 'success' if not sync_result.get('errors') else 'failed',
                            'details': sync_result.get('details', []),
                            'errors': sync_result.get('errors', []),
                            'conflicts': len(conflicts),
                            'source': 'Manual Sync'
                        })
                    except Exception as e:
                        logger.error(f"Sync error: {e}")
                        st.error(f"❌ Sync failed: {str(e)}")
        
        # Display sync results (outside the button block so they persist)
        if st.session_state.last_sync_result:
            st.markdown("---")
            st.subheader("📊 Sync Results")
            
            sync_result = st.session_state.last_sync_result
            
            # Display status
            if sync_result.get('errors'):
                st.error("⚠️ Sync completed with errors")
                for error in sync_result['errors']:
                    st.warning(error)
            else:
                st.success("✅ Sync completed successfully!")
            
            # Show summary metrics
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Cosmos Updates", sync_result.get('cosmos_updates', 0))
            with col2:
                st.metric("SQL Updates", sync_result.get('sql_updates', 0))
            with col3:
                total_changes = sync_result.get('cosmos_updates', 0) + sync_result.get('sql_updates', 0)
                st.metric("Total Changes", total_changes)
            
            # Show details
            if sync_result.get('details'):
                with st.expander("📋 View Sync Details", expanded=True):
                    for detail in sync_result['details']:
                        st.json(detail)
            
            # Clear button
            if st.button("🗑️ Clear Results"):
                st.session_state.last_sync_result = None
                st.rerun()
