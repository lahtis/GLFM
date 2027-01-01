# src/glfm/iso_files.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""The ISO 639 files that the generate step writes and the build step reads."""

import json
import logging
from pathlib import Path

from glfm.errors import DataError

log = logging.getLogger(__name__)

# The names differ from those of the other tools that write ISO codes, because
# their files have another structure.
ISO_FILENAMES = {
    "iso_639_1": "iso_639_1_generated.json",
    "iso_639_2": "iso_639_2_generated.json",
    "iso_639_3": "iso_639_3_generated.json",
    "iso_639_3_names": "iso_639_3_names_generated.json",
    "iso_639_3_macrolanguages": "iso_639_3_macrolanguages_generated.json",
    "iso_639_5": "iso_639_5_generated.json",
}


def read_iso_file(data_dir: Path, name: str) -> dict | None:
    """Return the records of an ISO file, or None if the file is missing.

    Raises DataError if the file cannot be read.
    """
    path = data_dir / ISO_FILENAMES[name]
    if not path.exists():
        log.debug("ISO file missing: %s", path)
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise DataError(f"Could not read {path}: {e}", source=name) from e
    if not isinstance(data, dict):
        raise DataError(
            f"{path} should have an object, got {type(data).__name__}",
            source=name,
        )
    return data
