"""Sync History tab component."""

import streamlit as st
import pandas as pd


def render_history_tab():
    """Render the Sync History tab."""
    st.header("📜 Synchronization History")
    
    if not st.session_state.sync_history:
        st.info("No sync operations recorded yet. Execute a sync to see history here.")
    else:
        # Convert to DataFrame for better display
        history_data = []
        for i, sync in enumerate(reversed(st.session_state.sync_history), 1):
            status = sync['status']
            if status == 'success':
                status_display = '✅ Success'
            elif status == 'failed':
                status_display = '❌ Failed'
            elif status == 'already_synchronized':
                status_display = 'ℹ️ Already Synced'
            else:
                status_display = '⚪ No Sync'
            
            history_data.append({
                '#': i,
                'Timestamp': sync['timestamp'].strftime('%Y-%m-%d %H:%M:%S'),
                'Source': sync.get('source', 'Manual Sync'),
                'Status': status_display,
                'Cosmos Updates': sync['cosmos_updates'],
                'SQL Updates': sync['sql_updates'],
                'Total Changes': sync['cosmos_updates'] + sync['sql_updates']
            })
        
        df = pd.DataFrame(history_data)
        st.dataframe(df, use_container_width=True, hide_index=True)
        
        # Detailed view
        st.markdown("---")
        st.subheader("🔍 Detailed Sync Records")
        
        for i, sync in enumerate(reversed(st.session_state.sync_history)):
            source_label = sync.get('source', 'Manual Sync')
            with st.expander(f"Sync #{i+1} - {sync['timestamp'].strftime('%Y-%m-%d %H:%M:%S')} ({source_label})"):
                col1, col2, col3, col4 = st.columns(4)
                with col1:
                    st.metric("Source", source_label)
                with col2:
                    st.metric("Status", sync['status'].upper())
                with col3:
                    st.metric("Cosmos Updates", sync['cosmos_updates'])
                with col4:
                    st.metric("SQL Updates", sync['sql_updates'])
                
                if sync['details']:
                    st.markdown("**Changes Made:**")
                    for detail in sync['details']:
                        st.json(detail)
                
                if sync['errors']:
                    st.markdown("**Errors:**")
                    for error in sync['errors']:
                        st.error(error)
        
        # Clear history button
        if st.button("🗑️ Clear History", type="secondary"):
            st.session_state.sync_history = []
            st.rerun()
