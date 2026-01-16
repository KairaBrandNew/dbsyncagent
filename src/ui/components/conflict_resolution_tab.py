"""Conflict resolution tab with AI-powered suggestions."""

import streamlit as st
import asyncio
from typing import Dict, Any
from src.database.sync_engine import SyncEngine
from src.database.cosmos_client import cosmos_client
from src.utils.type_converter import convert_to_json_serializable
from src.agents.orchestrator import analyze_conflicts_with_ai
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


def render_conflict_resolution_tab(sync_engine: SyncEngine):
    """Render the AI-powered conflict resolution interface."""
    st.header("🔧 AI-Powered Field Conflict Resolution")
    
    st.markdown("""
    This tab uses **AI to analyze** field name conflicts and **recommend solutions**.
    The AI considers field similarity, data availability, and best practices to suggest the optimal resolution.
    """)
    
    # Get conflicts from sync engine
    conflicts = sync_engine.get_field_conflicts()
    
    if not conflicts:
        st.info("✅ No field conflicts detected. Run a sync operation to check for conflicts.")
        return
    
    # Check if AI analysis has been run
    needs_ai_analysis = any('ai_recommendation' not in c for c in conflicts)
    
    if needs_ai_analysis:
        st.warning(f"⚠️ Found {len(conflicts)} field conflict(s). Click below to get AI recommendations:")
        
        if st.button("🤖 Analyze Conflicts with AI", type="primary", use_container_width=True, key="conflict_tab_ai_analyze"):
            with st.spinner("🤖 AI is analyzing conflicts..."):
                try:
                    enhanced_conflicts = run_async(analyze_conflicts_with_ai(conflicts))
                    # Update the sync engine's conflicts
                    sync_engine.field_conflicts = enhanced_conflicts
                    st.success("✅ AI analysis complete!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ AI analysis failed: {str(e)}")
                    logger.error(f"AI analysis error: {e}")
        return
    
    # Display conflicts with AI recommendations
    st.success(f"🤖 AI has analyzed {len(conflicts)} conflict(s). Review recommendations below:")
    
    # Display each conflict with AI suggestions
    for idx, conflict in enumerate(conflicts):
        _render_conflict_card(conflict, idx, sync_engine)
    
    # Clear all conflicts button
    st.markdown("---")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("🔄 Re-analyze with AI", use_container_width=True):
            # Clear AI recommendations and re-analyze
            for c in conflicts:
                c.pop('ai_recommendation', None)
                c.pop('ai_confidence', None)
                c.pop('ai_reasoning', None)
            st.rerun()
    
    with col2:
        if st.button("🗑️ Clear All Conflicts", type="secondary", use_container_width=True):
            sync_engine.clear_field_conflicts()
            st.success("Cleared all conflicts from the queue.")
            st.rerun()


def _render_conflict_card(conflict: Dict[str, Any], idx: int, sync_engine: SyncEngine):
    """Render a single conflict card with AI recommendation."""
    
    # Get AI recommendation details
    ai_action = conflict.get('ai_recommendation', 'keep')
    ai_confidence = conflict.get('ai_confidence', 0)
    ai_reasoning = conflict.get('ai_reasoning', 'No AI analysis available')
    
    # Determine confidence color
    if ai_confidence >= 85:
        confidence_color = "🟢"
        confidence_level = "HIGH"
    elif ai_confidence >= 70:
        confidence_color = "🟡"
        confidence_level = "MEDIUM"
    else:
        confidence_color = "🔴"
        confidence_level = "LOW"
    
    with st.expander(
        f"Conflict {idx + 1}: `{conflict['cosmos_field']}` vs `{conflict['sql_field']}` "
        f"(Record ID: {conflict['record_id']}) {confidence_color}",
        expanded=True
    ):
        # Database comparison
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**📘 Cosmos DB**")
            st.code(f"Field: {conflict['cosmos_field']}\nValue: {conflict['cosmos_value']}", language="yaml")
        
        with col2:
            st.markdown("**📗 SQL Server**")
            st.code(f"Field: {conflict['sql_field']}\nValue: {conflict['sql_value']}", language="yaml")
        
        # Similarity and AI confidence
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Field Similarity", f"{conflict['similarity']:.0%}")
        with col2:
            st.metric(
                "AI Confidence", 
                f"{ai_confidence}%",
                delta=confidence_level,
                delta_color="off"
            )
        
        # AI Recommendation section
        st.markdown("---")
        st.markdown("### 🤖 AI Recommendation")
        
        if ai_confidence >= 85:
            st.success(f"**{ai_action.upper()}** - {ai_reasoning}")
        elif ai_confidence >= 70:
            st.warning(f"**{ai_action.upper()}** - {ai_reasoning}")
        else:
            st.info(f"**{ai_action.upper()}** - {ai_reasoning}")
        
        # Action selection with AI pre-selected
        st.markdown("---")
        st.subheader("Choose Resolution Action:")
        
        action_options = [
            "Sync SQL value to Cosmos (copy value)",
            "Delete empty Cosmos field",
            "Rename Cosmos field to match SQL",
            "Keep both fields (no action)"
        ]
        
        # Map AI action to option index
        action_map = {
            'sync': 0,
            'delete': 1,
            'rename': 2,
            'keep': 3
        }
        default_index = action_map.get(ai_action, 3)
        
        action = st.radio(
            "What would you like to do? (AI suggestion pre-selected)",
            options=action_options,
            key=f"action_{idx}",
            index=default_index
        )
        
        # Action explanation
        with st.expander("ℹ️ What do these actions do?"):
            st.markdown("""
            - **Sync**: Copy the SQL value to the Cosmos field (keeps both field names)
            - **Delete**: Remove the empty Cosmos field entirely
            - **Rename**: Change Cosmos field name to match SQL AND copy the value
            - **Keep**: Do nothing (for intentionally different fields)
            """)
        
        # Apply button
        col1, col2 = st.columns([3, 1])
        with col1:
            if st.button(f"✅ Apply Resolution", key=f"apply_{idx}", type="primary", use_container_width=True):
                with st.spinner("Applying resolution..."):
                    result = _apply_conflict_resolution(conflict, action, sync_engine, cosmos_client)
                    
                    if result["success"]:
                        st.success(f"✅ {result['message']}")
                        # Remove this conflict from the list
                        sync_engine.field_conflicts.pop(idx)
                        st.balloons()
                        st.rerun()
                    else:
                        st.error(f"❌ {result['error']}")


