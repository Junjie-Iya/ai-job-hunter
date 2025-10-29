"""Utility functions"""
import json
from pathlib import Path
from typing import Any, Dict
from datetime import datetime
from loguru import logger

# Import screenshot functions
from .screenshot import take_job_card_screenshot, take_job_card_screenshot_async


def save_json(data: Dict[str, Any], filepath: Path) -> None:
    """Save data to JSON file

    Args:
        data: Dictionary to save
        filepath: Path to save the JSON file
    """
    try:
        filepath.parent.mkdir(parents=True, exist_ok=True)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        logger.debug(f"Saved JSON to {filepath}")
    except Exception as e:
        logger.error(f"Failed to save JSON to {filepath}: {e}")
        raise


def load_json(filepath: Path) -> Dict[str, Any]:
    """Load data from JSON file

    Args:
        filepath: Path to the JSON file

    Returns:
        Dictionary loaded from JSON
    """
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        logger.debug(f"Loaded JSON from {filepath}")
        return data
    except Exception as e:
        logger.error(f"Failed to load JSON from {filepath}: {e}")
        raise


def generate_timestamp() -> str:
    """Generate timestamp string for file naming

    Returns:
        Timestamp string in format YYYYMMDD_HHMMSS
    """
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def sanitize_filename(filename: str) -> str:
    """Sanitize filename by removing invalid characters

    Args:
        filename: Original filename

    Returns:
        Sanitized filename
    """
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    return filename


__all__ = [
    'save_json',
    'load_json',
    'generate_timestamp',
    'sanitize_filename',
    'take_job_card_screenshot',
    'take_job_card_screenshot_async'
]
