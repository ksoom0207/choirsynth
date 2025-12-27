#!/usr/bin/env python3
"""
Cleanup script for old temporary files.

Removes files older than the configured lifetime from
uploads and outputs directories.
"""

import argparse
import logging
from pathlib import Path

from choirsynth.utils.file_utils import cleanup_old_files

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)

logger = logging.getLogger(__name__)


def main():
    parser = argparse.ArgumentParser(
        description='Clean up old temporary files'
    )
    parser.add_argument(
        '--max-age',
        type=int,
        default=86400,
        help='Maximum file age in seconds (default: 86400 = 24 hours)'
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be deleted without actually deleting'
    )
    parser.add_argument(
        '--uploads-dir',
        type=str,
        default='uploads',
        help='Uploads directory path'
    )
    parser.add_argument(
        '--outputs-dir',
        type=str,
        default='outputs',
        help='Outputs directory path'
    )

    args = parser.parse_args()

    directories = [
        Path(args.uploads_dir),
        Path(args.outputs_dir)
    ]

    total_deleted = 0

    for directory in directories:
        if not directory.exists():
            logger.warning(f"Directory does not exist: {directory}")
            continue

        if args.dry_run:
            logger.info(f"[DRY RUN] Would clean: {directory}")
            # In dry run, just count files
            import time
            current_time = time.time()
            count = 0
            for f in directory.iterdir():
                if f.is_file():
                    age = current_time - f.stat().st_mtime
                    if age > args.max_age:
                        count += 1
                        logger.info(f"  Would delete: {f.name}")
            logger.info(f"  {count} files would be deleted")
        else:
            deleted = cleanup_old_files(
                str(directory),
                max_age_seconds=args.max_age
            )
            total_deleted += deleted
            logger.info(f"Cleaned {deleted} files from {directory}")

    if not args.dry_run:
        logger.info(f"Total files deleted: {total_deleted}")


if __name__ == '__main__':
    main()
