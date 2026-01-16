"""Database synchronization engine."""

from typing import List, Dict, Any, Optional
from datetime import datetime
from difflib import SequenceMatcher

from src.database.cosmos_client import cosmos_client
from src.database.sql_client import sql_client
from src.utils.type_converter import convert_to_json_serializable, normalize_value
from src.utils.logger import get_logger
from config.constants import COSMOS_SYSTEM_FIELDS

logger = get_logger(__name__)


class SyncEngine:
    """Handles bidirectional database synchronization."""
    
    def __init__(self):
        """Initialize sync engine."""
        self.cosmos = cosmos_client
        self.sql = sql_client
        self.field_conflicts = []  # Store detected field name conflicts
    
    def sync(
        self,
        cosmos_data: List[Dict[str, Any]],
        sql_data: List[Dict[str, Any]],
        id_field: str = "id"
    ) -> Dict[str, Any]:
        """
        Bidirectional sync between Cosmos and SQL.
        
        Args:
            cosmos_data: List of Cosmos records
            sql_data: List of SQL records
            id_field: Field name for matching records
            
        Returns:
            Sync summary with update counts and details
        """
        summary = {
            "cosmos_updates": 0,
            "sql_updates": 0,
            "errors": [],
            "details": []
        }
        
        # Don't clear conflicts - they should persist across syncs until resolved
        # self.field_conflicts = []
        
        print(f"\n🔄 SYNC START: {len(cosmos_data)} Cosmos records, {len(sql_data)} SQL records")
        logger.info(f"🔄 Starting sync with {len(cosmos_data)} Cosmos records and {len(sql_data)} SQL records")
        
        # Validate inputs
        if not cosmos_data or isinstance(cosmos_data, str):
            summary["errors"].append(f"Invalid Cosmos data: {cosmos_data}")
            return summary
        
        if not sql_data or isinstance(sql_data, str):
            summary["errors"].append(f"Invalid SQL data: {sql_data}")
            return summary
        
        # Build ID maps
        cosmos_map = {
            str(rec.get(id_field, "")).strip(): rec
            for rec in cosmos_data if rec.get(id_field)
        }
        sql_map = {
            str(row.get(id_field, "")).strip(): row
            for row in sql_data if row.get(id_field)
        }
        
        all_ids = set(cosmos_map.keys()) | set(sql_map.keys())
        
        print(f"📋 Found IDs to process: {sorted(all_ids)}")
        print(f"   Cosmos IDs: {sorted(cosmos_map.keys())}")
        print(f"   SQL IDs: {sorted(sql_map.keys())}")
        
        for record_id in all_ids:
            cosmos_rec = cosmos_map.get(record_id)
            sql_rec = sql_map.get(record_id)
            
            if sql_rec and not cosmos_rec:
                # SQL has it, Cosmos doesn't - sync TO Cosmos
                logger.info(f"📥 Syncing id={record_id} FROM SQL TO Cosmos")
                result = self._sync_to_cosmos(record_id, sql_rec)
                if result.get("success"):
                    summary["cosmos_updates"] += 1
                    summary["details"].append({
                        "id": record_id,
                        "action": "SQL→Cosmos",
                        "fields": list(sql_rec.keys())
                    })
                else:
                    summary["errors"].append(
                        f"Failed to sync id={record_id} to Cosmos: {result.get('error')}"
                    )
            
            elif cosmos_rec and sql_rec:
                # Both have it - check for differences
                updates = self._compare_and_sync(record_id, cosmos_rec, sql_rec, summary)
        
        print(f"\n📊 FINAL SYNC SUMMARY:")
        print(f"   cosmos_updates: {summary['cosmos_updates']}")
        print(f"   sql_updates: {summary['sql_updates']}")
        print(f"   errors: {summary['errors']}")
        print(f"   details: {summary['details']}")
        logger.info(f"📊 Sync complete: {summary['cosmos_updates']} Cosmos, {summary['sql_updates']} SQL updates")
        
        return summary
    
    def _find_similar_field(self, field_name: str, available_fields: List[str], threshold: float = 0.75) -> Optional[str]:
        """Find similar field name using fuzzy matching."""
        field_lower = field_name.lower()
        best_match = None
        best_ratio = 0.0
        
        for available_field in available_fields:
            ratio = SequenceMatcher(None, field_lower, available_field.lower()).ratio()
            if ratio > best_ratio and ratio >= threshold:
                best_ratio = ratio
                best_match = available_field
        
        return best_match
    
    def get_field_conflicts(self) -> List[Dict[str, Any]]:
        """Get detected field name conflicts for user resolution."""
        return self.field_conflicts
    
    def clear_field_conflicts(self):
        """Clear the field conflicts list."""
        self.field_conflicts = []
    
    def _compare_and_sync(
        self,
        record_id: str,
        cosmos_rec: dict,
        sql_rec: dict,
        summary: dict
    ) -> None:
        """Compare records and sync differences."""
        # Prepare a diagnostics dict we will return to the caller summarizing planned actions
        planned = {
            "id": record_id,
            "planned_sql_to_cosmos": [],
            "planned_cosmos_to_sql": [],
            "cosmos_updates": 0,
            "sql_updates": 0,
            "errors": []
        }
        # Helper to normalize values for comparison
        def normalize_value(val):
            if isinstance(val, str):
                return val.strip()
            return val
        
        # If the provided cosmos_rec is incomplete (e.g. projection returned {}),
        # attempt to re-fetch the full document so we can compare fields reliably.
        try:
            if cosmos_rec and (not any(k for k in cosmos_rec.keys() if k not in COSMOS_SYSTEM_FIELDS)):
                # Re-fetch full document by id
                try:
                    refetch_q = f"SELECT * FROM c WHERE c.id = \"{record_id}\""
                    logger.info(f"🔁 Re-fetching full Cosmos doc for id={record_id} due to incomplete projection: {refetch_q}")
                    refetch_items = self.cosmos.query(refetch_q)
                    if refetch_items:
                        cosmos_rec = refetch_items[0]
                        logger.info(f"🔁 Re-fetched Cosmos doc contains keys: {list(cosmos_rec.keys())}")
                except Exception as _:
                    logger.debug(f"Could not re-fetch full Cosmos doc for id={record_id}")
        except Exception:
            # Defensive: if cosmos_rec is not a dict or missing, proceed as-is
            pass

        # Get non-system Cosmos fields
        cosmos_keys = set(k for k in (cosmos_rec or {}).keys() if k not in COSMOS_SYSTEM_FIELDS)
        
        print(f"\n🔍 DEBUG: Comparing record id={record_id}")
        print(f"  Cosmos fields: {sorted(cosmos_keys)}")
        print(f"  SQL fields: {sorted(sql_rec.keys())}")
        logger.info(f"🔍 Comparing record id={record_id}")
        logger.info(f"  Cosmos fields: {sorted(cosmos_keys)}")
        logger.info(f"  SQL fields: {sorted(sql_rec.keys())}")
        
        # Build case-insensitive key mapping for both databases
        sql_key_lower = {k.lower(): k for k in sql_rec.keys()}
        cosmos_key_lower = {k.lower(): k for k in cosmos_keys}
        
        # Fields to sync from SQL to Cosmos
        sql_to_cosmos_fields = {}
        
        # STEP 1: Check each SQL field against ALL matching Cosmos fields (case-insensitive)
        for sql_key, sql_value in sql_rec.items():
            if sql_value is None:
                continue
            
            # Normalize SQL value (trim whitespace)
            normalized_sql_value = normalize_value(sql_value)
            
            # Skip empty values
            if isinstance(normalized_sql_value, str) and not normalized_sql_value:
                continue
            
            # Find ALL matching Cosmos fields (case-insensitive) - there may be duplicates with different cases
            sql_key_lower_case = sql_key.lower()
            matching_cosmos_keys = [ck for ck in cosmos_keys if ck.lower() == sql_key_lower_case]
            
            if matching_cosmos_keys:
                # Check each matching Cosmos field
                for cosmos_key in matching_cosmos_keys:
                    cosmos_value = cosmos_rec[cosmos_key]
                    normalized_cosmos_value = normalize_value(cosmos_value)
                    
                    print(f"  🔎 DEBUG: Field '{cosmos_key}' (matches SQL '{sql_key}'):")
                    print(f"     Cosmos value: {repr(cosmos_value)} (normalized: {repr(normalized_cosmos_value)})")
                    print(f"     SQL value: {repr(sql_value)} (normalized: {repr(normalized_sql_value)})")
                    
                    logger.info(f"  🔎 Field '{cosmos_key}' (matches SQL '{sql_key}'):")
                    logger.info(f"     Cosmos value: {repr(cosmos_value)} (normalized: {repr(normalized_cosmos_value)})")
                    logger.info(f"     SQL value: {repr(sql_value)} (normalized: {repr(normalized_sql_value)})")
                    
                    # Sync if Cosmos value is empty/None and SQL has a value
                    if normalized_cosmos_value is None or (isinstance(normalized_cosmos_value, str) and not normalized_cosmos_value):
                        # Use the COSMOS field name (not SQL) to update the right field
                        print(f"  ✅ DEBUG: WILL SYNC field '{cosmos_key}' with value: {repr(normalized_sql_value)}")
                        logger.info(f"  ✅ WILL SYNC field '{cosmos_key}' with value: {repr(normalized_sql_value)}")
                        sql_to_cosmos_fields[cosmos_key] = normalized_sql_value
                    else:
                        print(f"  ⏭️  DEBUG: SKIP - Cosmos field '{cosmos_key}' already has value")
                        logger.info(f"  ⏭️  SKIP - Cosmos field '{cosmos_key}' already has value")
            else:
                # Field missing in Cosmos - add it with SQL field name
                sql_to_cosmos_fields[sql_key] = normalized_sql_value
        
        print(f"\n✅ DEBUG: STEP 1 complete. Fields queued for sync so far: {list(sql_to_cosmos_fields.keys())}")
        planned["planned_sql_to_cosmos"] = list(sql_to_cosmos_fields.keys())
        
        # STEP 2: Check Cosmos fields that are None/empty and find matching SQL data (reverse direction)
        print(f"\n🔄 DEBUG STEP 2: Checking empty Cosmos fields for SQL matches...")
        for cosmos_key in cosmos_keys:
            cosmos_value = cosmos_rec[cosmos_key]
            normalized_cosmos_value = normalize_value(cosmos_value)
            
            print(f"  Checking Cosmos field '{cosmos_key}': value={repr(cosmos_value)}, normalized={repr(normalized_cosmos_value)}")
            
            # Only process if Cosmos field is None or empty
            if normalized_cosmos_value is not None and not (isinstance(normalized_cosmos_value, str) and normalized_cosmos_value == ""):
                print(f"    ⏭️  SKIP - has value")
                continue
            
            # Skip if already in sync list
            if cosmos_key in sql_to_cosmos_fields:
                print(f"    ⏭️  SKIP - already in sync list")
                continue
            
            # Find matching SQL field (case-insensitive)
            matching_sql_key = sql_key_lower.get(cosmos_key.lower())
            print(f"    Looking for SQL match: '{cosmos_key}'.lower()='{cosmos_key.lower()}' -> SQL key: {matching_sql_key}")
            
            if matching_sql_key:
                sql_value = sql_rec[matching_sql_key]
                normalized_sql_value = normalize_value(sql_value)
                
                # If SQL has a value, sync it to the empty Cosmos field
                if sql_value is not None and not (isinstance(normalized_sql_value, str) and normalized_sql_value == ""):
                    print(f"  🔎 DEBUG: Empty Cosmos field '{cosmos_key}' found matching SQL '{matching_sql_key}':")
                    print(f"     Cosmos value: {repr(cosmos_value)} (EMPTY)")
                    print(f"     SQL value: {repr(sql_value)} (normalized: {repr(normalized_sql_value)})")
                    print(f"  ✅ DEBUG: WILL SYNC field '{cosmos_key}' with value: {repr(normalized_sql_value)}")
                    sql_to_cosmos_fields[cosmos_key] = normalized_sql_value
                else:
                    print(f"    ⏭️  SKIP - SQL value is also None/empty")
            else:
                # No exact match - try fuzzy matching for similar field names
                print(f"    🔍 DEBUG: No exact match, trying fuzzy matching...")
                print(f"       Available SQL fields: {list(sql_rec.keys())}")
                similar_field = self._find_similar_field(cosmos_key, list(sql_rec.keys()))
                print(f"       Fuzzy match result: {similar_field}")
                
                if similar_field:
                    sql_value = sql_rec[similar_field]
                    similarity_ratio = SequenceMatcher(None, cosmos_key.lower(), similar_field.lower()).ratio()
                    print(f"    ⚠️  CONFLICT DETECTED: Cosmos '{cosmos_key}' (empty) similar to SQL '{similar_field}' (similarity: {similarity_ratio:.2%})")
                    print(f"       SQL value: {repr(sql_value)}")
                    
                    # Add to conflicts list for user resolution
                    conflict_dict = {
                        "record_id": record_id,
                        "cosmos_field": cosmos_key,
                        "cosmos_value": cosmos_value,
                        "sql_field": similar_field,
                        "sql_value": sql_value,
                        "similarity": similarity_ratio,
                        "suggested_action": "sync"  # Default suggestion
                    }
                    self.field_conflicts.append(conflict_dict)
                    logger.warning(f"Field conflict: Cosmos '{cosmos_key}' vs SQL '{similar_field}' for id={record_id}")
                    print(f"    ✅ DEBUG: Conflict added to list (total conflicts: {len(self.field_conflicts)})")
                    print(f"    📦 Conflict details: {conflict_dict}")
                else:
                    print(f"    ⏭️  No matching SQL field found (no fuzzy match above 75% threshold)")
        
        # Fields to sync from Cosmos to SQL (where SQL is None/empty)
        cosmos_to_sql_fields = {}
        for cosmos_key in cosmos_keys:
            cosmos_value = cosmos_rec[cosmos_key]
            normalized_cosmos_value = normalize_value(cosmos_value)
            
            if normalized_cosmos_value is None or (isinstance(normalized_cosmos_value, str) and not normalized_cosmos_value):
                continue
                
            # Find matching SQL field (case-insensitive)
            matching_sql_key = sql_key_lower.get(cosmos_key.lower())
            
            if matching_sql_key:
                sql_value = sql_rec[matching_sql_key]
                normalized_sql_value = normalize_value(sql_value)
                if normalized_sql_value is None or (isinstance(normalized_sql_value, str) and not normalized_sql_value):
                    cosmos_to_sql_fields[matching_sql_key] = normalized_cosmos_value
        
        # Sync from SQL to Cosmos if needed
        if sql_to_cosmos_fields:
            print(f"\n📥 DEBUG: Will sync {len(sql_to_cosmos_fields)} fields FROM SQL TO Cosmos: {list(sql_to_cosmos_fields.keys())}")
            logger.info(f"📥 Syncing id={record_id} FROM SQL TO Cosmos: {list(sql_to_cosmos_fields.keys())}")
            result = self._sync_to_cosmos(record_id, sql_to_cosmos_fields, cosmos_rec)
            print(f"📥 DEBUG: Sync result: {result}")
            if result.get("success"):
                updated_fields = result.get("updated_fields", [])
                print(f"📥 DEBUG: Updated fields: {updated_fields}")
                if updated_fields:
                    summary["cosmos_updates"] += 1
                    planned["cosmos_updates"] = len(updated_fields)
                    summary["details"].append({
                        "id": record_id,
                        "action": "SQL→Cosmos",
                        "updated_fields": updated_fields
                    })
                    logger.info(f"✅ Cosmos sync complete for id={record_id}: {len(updated_fields)} fields updated")
        else:
            print(f"\n⏭️  DEBUG: No fields to sync from SQL to Cosmos")
        
        # Sync from Cosmos to SQL if needed
        if cosmos_to_sql_fields:
            planned["planned_cosmos_to_sql"] = list(cosmos_to_sql_fields.keys())
            logger.info(f"📤 Syncing id={record_id} FROM Cosmos TO SQL: {list(cosmos_to_sql_fields.keys())}")
            # Build planned UPDATE SQL for diagnostics
            try:
                table_name = self.sql.get_table_name() or ''
                set_clauses = [f"[{field}] = ?" for field in cosmos_to_sql_fields.keys()]
                planned_update_sql = f"UPDATE [{table_name}] SET {', '.join(set_clauses)} WHERE [id] = ?"
                planned_update_params = list(cosmos_to_sql_fields.values()) + [str(record_id).strip()]
                planned["planned_update_sql"] = planned_update_sql
                planned["planned_update_params"] = planned_update_params
            except Exception:
                planned["planned_update_sql"] = None
                planned["planned_update_params"] = None

            result = self._sync_to_sql(record_id, cosmos_to_sql_fields)
            # Accept either rows_affected > 0 OR a verified update (some drivers report 0)
            if result.get("success") and (result.get("rows_affected", 0) > 0 or result.get("verified", False)):
                summary["sql_updates"] += 1
                planned["sql_updates"] = result.get("rows_affected", 0) or (1 if result.get("verified") else 0)
                summary["details"].append({
                    "id": record_id,
                    "action": "Cosmos→SQL",
                    "updated_fields": list(cosmos_to_sql_fields.keys())
                })
                logger.info(f"✅ SQL sync complete for id={record_id}: {result.get('rows_affected')} rows updated (verified={result.get('verified', False)})")

        # Ensure we always append a detail entry even when no updates were needed
        if not any(d.get("id") == record_id for d in summary.get("details", [])):
            detail_entry = {
                "id": record_id,
                "action": "none",
                "planned_sql_to_cosmos": planned.get("planned_sql_to_cosmos", []),
                "planned_cosmos_to_sql": planned.get("planned_cosmos_to_sql", [])
            }
            # Attach planned SQL if present for easier debugging
            if planned.get("planned_update_sql"):
                detail_entry["planned_update_sql"] = planned.get("planned_update_sql")
                detail_entry["planned_update_params"] = planned.get("planned_update_params")

            summary["details"].append(detail_entry)

        return planned
    
    def _sync_to_cosmos(
        self,
        record_id: str,
        sql_data: dict,
        cosmos_existing: Optional[dict] = None
    ) -> dict:
        """Sync SQL data to Cosmos."""
        try:
            print(f"\n🔧 DEBUG _sync_to_cosmos: record_id={record_id}")
            print(f"   sql_data keys: {list(sql_data.keys())}")
            print(f"   sql_data values: {sql_data}")
            print(f"   cosmos_existing: {cosmos_existing is not None}")
            
            # Helper to trim whitespace from string values
            def clean_value(val):
                if isinstance(val, str):
                    return val.strip()
                return convert_to_json_serializable(val)
            
            # Convert SQL types to JSON-serializable and trim whitespace
            doc = {
                "id": str(record_id),
                **{k: clean_value(v) for k, v in sql_data.items() if v is not None}
            }
            
            print(f"   Cleaned doc: {doc}")
            
            # If existing document, merge
            if cosmos_existing:
                merged_doc = cosmos_existing.copy()
                updated_fields = []
                
                print(f"\n   📋 Merging with existing Cosmos doc...")
                for key, value in doc.items():
                    # Skip 'id' field - don't update it
                    if key == 'id':
                        continue
                        
                    # Get current value (normalized)
                    current_val = merged_doc.get(key)
                    print(f"      Field '{key}': current_val={repr(current_val)}, new_value={repr(value)}")
                    
                    if isinstance(current_val, str):
                        current_val = current_val.strip()
                    
                    # Update if None or empty string (but not 0, False, [], etc.)
                    if current_val is None or current_val == "":
                        print(f"         ✅ WILL UPDATE: '{current_val}' -> '{value}'")
                        merged_doc[key] = value
                        updated_fields.append(key)
                        logger.debug(f"Updating field '{key}': '{current_val}' -> '{value}'")
                    else:
                        print(f"         ⏭️  SKIP: current value is not None/empty")
                
                print(f"\n   📊 Summary: {len(updated_fields)} fields to update: {updated_fields}")
                
                if updated_fields:
                    self.cosmos.upsert_item(merged_doc)
                    logger.info(f"✅ Updated Cosmos fields for id={record_id}: {updated_fields}")
                    return {"success": True, "updated_fields": updated_fields}
                else:
                    logger.info(f"ℹ️  No fields needed updating for id={record_id}")
                    return {"success": True, "updated_fields": []}
            else:
                # Create new document
                self.cosmos.upsert_item(doc)
                logger.info(f"✅ Created new Cosmos document for id={record_id}")
                return {"success": True, "created": True}
        
        except Exception as e:
            logger.error(f"❌ Failed to sync to Cosmos: {e}")
            return {"success": False, "error": str(e)}
    
    def _sync_to_sql(self, record_id: str, field_updates: dict) -> dict:
        """Sync Cosmos data to SQL."""
        if not field_updates:
            return {"success": True, "note": "No fields to update"}
        
        try:
            # Helper to trim whitespace
            def clean_value(val):
                if isinstance(val, str):
                    return val.strip()
                return val

            # Clean all values
            cleaned_updates = {k: clean_value(v) for k, v in field_updates.items()}

            table_name = self.sql.get_table_name()
            # Prefer configured/auto-discovered table, but attempt schema-based detection
            table_name = self.sql.get_table_name()
            if not table_name:
                table_name = ''

            # Attempt to auto-detect the right table by matching columns if available
            try:
                tables_schema = self.sql.get_all_tables_with_schema()
                if tables_schema:
                    best_table = None
                    best_score = 0
                    desired_columns = set(cleaned_updates.keys())
                    for tname, cols in tables_schema.items():
                        score = len(desired_columns.intersection(set(col for col in cols)))
                        if score > best_score:
                            best_score = score
                            best_table = tname

                    # If we found a matching table with at least one matching column, prefer it
                    if best_table and best_score > 0:
                        if table_name.lower() != best_table.lower():
                            logger.info(f"🔎 Detected different target table for update: '{best_table}' (matched {best_score} columns). Overriding configured table '{table_name}'")
                        table_name = best_table
            except Exception as e:
                logger.debug(f"Could not auto-detect SQL table from schema: {e}")

            if not table_name:
                return {"success": False, "error": "Could not determine SQL table name"}

            # Build UPDATE statement
            set_clauses = [f"[{field}] = ?" for field in cleaned_updates.keys()]
            params = list(cleaned_updates.values()) + [str(record_id).strip()]

            update_sql = f"UPDATE [{table_name}] SET {', '.join(set_clauses)} WHERE [id] = ?"

            # Log the update intent for debugging
            logger.debug(f"Preparing SQL UPDATE for id={record_id}: {update_sql} params={params}")
            print(f"\n🔧 DEBUG _sync_to_sql: id={record_id} UPDATE: {update_sql} params={params}")

            rows_affected = self.sql.execute(update_sql, tuple(params))

            # Some ODBC drivers or DB configurations may return 0 even when a row's trailing whitespace
            # or type-normalization changes caused an effective update, or the driver doesn't report
            # rows affected for certain updates. Verify the current row's values to be sure.
            verification_passed = False
            try:
                # Build SELECT to verify updated values
                select_fields = ', '.join(f'[{f}]' for f in cleaned_updates.keys())
                select_sql = f"SELECT {select_fields} FROM [{table_name}] WHERE [id] = ?"
                logger.debug(f"Verifying SQL row for id={record_id}: {select_sql}")
                current_row = self.sql.query_one(select_sql, (str(record_id).strip(),))

                if current_row:
                    # Normalize both sides and compare
                    def _norm(val):
                        if isinstance(val, str):
                            return val.strip()
                        return val

                    all_match = True
                    for i, key in enumerate(cleaned_updates.keys()):
                        expected = cleaned_updates[key]
                        # query_one may return tuple or dict depending on client; handle both
                        actual = None
                        if isinstance(current_row, dict):
                            actual = current_row.get(key)
                        else:
                            # assume tuple order matches select_fields
                            actual = current_row[i]

                        if _norm(actual) != _norm(expected):
                            all_match = False
                            logger.debug(f"Verification mismatch for id={record_id} field={key}: actual={repr(actual)} expected={repr(expected)}")
                            break

                    verification_passed = all_match

            except Exception as ve:
                logger.debug(f"Verification query failed for id={record_id}: {ve}")

            if rows_affected and rows_affected > 0:
                logger.info(f"✅ Updated {rows_affected} SQL row(s) for id={record_id}")
                return {"success": True, "rows_affected": rows_affected}
            elif verification_passed:
                # Treat verified as success even if driver reported 0 rows affected
                logger.info(f"✅ SQL verification passed for id={record_id} (rows_affected={rows_affected})")
                return {"success": True, "rows_affected": rows_affected or 0, "verified": True}
            else:
                return {"success": False, "error": f"No rows updated for id={record_id}", "rows_affected": rows_affected or 0}

        except Exception as e:
            logger.error(f"❌ Failed to sync to SQL: {e}")
            return {"success": False, "error": str(e)}


# Global instance
sync_engine = SyncEngine()


def sync_databases(cosmos_data: List[dict], sql_data: List[dict], id_field: str = "id") -> dict:
    """
    Convenience function for database synchronization.
    
    Args:
        cosmos_data: List of Cosmos records
        sql_data: List of SQL records
        id_field: Field name for matching records
        
    Returns:
        Sync summary
    """
    return sync_engine.sync(cosmos_data, sql_data, id_field)
