"""Query validation utilities."""

import re
from typing import Tuple
from config.constants import DANGEROUS_SQL_PATTERNS, SAFE_SQL_OPERATIONS


def is_query_safe(query: str) -> Tuple[bool, str]:
    """
    Validate if a SQL query is safe to execute.
    
    Args:
        query: SQL query string to validate
        
    Returns:
        Tuple of (is_safe, reason)
    """
    if not query or not isinstance(query, str):
        return False, "Invalid query: empty or not a string"
    
    query_upper = query.upper().strip()
    
    # Check for dangerous patterns
    for pattern in DANGEROUS_SQL_PATTERNS:
        if pattern in query_upper:
            # Allow DELETE/UPDATE with WHERE clause
            if pattern in ["DELETE FROM", "UPDATE"]:
                if "WHERE" not in query_upper:
                    return False, f"Dangerous operation without WHERE clause: {pattern}"
            else:
                return False, f"Dangerous operation detected: {pattern}"
    
    # Ensure query starts with a safe operation
    starts_with_safe = any(query_upper.startswith(op) for op in SAFE_SQL_OPERATIONS)
    if not starts_with_safe and "WHERE" not in query_upper:
        return False, "Query must be a SELECT statement or contain WHERE clause"
    
    return True, "Query is safe"


def validate_query(query: str, query_type: str = "sql") -> bool:
    """
    Validate query syntax and safety.
    
    Args:
        query: Query string
        query_type: Type of query ('sql' or 'cosmos')
        
    Returns:
        True if query is valid and safe
    """
    if query_type.lower() == "sql":
        is_safe, _ = is_query_safe(query)
        return is_safe
    elif query_type.lower() == "cosmos":
        # Basic Cosmos DB query validation
        return query.strip().upper().startswith("SELECT")
    return False


def extract_where_clause(query: str) -> str:
    """
    Extract WHERE clause from SQL query.
    
    Args:
        query: SQL query string
        
    Returns:
        WHERE clause or empty string
    """
    match = re.search(r'WHERE\s+(.+?)(?:ORDER BY|GROUP BY|$)', query, re.IGNORECASE)
    return match.group(1).strip() if match else ""


def has_where_clause(query: str) -> bool:
    """
    Check if query has a WHERE clause.
    
    Args:
        query: SQL query string
        
    Returns:
        True if query has WHERE clause
    """
    return bool(re.search(r'\bWHERE\b', query, re.IGNORECASE))
