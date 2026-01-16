"""Type conversion utilities for database operations."""

import datetime
from decimal import Decimal
from typing import Any


def convert_to_json_serializable(value: Any) -> Any:
    """
    Convert SQL Server data types to JSON-serializable types for Cosmos DB.
    
    Args:
        value: The value to convert
        
    Returns:
        JSON-serializable value
    """
    if value is None:
        return None
    elif isinstance(value, datetime.datetime):
        return value.isoformat()
    elif isinstance(value, datetime.date):
        return value.isoformat()
    elif isinstance(value, Decimal):
        return float(value)
    elif isinstance(value, bytes):
        return value.decode('utf-8', errors='ignore')
    else:
        return value


def convert_sql_to_cosmos_types(data: dict) -> dict:
    """
    Convert all values in a dictionary to Cosmos DB compatible types.
    
    Args:
        data: Dictionary with SQL Server data types
        
    Returns:
        Dictionary with JSON-serializable values
    """
    return {key: convert_to_json_serializable(value) for key, value in data.items()}


def normalize_value(value: Any) -> Any:
    """
    Normalize values for comparison between databases.
    
    Args:
        value: Value to normalize
        
    Returns:
        Normalized value
    """
    if value is None:
        return None
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, (int, float, Decimal)):
        return float(value)
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    return value
