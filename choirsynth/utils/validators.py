"""
Input validation utilities.

Provides validation functions for files and user input.
"""

import logging
from pathlib import Path
from typing import Set, Optional

logger = logging.getLogger(__name__)


# Allowed file extensions
ALLOWED_SCORE_EXTENSIONS: Set[str] = {'.musicxml', '.xml', '.mid', '.midi'}
ALLOWED_AUDIO_EXTENSIONS: Set[str] = {'.wav', '.mp3', '.ogg', '.flac', '.m4a'}

# File size limits (in bytes)
DEFAULT_MAX_FILE_SIZE = 16 * 1024 * 1024  # 16 MB


def validate_file_extension(
    filename: str,
    allowed_extensions: Optional[Set[str]] = None
) -> bool:
    """
    Validate that a file has an allowed extension.

    Args:
        filename: Filename or path to check.
        allowed_extensions: Set of allowed extensions (with dots).
                          Defaults to ALLOWED_SCORE_EXTENSIONS.

    Returns:
        True if extension is valid, False otherwise.
    """
    if allowed_extensions is None:
        allowed_extensions = ALLOWED_SCORE_EXTENSIONS

    # Normalize extensions to lowercase with dots
    normalized = set()
    for ext in allowed_extensions:
        if not ext.startswith('.'):
            ext = f".{ext}"
        normalized.add(ext.lower())

    # Get file extension
    file_ext = Path(filename).suffix.lower()

    is_valid = file_ext in normalized

    if not is_valid:
        logger.warning(
            f"Invalid file extension: {file_ext}. "
            f"Allowed: {', '.join(normalized)}"
        )

    return is_valid


def validate_file_size(
    file_path: str,
    max_size: int = DEFAULT_MAX_FILE_SIZE
) -> bool:
    """
    Validate that a file doesn't exceed the size limit.

    Args:
        file_path: Path to the file.
        max_size: Maximum allowed size in bytes.

    Returns:
        True if file is within size limit, False otherwise.
    """
    path = Path(file_path)

    if not path.exists():
        logger.warning(f"File does not exist: {file_path}")
        return False

    file_size = path.stat().st_size
    is_valid = file_size <= max_size

    if not is_valid:
        logger.warning(
            f"File too large: {file_size} bytes "
            f"(max: {max_size} bytes)"
        )

    return is_valid


def validate_score_file(file_path: str) -> tuple:
    """
    Validate a music score file.

    Args:
        file_path: Path to the file.

    Returns:
        Tuple of (is_valid, error_message).
    """
    path = Path(file_path)

    # Check if file exists
    if not path.exists():
        return False, "File not found"

    # Check extension
    if not validate_file_extension(file_path, ALLOWED_SCORE_EXTENSIONS):
        return False, f"Invalid file format. Supported: {', '.join(ALLOWED_SCORE_EXTENSIONS)}"

    # Check file size
    if not validate_file_size(file_path):
        max_mb = DEFAULT_MAX_FILE_SIZE / (1024 * 1024)
        return False, f"File too large. Maximum size: {max_mb:.0f} MB"

    # Check if file is readable
    try:
        with open(file_path, 'rb') as f:
            # Try reading first few bytes
            header = f.read(100)
            if not header:
                return False, "File is empty"
    except Exception as e:
        return False, f"Cannot read file: {e}"

    return True, None


def validate_audio_file(file_path: str) -> tuple:
    """
    Validate an audio file.

    Args:
        file_path: Path to the file.

    Returns:
        Tuple of (is_valid, error_message).
    """
    path = Path(file_path)

    # Check if file exists
    if not path.exists():
        return False, "File not found"

    # Check extension
    if not validate_file_extension(file_path, ALLOWED_AUDIO_EXTENSIONS):
        return False, f"Invalid audio format. Supported: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"

    # Check file size (audio files can be larger)
    max_audio_size = 100 * 1024 * 1024  # 100 MB
    if not validate_file_size(file_path, max_audio_size):
        return False, f"Audio file too large. Maximum: 100 MB"

    return True, None


def sanitize_filename(filename: str) -> str:
    """
    Sanitize a filename by removing dangerous characters.

    Args:
        filename: Original filename.

    Returns:
        Sanitized filename safe for filesystem use.
    """
    # Get just the filename, not the path
    filename = Path(filename).name

    # Remove dangerous characters
    dangerous_chars = ['/', '\\', '..', '\0', '<', '>', ':', '"', '|', '?', '*']
    for char in dangerous_chars:
        filename = filename.replace(char, '_')

    # Limit length
    max_length = 255
    if len(filename) > max_length:
        # Preserve extension
        ext = Path(filename).suffix
        base = filename[:max_length - len(ext) - 1]
        filename = base + ext

    # Remove leading/trailing whitespace and dots
    filename = filename.strip(' .')

    # Default filename if empty
    if not filename:
        filename = 'unnamed'

    return filename


def validate_part_name(part_name: str) -> bool:
    """
    Validate a part name.

    Args:
        part_name: Part name to validate.

    Returns:
        True if valid, False otherwise.
    """
    valid_names = {'soprano', 'alto', 'tenor', 'bass'}

    # Also allow numbered parts
    if part_name.lower().startswith('part_'):
        try:
            int(part_name.split('_')[1])
            return True
        except (ValueError, IndexError):
            pass

    return part_name.lower() in valid_names


def validate_synthesis_method(method: str) -> bool:
    """
    Validate a synthesis method.

    Args:
        method: Synthesis method name.

    Returns:
        True if valid, False otherwise.
    """
    valid_methods = {'sine', 'diffsinger', 'openutau'}
    return method.lower() in valid_methods
