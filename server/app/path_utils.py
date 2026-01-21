"""
Path utilities for resolving file paths relative to main.py
"""

import os
from pathlib import Path


def get_base_dir() -> Path:
    """
    Get the base directory (where main.py is located)
    This ensures file paths work regardless of where the script is run from
    """
    # Get the directory containing main.py
    # This file is in app/, so we go up one level to get server/
    current_file = Path(__file__).resolve()
    base_dir = current_file.parent.parent  # Go from app/path_utils.py to server/
    return base_dir


def resolve_path(relative_path: str) -> str:
    """
    Resolve a relative path to an absolute path based on main.py location
    
    Args:
        relative_path: Path relative to the server directory (e.g., "credentials.json")
        
    Returns:
        Absolute path to the file
    """
    base_dir = get_base_dir()
    return str(base_dir / relative_path)


def ensure_absolute_path(file_path: str) -> str:
    """
    Ensure a file path is absolute. If it's already absolute, return as-is.
    If relative, resolve it relative to main.py location.
    
    Args:
        file_path: File path (can be absolute or relative)
        
    Returns:
        Absolute path to the file
    """
    if os.path.isabs(file_path):
        return file_path
    return resolve_path(file_path)
