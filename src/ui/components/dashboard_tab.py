"""Dashboard tab component."""

import streamlit as st


def render_dashboard_tab():
    """Render the Dashboard tab."""
    st.header("📊 Sync Operations Dashboard")
    
    if not st.session_state.sync_history:
        st.info("No data available yet. Execute some sync operations to see analytics.")
    else:
        # Summary metrics
        col1, col2, col3, col4, col5 = st.columns(5)
        
        total = len(st.session_state.sync_history)
        successful = sum(1 for s in st.session_state.sync_history if s['status'] == 'success')
        failed = sum(1 for s in st.session_state.sync_history if s['status'] == 'failed')
        already_synced = sum(1 for s in st.session_state.sync_history if s['status'] == 'already_synchronized')
        total_cosmos = sum(s['cosmos_updates'] for s in st.session_state.sync_history)
        total_sql = sum(s['sql_updates'] for s in st.session_state.sync_history)
        
        with col1:
            st.metric("Total Operations", total)
        with col2:
            st.metric("✅ Successful", successful)
        with col3:
            st.metric("❌ Failed", failed)
        with col4:
            st.metric("ℹ️ Already Synced", already_synced)
        with col5:
            success_rate = (successful / total * 100) if total > 0 else 0
            st.metric("Success Rate", f"{success_rate:.1f}%")
        
        # Second row of metrics
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Cosmos Updates", total_cosmos)
        with col2:
            st.metric("SQL Updates", total_sql)
        
        # Recent activity
        st.markdown("---")
        st.subheader("🕐 Recent Activity")
        
        recent_syncs = st.session_state.sync_history[-5:]
        for sync in reversed(recent_syncs):
            status_icon = "✅" if sync['status'] == 'success' else "❌" if sync['status'] == 'failed' else "ℹ️"
            st.markdown(f"""
            **{status_icon} {sync['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}**
            - Cosmos: {sync['cosmos_updates']} updates
            - SQL: {sync['sql_updates']} updates
            """)
