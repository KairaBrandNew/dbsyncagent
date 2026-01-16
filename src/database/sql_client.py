"""SQL Server client and operations."""

from typing import List, Optional
import pyodbc

from config.settings import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Cache for auto-discovered table
_table_cache: Optional[str] = None


class SQLClient:
    """SQL Server client wrapper."""
    
    def __init__(self):
        """Initialize SQL Server client."""
        self.server = settings.SQL_SERVER
        self.database = settings.SQL_DATABASE
        self.connection_string = settings.get_sql_connection_string()
        # Auto-discover table after connection string is set
        self.table_name = settings.SQL_TABLE or self._auto_discover_table()
    
    def get_table_name(self) -> Optional[str]:
        """Get the configured or auto-discovered table name."""
        return self.table_name
    
    def _auto_discover_table(self) -> Optional[str]:
        """Auto-discover the first user table."""
        global _table_cache
        
        if _table_cache:
            return _table_cache
        
        try:
            # Only try auto-discovery if we have valid connection string
            if not self.connection_string or self.connection_string == "DRIVER={ODBC Driver 17 for SQL Server};":
                return None
            
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            
            # Query for user tables (excluding system tables)
            cursor.execute("""
                SELECT TOP 1 TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE' 
                AND TABLE_SCHEMA = 'dbo'
                ORDER BY TABLE_NAME
            """)
            
            row = cursor.fetchone()
            if row:
                table_name = row[0]
                _table_cache = table_name
                logger.info(f"📊 Auto-discovered SQL table: {table_name}")
                cursor.close()
                conn.close()
                return table_name
            
            cursor.close()
            conn.close()
        except Exception as e:
            logger.warning(f"⚠️ Could not auto-discover SQL table: {e}")
        
        return None
    
    async def test_connection(self) -> bool:
        """Test SQL Server connection."""
        try:
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            cursor.execute("SELECT 1")
            cursor.fetchone()
            cursor.close()
            conn.close()
            logger.info("✅ SQL Server connection successful")
            return True
        except Exception as e:
            logger.error(f"❌ SQL Server connection failed: {e}")
            return False
    
    def query(self, query: str) -> List[dict]:
        """
        Execute a SQL Server query.
        
        Args:
            query: T-SQL query string
            
        Returns:
            List of query results as dictionaries
        """
        try:
            import re
            logger.info(f"🔧 SQL Client received query: {query}")
            
            # CRITICAL: Ultimate sanitization - strip ALL quotes and semicolons from WHERE clause
            # Step 1: Remove ALL semicolons first (add one back at end)
            query = query.replace(';', '').strip()
            logger.info(f"   After stripping semicolons: {query}")
            
            # Step 2: Clean quoted ID values - handles ALL cases: '1', '1;', "1;", etc.
            def clean_id_value(match):
                prefix = match.group(1)  # "id = " or "[id] = " 
                raw_value = match.group(2)  # everything between quotes or after =
                # Extract ONLY numeric digits - strips quotes, semicolons, everything
                digits_only = ''.join(c for c in raw_value if c.isdigit())
                logger.info(f"   SQL Client cleaning ID: '{raw_value}' -> {digits_only}")
                return f"{prefix}{digits_only}"
            
            # Pattern 1: Match quoted values like id = '1011' or id = '1011;' or id = "1"
            query = re.sub(r"(\bid\s*=\s*)['\"]+([^'\"]+)['\"]+", clean_id_value, query, flags=re.IGNORECASE)
            query = re.sub(r"(\[id\]\s*=\s*)['\"]+([^'\"]+)['\"]+", clean_id_value, query, flags=re.IGNORECASE)
            
            # Pattern 2: Match unquoted values with junk like id = 1011; or id = 1011stuff
            query = re.sub(r"(\bid\s*=\s*)(\d+)\D+", clean_id_value, query, flags=re.IGNORECASE)
            query = re.sub(r"(\[id\]\s*=\s*)(\d+)\D+", clean_id_value, query, flags=re.IGNORECASE)
            
            # Step 3: Add exactly one semicolon at the end
            query = query.strip() + ';'

            # FINAL SAFEGUARD: ensure any remaining id comparisons are normalized to digits only
            # Handles cases like: id = '1;', id = "1;", id = 1;, [id] = '2;'
            query = re.sub(r"(\bid\s*=\s*)['\"]?\s*(\d+)\D*['\"]?", lambda m: f"{m.group(1)}{m.group(2)}", query, flags=re.IGNORECASE)
            query = re.sub(r"(\[id\]\s*=\s*)['\"]?\s*(\d+)\D*['\"]?", lambda m: f"{m.group(1)}{m.group(2)}", query, flags=re.IGNORECASE)

            # SAFEGUARD 2: Quote numeric id literals to avoid SQL Server attempting to cast nvarchar column values to int
            # This prevents conversion errors when the column contains non-numeric strings like '1;'
            query = re.sub(r"(\bid\s*=\s*)(\d+)(?=\b|\s|;)", lambda m: f"{m.group(1)}'{m.group(2)}'", query, flags=re.IGNORECASE)
            query = re.sub(r"(\[id\]\s*=\s*)(\d+)(?=\b|\s|;)", lambda m: f"{m.group(1)}'{m.group(2)}'", query, flags=re.IGNORECASE)
            
            logger.info(f"🗄️ SQL Client executing final query: {query}")


            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            try:
                cursor.execute(query)
            except Exception:
                logger.error(f"❌ SQL execution error for query: {query}")
                raise
            
            rows = cursor.fetchall()
            columns = [column[0] for column in cursor.description] if cursor.description else []
            
            # Convert to list of dicts
            if columns:
                results = [dict(zip(columns, row)) for row in rows]
            else:
                results = []
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ SQL query returned {len(results)} rows")
            return results
        except Exception as e:
            logger.error(f"❌ SQL query failed: {e} -- Query: {query}")
            raise
    
    def execute(self, query: str, params: Optional[tuple] = None) -> int:
        """
        Execute a SQL command (INSERT, UPDATE, DELETE).
        
        Args:
            query: T-SQL command
            params: Optional query parameters
            
        Returns:
            Number of rows affected
        """
        try:
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            rows_affected = cursor.rowcount
            conn.commit()
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ SQL command affected {rows_affected} rows")
            return rows_affected
        except Exception as e:
            logger.error(f"❌ SQL command failed: {e}")
            raise
    
    def execute(self, query: str, params: Optional[tuple] = None) -> int:
        """
        Execute a SQL command (INSERT, UPDATE, DELETE).
        
        Args:
            query: T-SQL command
            params: Optional query parameters
            
        Returns:
            Number of rows affected
        """
        try:
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            
            rows_affected = cursor.rowcount
            conn.commit()
            
            cursor.close()
            conn.close()
            
            logger.info(f"✅ SQL command affected {rows_affected} rows")
            return rows_affected
        except Exception as e:
            logger.error(f"❌ SQL command failed: {e}")
            raise
    
    def get_table_name(self) -> Optional[str]:
        """Get the table name."""
        return self.table_name
    
    def get_all_tables_with_schema(self) -> dict:
        """
        Get all user tables with their column information.
        
        Returns:
            Dict mapping table names to their column lists
            Example: {'Person': ['id', 'name', 'address'], 'Memberships': ['id', 'PersonId', 'type']}
        """
        try:
            if not self.connection_string or self.connection_string == "DRIVER={ODBC Driver 17 for SQL Server};":
                return {}
            
            conn = pyodbc.connect(self.connection_string, timeout=5)
            cursor = conn.cursor()
            
            # Get all user tables
            cursor.execute("""
                SELECT TABLE_NAME
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE' 
                AND TABLE_SCHEMA = 'dbo'
                ORDER BY TABLE_NAME
            """)
            
            tables = {}
            table_rows = cursor.fetchall()
            
            for table_row in table_rows:
                table_name = table_row[0]
                
                # Get columns for this table
                cursor.execute("""
                    SELECT COLUMN_NAME, DATA_TYPE
                    FROM INFORMATION_SCHEMA.COLUMNS
                    WHERE TABLE_NAME = ?
                    AND TABLE_SCHEMA = 'dbo'
                    ORDER BY ORDINAL_POSITION
                """, (table_name,))
                
                columns = [row[0] for row in cursor.fetchall()]
                tables[table_name] = columns
            
            cursor.close()
            conn.close()
            
            logger.info(f"📊 Discovered {len(tables)} SQL tables: {list(tables.keys())}")
            return tables
            
        except Exception as e:
            logger.warning(f"⚠️ Could not discover SQL table schemas: {e}")
            return {}


# Global instance
sql_client = SQLClient()
