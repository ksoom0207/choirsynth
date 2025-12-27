"""
File utility functions.

Provides file management and cleanup utilities.
"""

import logging
import os
import shutil
import time
import uuid
from pathlib import Path
from typing import Optional, List

logger = logging.getLogger(__name__)


def ensure_dir(path: str) -> Path:
    """
    Ensure a directory exists, creating it if necessary.

    Args:
        path: Directory path.

    Returns:
        Path object for the directory.
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_unique_filename(
    directory: str,
    prefix: str = "",
    suffix: str = "",
    extension: str = ""
) -> str:
    """
    Generate a unique filename using UUID.

    Args:
        directory: Directory for the file.
        prefix: Filename prefix.
        suffix: Filename suffix.
        extension: File extension (without dot).

    Returns:
        Full path to unique file.
    """
    unique_id = str(uuid.uuid4())[:8]
    filename = f"{prefix}{unique_id}{suffix}"

    if extension:
        if not extension.startswith('.'):
            extension = f".{extension}"
        filename += extension

    return str(Path(directory) / filename)


def cleanup_old_files(
    directory: str,
    max_age_seconds: int = 86400,  # 24 hours
    extensions: Optional[List[str]] = None
) -> int:
    """
    Delete files older than specified age.

    Args:
        directory: Directory to clean.
        max_age_seconds: Maximum file age in seconds.
        extensions: Optional list of extensions to filter (e.g., ['.wav', '.mid']).

    Returns:
        Number of files deleted.
    """
    directory = Path(directory)
    if not directory.exists():
        return 0

    current_time = time.time()
    deleted_count = 0

    for file_path in directory.iterdir():
        if not file_path.is_file():
            continue

        # Check extension filter
        if extensions and file_path.suffix.lower() not in extensions:
            continue

        # Check age
        file_age = current_time - file_path.stat().st_mtime
        if file_age > max_age_seconds:
            try:
                file_path.unlink()
                deleted_count += 1
                logger.debug(f"Deleted old file: {file_path}")
            except Exception as e:
                logger.warning(f"Failed to delete {file_path}: {e}")

    if deleted_count > 0:
        logger.info(f"Cleaned up {deleted_count} old files from {directory}")

    return deleted_count


def cleanup_job_files(job_id: str, base_dir: str) -> int:
    """
    Clean up all files associated with a job.

    Args:
        job_id: Job ID.
        base_dir: Base directory containing job files.

    Returns:
        Number of files deleted.
    """
    base_dir = Path(base_dir)
    deleted_count = 0

    for file_path in base_dir.glob(f"*{job_id}*"):
        try:
            if file_path.is_file():
                file_path.unlink()
            elif file_path.is_dir():
                shutil.rmtree(file_path)
            deleted_count += 1
            logger.debug(f"Deleted job file: {file_path}")
        except Exception as e:
            logger.warning(f"Failed to delete {file_path}: {e}")

    if deleted_count > 0:
        logger.info(f"Cleaned up {deleted_count} files for job {job_id}")

    return deleted_count


def get_file_size(path: str) -> int:
    """
    Get file size in bytes.

    Args:
        path: File path.

    Returns:
        File size in bytes.
    """
    return Path(path).stat().st_size


def get_file_size_human(path: str) -> str:
    """
    Get file size in human-readable format.

    Args:
        path: File path.

    Returns:
        Human-readable size string (e.g., "1.5 MB").
    """
    size = get_file_size(path)
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"


def safe_copy(src: str, dst: str) -> str:
    """
    Safely copy a file, creating destination directory if needed.

    Args:
        src: Source file path.
        dst: Destination file path.

    Returns:
        Destination path.
    """
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return str(dst)


def safe_move(src: str, dst: str) -> str:
    """
    Safely move a file, creating destination directory if needed.

    Args:
        src: Source file path.
        dst: Destination file path.

    Returns:
        Destination path.
    """
    dst = Path(dst)
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(src, dst)
    return str(dst)


def list_files(
    directory: str,
    extensions: Optional[List[str]] = None,
    recursive: bool = False
) -> List[str]:
    """
    List files in a directory.

    Args:
        directory: Directory to list.
        extensions: Optional list of extensions to filter.
        recursive: Whether to search recursively.

    Returns:
        List of file paths.
    """
    directory = Path(directory)
    if not directory.exists():
        return []

    if recursive:
        files = list(directory.rglob('*'))
    else:
        files = list(directory.iterdir())

    files = [f for f in files if f.is_file()]

    if extensions:
        extensions = [e.lower() if e.startswith('.') else f".{e.lower()}"
                     for e in extensions]
        files = [f for f in files if f.suffix.lower() in extensions]

    return [str(f) for f in files]
