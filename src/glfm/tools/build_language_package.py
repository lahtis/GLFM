# src/glfm/tools/build_language_package.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Build language_data.json.gz, which has the data of the languages in one file.

The data is that of the files that are not in the datasets, such as the alphabets
and the related languages. Each of them is a part of the new file, with the name
of the file as its key. The file is made only if every part exists, so that nobody
gets a file from which something is missing. The same data always makes the same
file, so its SHA-256 sum changes only if the data changes.
"""

import argparse
import gzip
import hashlib
import json
import logging
from pathlib import Path

from glfm.error_lists import read_json_object
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.show import (
    ALPHABETS_FILENAME,
    FORMATS_FILENAME,
    NAMES_FILENAME,
    PLURALS_FILENAME,
    PUNCTUATION_FILENAME,
    REGIONS_FILENAME,
    RELATED_FILENAME,
    WRITING_FILENAME,
)
from glfm.tools.build_language_formats import (
    SCRIPTS_FILENAME,
    _write_atomically,
)

log = logging.getLogger(__name__)

PACKAGE_FILENAME = "language_data.json.gz"

# The files whose data is in the package, and the modules that make them
PACKAGE_FILES = {
    WRITING_FILENAME: "glfm.tools.build_writing_status",
    FORMATS_FILENAME: "glfm.tools.build_language_formats",
    REGIONS_FILENAME: "glfm.tools.build_language_formats",
    NAMES_FILENAME: "glfm.tools.build_language_formats",
    PLURALS_FILENAME: "glfm.tools.build_language_formats",
    PUNCTUATION_FILENAME: "glfm.tools.build_language_formats",
    ALPHABETS_FILENAME: "glfm.tools.build_language_formats",
    SCRIPTS_FILENAME: "glfm.tools.build_language_formats",
    RELATED_FILENAME: "glfm.tools.build_related_languages",
}


def _part_name(filename: str) -> str:
    """Return the key of the data of a file, e.g. alphabets."""
    return filename.removesuffix(".json")


def build_language_package(data_dir: Path) -> bytes:
    """Return the packed data of the files in the data directory."""
    missing = [name for name in PACKAGE_FILES if not (data_dir / name).exists()]
    if missing:
        modules = dict.fromkeys(PACKAGE_FILES[name] for name in missing)
        raise OperationalError(
            f"Missing from {data_dir}: {', '.join(missing)}. Run first: "
            + ", ".join(f"python3 -m {module}" for module in modules),
            source="filesystem",
            kind="transport",
        )
    parts = {}
    for name in PACKAGE_FILES:
        parts[_part_name(name)] = read_json_object(data_dir / name)
        if not parts[_part_name(name)]:
            raise DataError(f"{data_dir / name} is empty", source=name)
    text = json.dumps(parts, ensure_ascii=False, separators=(",", ":"))
    # Without the time, the same data makes the same file.
    return gzip.compress(text.encode("utf-8"), mtime=0)


def find_package_errors(data_dir: Path) -> list[str]:
    """Tell if the package does not have the same data as the files."""
    try:
        parts = read_json_object(data_dir / PACKAGE_FILENAME)
        if parts.keys() != {_part_name(name) for name in PACKAGE_FILES}:
            return [f"{PACKAGE_FILENAME}: wrong parts"]
        return [
            f"{PACKAGE_FILENAME}: {_part_name(name)} is not the same as in "
            f"{name}. Build it again: python3 -m {__name__}"
            for name in PACKAGE_FILES
            if (data_dir / name).exists()
            and parts[_part_name(name)] != read_json_object(data_dir / name)
        ]
    except (OperationalError, DataError) as exc:
        return [str(exc)]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            f"Build {PACKAGE_FILENAME}, which has the data of the languages "
            f"that is not in the datasets in one file."
        ),
    )
    parser.parse_args()
    configure_logging(format="%(levelname)s %(message)s")

    data_dir = get_data_dir()
    path = data_dir / PACKAGE_FILENAME
    try:
        package = build_language_package(data_dir)
        _write_atomically(path, package)
    except (OperationalError, DataError) as exc:
        log.error("The packed file was not built: %s", exc)
        return 1

    print(f"Done: {path}")
    print(f"Parts: {len(PACKAGE_FILES)}")
    print(f"Size: {len(package) / 1000:,.1f} kB")
    print(f"SHA-256: {hashlib.sha256(package).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
