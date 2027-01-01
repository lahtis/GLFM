# src/glfm/error_lists.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""The lists of errors that the validators write."""

import gzip
import json
import logging
import os
import zlib
from pathlib import Path

from glfm.errors import DataError, OperationalError

log = logging.getLogger(__name__)

# Errors that a validator prints. All of them are in the list.
SHOWN_ERRORS = 10


def remove_error_list(path: Path) -> None:
    """Remove the list of an earlier run, when there are no errors now."""
    try:
        path.unlink(missing_ok=True)
    except OSError as e:
        raise OperationalError(
            f"Could not remove the old list of errors {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def report_errors(path: Path, errors: list[str], name: str) -> int:
    """Write the list of errors and print the result of a validator.

    Without errors, the old list is removed. Returns the exit status.
    """
    try:
        if not errors:
            remove_error_list(path)
            print(f"{name} validation OK")
            return 0
        write_error_list(path, errors)
    except OperationalError as exc:
        log.error("%s", exc)
        return 1
    print(f"{name} validation FAILED, see {path}")
    for error in errors[:SHOWN_ERRORS]:
        print("  ", error)
    if len(errors) > SHOWN_ERRORS:
        print(f"  ... and {len(errors) - SHOWN_ERRORS} more")
    return 1


def write_error_list(path: Path, errors: list[str]) -> None:
    """Write the list of errors of a validator atomically."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(errors, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def read_json_object(path: Path) -> dict:
    """Read a file, also a gzipped one, that has a JSON object."""
    try:
        content = path.read_bytes()
        if path.suffix == ".gz":
            content = gzip.decompress(content)
        data = json.loads(content)
    except (OSError, EOFError, zlib.error) as e:
        raise OperationalError(
            f"Could not read {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e
    except ValueError as e:
        raise DataError(f"Invalid JSON in {path}: {e}", source=path.name) from e
    if not isinstance(data, dict):
        raise DataError(f"Expected a JSON object in {path}", source=path.name)
    return data
