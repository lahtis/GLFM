# src/glfm/download_records.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Remember where a file was downloaded from.

The record is a small JSON file. It tells whether the address in the settings
has changed after the download.
"""

import json
from pathlib import Path


def read_record(path: Path) -> dict:
    """Return the record, or an empty dict if there is no usable one."""
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return record if isinstance(record, dict) else {}


def write_record(path: Path, record: dict) -> None:
    """Write the record atomically."""
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)
