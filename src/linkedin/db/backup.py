"""
Database Backup Utilities

Backup and restore SQLite database.
For PostgreSQL, use pg_dump/pg_restore instead.
"""

import os
import shutil
import logging
from pathlib import Path
from datetime import datetime
from typing import Optional

logger = logging.getLogger(__name__)


def backup_database(
    db_path: str = None,
    backup_dir: str = None,
    backup_name: str = None
) -> Path:
    """
    Backup SQLite database.

    Args:
        db_path: Path to SQLite database file (default: project root)
        backup_dir: Directory to store backups (default: ./backups)
        backup_name: Name for backup file (default: timestamp-based)

    Returns:
        Path to backup file
    """
    # Default database path
    if not db_path:
        project_root = Path(__file__).parent.parent.parent.parent
        db_path = str(project_root / "linkedin_automation.db")

    db_path = Path(db_path)

    if not db_path.exists():
        raise FileNotFoundError(f"Database file not found: {db_path}")

    # Default backup directory
    if not backup_dir:
        backup_dir = Path(__file__).parent.parent.parent.parent / "backups"
    else:
        backup_dir = Path(backup_dir)

    backup_dir.mkdir(parents=True, exist_ok=True)

    # Default backup name with timestamp
    if not backup_name:
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        backup_name = f"linkedin_automation_{timestamp}.db"

    backup_path = backup_dir / backup_name

    # Copy database file
    logger.info(f"Backing up database: {db_path} -> {backup_path}")
    shutil.copy2(db_path, backup_path)

    logger.info(f"Backup completed: {backup_path}")
    logger.info(f"Backup size: {backup_path.stat().st_size / 1024:.2f} KB")

    return backup_path


def restore_database(
    backup_path: str,
    db_path: str = None,
    confirm: bool = True
) -> Path:
    """
    Restore SQLite database from backup.

    CAUTION: This will overwrite the current database!

    Args:
        backup_path: Path to backup file
        db_path: Path to restore to (default: project root)
        confirm: Require confirmation before restore (default: True)

    Returns:
        Path to restored database
    """
    backup_path = Path(backup_path)

    if not backup_path.exists():
        raise FileNotFoundError(f"Backup file not found: {backup_path}")

    # Default database path
    if not db_path:
        project_root = Path(__file__).parent.parent.parent.parent
        db_path = str(project_root / "linkedin_automation.db")

    db_path = Path(db_path)

    # Confirm before overwriting
    if confirm:
        if db_path.exists():
            logger.warning(f"This will OVERWRITE existing database: {db_path}")
            response = input("Type 'yes' to confirm: ")
            if response.lower() != "yes":
                logger.info("Restore aborted")
                raise ValueError("Restore aborted by user")

    # Backup current database before restore (safety)
    if db_path.exists():
        safety_backup = backup_database(
            db_path=str(db_path),
            backup_name=f"pre_restore_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.db"
        )
        logger.info(f"Created safety backup: {safety_backup}")

    # Restore from backup
    logger.info(f"Restoring database: {backup_path} -> {db_path}")
    shutil.copy2(backup_path, db_path)

    logger.info(f"Database restored successfully: {db_path}")

    return db_path


def list_backups(backup_dir: str = None) -> list:
    """
    List available backups.

    Args:
        backup_dir: Directory containing backups (default: ./backups)

    Returns:
        List of backup file paths sorted by modification time (newest first)
    """
    if not backup_dir:
        backup_dir = Path(__file__).parent.parent.parent.parent / "backups"
    else:
        backup_dir = Path(backup_dir)

    if not backup_dir.exists():
        logger.warning(f"Backup directory does not exist: {backup_dir}")
        return []

    # Find all .db files
    backups = list(backup_dir.glob("*.db"))

    # Sort by modification time (newest first)
    backups.sort(key=lambda p: p.stat().st_mtime, reverse=True)

    return backups


def cleanup_old_backups(
    backup_dir: str = None,
    keep_count: int = 10
) -> int:
    """
    Clean up old backups, keeping only the most recent ones.

    Args:
        backup_dir: Directory containing backups (default: ./backups)
        keep_count: Number of most recent backups to keep (default: 10)

    Returns:
        Number of backups deleted
    """
    backups = list_backups(backup_dir)

    if len(backups) <= keep_count:
        logger.info(f"No cleanup needed. {len(backups)} backups found, keeping {keep_count}")
        return 0

    # Delete old backups
    to_delete = backups[keep_count:]
    deleted_count = 0

    for backup in to_delete:
        logger.info(f"Deleting old backup: {backup}")
        backup.unlink()
        deleted_count += 1

    logger.info(f"Cleaned up {deleted_count} old backups")

    return deleted_count


if __name__ == "__main__":
    # Command-line usage
    import argparse

    parser = argparse.ArgumentParser(description="Backup/restore LinkedIn automation database")
    subparsers = parser.add_subparsers(dest="command", help="Command to execute")

    # Backup command
    backup_parser = subparsers.add_parser("backup", help="Backup database")
    backup_parser.add_argument("--db-path", help="Path to database file")
    backup_parser.add_argument("--backup-dir", help="Directory to store backups")
    backup_parser.add_argument("--name", help="Backup file name")

    # Restore command
    restore_parser = subparsers.add_parser("restore", help="Restore database from backup")
    restore_parser.add_argument("backup_file", help="Path to backup file")
    restore_parser.add_argument("--db-path", help="Path to restore to")
    restore_parser.add_argument("--no-confirm", action="store_true", help="Skip confirmation")

    # List command
    list_parser = subparsers.add_parser("list", help="List available backups")
    list_parser.add_argument("--backup-dir", help="Directory containing backups")

    # Cleanup command
    cleanup_parser = subparsers.add_parser("cleanup", help="Clean up old backups")
    cleanup_parser.add_argument("--backup-dir", help="Directory containing backups")
    cleanup_parser.add_argument("--keep", type=int, default=10, help="Number of backups to keep")

    args = parser.parse_args()

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    if args.command == "backup":
        backup_path = backup_database(
            db_path=args.db_path,
            backup_dir=args.backup_dir,
            backup_name=args.name
        )
        print(f"Backup created: {backup_path}")

    elif args.command == "restore":
        db_path = restore_database(
            backup_path=args.backup_file,
            db_path=args.db_path,
            confirm=not args.no_confirm
        )
        print(f"Database restored: {db_path}")

    elif args.command == "list":
        backups = list_backups(backup_dir=args.backup_dir)
        if backups:
            print(f"Found {len(backups)} backups:")
            for backup in backups:
                size_kb = backup.stat().st_size / 1024
                mtime = datetime.fromtimestamp(backup.stat().st_mtime)
                print(f"  {backup.name:50} {size_kb:10.2f} KB  {mtime}")
        else:
            print("No backups found")

    elif args.command == "cleanup":
        deleted = cleanup_old_backups(
            backup_dir=args.backup_dir,
            keep_count=args.keep
        )
        print(f"Deleted {deleted} old backups")

    else:
        parser.print_help()
