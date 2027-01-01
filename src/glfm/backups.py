# src/glfm/backups.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Copies of the database, made before a step replaces it."""

import logging
import re
import shutil
from datetime import datetime
from pathlib import Path

from glfm.errors import OperationalError

log = logging.getLogger(__name__)


def _remove_old(path: Path, backup_dir: Path, keep: int) -> None:
    """Remove the copies of the file, except those of the newest times."""
    pattern = re.compile(
        re.escape(path.stem) + r"\.(\d{8}-\d{6})"
        + re.escape(path.suffix) + r"(\.gz)?"
    )
    copies: dict[str, list[Path]] = {}
    try:
        for file in backup_dir.iterdir():
            if match := pattern.fullmatch(file.name):
                copies.setdefault(match[1], []).append(file)
        for stamp in sorted(copies, reverse=True)[keep:]:
            for file in copies[stamp]:
                file.unlink()
                log.info("Old backup removed: %s", file)
    except OSError as e:
        # The new copy is ready, so the caller can go on.
        log.warning("Could not remove old backups: %s", e)


def make_backup(path: Path, backup_dir: Path, keep: int) -> list[Path]:
    """Copy a JSON file and its gzipped version to the backup directory.

    The time is added to the names. Files that do not exist are left out.
    Then only the newest copies are kept, or all of them if keep is 0. The
    two files of the same time are one copy.
    Raises OperationalError if a copy fails, so that the caller does not
    replace the only copy of the data.
    """
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    copies = []
    for source in (path, path.with_suffix(path.suffix + ".gz")):
        if not source.exists():
            continue
        name = source.name.removeprefix(path.stem)
        target = backup_dir / f"{path.stem}.{stamp}{name}"
        tmp = target.with_suffix(target.suffix + ".tmp")
        try:
            backup_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, tmp)
            tmp.replace(target)
        except OSError as e:
            raise OperationalError(
                f"Could not back up {source}: {e}",
                source="filesystem",
                kind="transport",
            ) from e
        log.info("Backup written to %s", target)
        copies.append(target)
    if copies and keep:
        _remove_old(path, backup_dir, keep)
    return copies