def _apply_conflict_resolution(
    conflict: Dict[str, Any],
    action: str,
    sync_engine: SyncEngine,
    cosmos_client
) -> Dict[str, Any]:
    """Apply the user's chosen resolution action."""
    record_id = conflict['record_id']
    cosmos_field = conflict['cosmos_field']
    sql_field = conflict['sql_field']
    sql_value = conflict['sql_value']
    
    # Convert SQL value to JSON-serializable format (handles datetime, Decimal, etc.)
    json_value = convert_to_json_serializable(sql_value)
    
    try:
        if action == "Sync SQL value to Cosmos (copy value)":
            # Get the existing Cosmos document first
            cosmos_data = cosmos_client.query(f"SELECT * FROM c WHERE c.id = '{record_id}'")
            
            if not cosmos_data:
                return {
                    "success": False,
                    "error": f"Could not find record {record_id} in Cosmos"
                }
            
            # Get existing document and update the field
            existing_doc = cosmos_data[0]
            existing_doc[cosmos_field] = json_value
            
            # Upsert the updated document
            cosmos_client.upsert_item(existing_doc)
            
            return {
                "success": True,
                "message": f"Synced '{sql_field}' value to Cosmos field '{cosmos_field}'"
            }
        
        elif action == "Delete empty Cosmos field":
            # Get the existing Cosmos document
            cosmos_data = cosmos_client.query(f"SELECT * FROM c WHERE c.id = '{record_id}'")
            
            if not cosmos_data:
                return {
                    "success": False,
                    "error": f"Could not find record {record_id} in Cosmos"
                }
            
            # Remove the field from the document
            existing_doc = cosmos_data[0]
            if cosmos_field in existing_doc:
                del existing_doc[cosmos_field]
                cosmos_client.upsert_item(existing_doc)
            
            return {
                "success": True,
                "message": f"Deleted Cosmos field '{cosmos_field}'"
            }
        
        elif action == "Rename Cosmos field to match SQL":
            # Get the current document
            cosmos_data = cosmos_client.query(f"SELECT * FROM c WHERE c.id = '{record_id}'")
            
            if not cosmos_data:
                return {
                    "success": False,
                    "error": f"Could not find record {record_id} in Cosmos"
                }
            
            existing_doc = cosmos_data[0]
            
            # Copy SQL value to the SQL field name in Cosmos
            existing_doc[sql_field] = json_value
            
            # Remove the old Cosmos field
            if cosmos_field in existing_doc:
                del existing_doc[cosmos_field]
            
            cosmos_client.upsert_item(existing_doc)
            
            return {
                "success": True,
                "message": f"Renamed '{cosmos_field}' to '{sql_field}' in Cosmos and synced value"
            }
        
        elif action == "Keep both fields (no action)":
            return {
                "success": True,
                "message": "No action taken - fields remain as is"
            }
        
        else:
            return {
                "success": False,
                "error": f"Unknown action: {action}"
            }
    
    except Exception as e:
        return {
            "success": False,
            "error": f"Error applying resolution: {str(e)}"
        }
