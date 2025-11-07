"""
Time Utilities
Helpful functions for timestamp manipulation and validation
"""

from datetime import datetime, timezone
import time
from typing import Optional


def get_utc_timestamp() -> str:
    """
    Get current UTC timestamp in ISO format
    
    Returns:
        ISO formatted UTC timestamp string
    """
    return datetime.now(timezone.utc).isoformat()


def get_local_timestamp() -> str:
    """
    Get current local timestamp in ISO format
    
    Returns:
        ISO formatted local timestamp string
    """
    return datetime.now().isoformat()


def format_timestamp(timestamp: str, format_str: str = "%Y-%m-%d %H:%M:%S") -> str:
    """
    Format ISO timestamp string to specified format
    
    Args:
        timestamp: ISO format timestamp string
        format_str: Desired output format
        
    Returns:
        Formatted timestamp string
    """
    try:
        dt = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        return dt.strftime(format_str)
    except Exception:
        return timestamp


def validate_timestamp(timestamp: str) -> bool:
    """
    Validate if string is a proper ISO format timestamp
    
    Args:
        timestamp: Timestamp string to validate
        
    Returns:
        True if valid ISO timestamp
    """
    try:
        datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
        return True
    except ValueError:
        return False


def timestamp_to_datetime(timestamp: str) -> Optional[datetime]:
    """
    Convert ISO timestamp string to datetime object
    
    Args:
        timestamp: ISO format timestamp string
        
    Returns:
        datetime object if valid, None if invalid
    """
    try:
        return datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    except ValueError:
        return None


def get_elapsed_time(start_time: float) -> str:
    """
    Get elapsed time since start_time in human readable format
    
    Args:
        start_time: Start time from time.monotonic()
        
    Returns:
        Formatted elapsed time string
    """
    elapsed = time.monotonic() - start_time
    
    if elapsed < 60:
        return f"{elapsed:.1f} seconds"
    elif elapsed < 3600:
        minutes = elapsed / 60
        return f"{minutes:.1f} minutes"
    else:
        hours = elapsed / 3600
        return f"{hours:.1f} hours"