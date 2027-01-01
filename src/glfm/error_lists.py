# src/glfm/error_lists.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""The lists of errors that the validators write."""

from pathlib import Path

from glfm.errors import OperationalError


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
