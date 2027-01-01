# src/glfm/tools/build_language_package.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Build language_files.zip, which has all files of the languages in one file.

These are the files that are not in the datasets, such as the alphabets and the
related languages. The package is made only if every file exists, so that nobody
gets a package from which something is missing. The same files always make the
same package, so its SHA-256 sum changes only if the data changes.
"""

import argparse
import hashlib
import io
import logging
import zipfile
import zlib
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

PACKAGE_FILENAME = "language_files.zip"

# The files of the package, and the modules that make them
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

# The time of every file in the package, the earliest that a zip file can have
FILE_TIME = (1980, 1, 1, 0, 0, 0)


def _read_file(path: Path) -> bytes:
    try:
        return path.read_bytes()
    except OSError as e:
        raise OperationalError(
            f"Could not read {path}: {e}", source="filesystem", kind="transport",
        ) from e


def build_language_package(data_dir: Path) -> bytes:
    """Return the package of the files in the data directory."""
    missing = [name for name in PACKAGE_FILES if not (data_dir / name).exists()]
    if missing:
        modules = dict.fromkeys(PACKAGE_FILES[name] for name in missing)
        raise OperationalError(
            f"Missing from {data_dir}: {', '.join(missing)}. Run first: "
            + ", ".join(f"python3 -m {module}" for module in modules),
            source="filesystem",
            kind="transport",
        )
    package = io.BytesIO()
    with zipfile.ZipFile(package, "w") as archive:
        for name in PACKAGE_FILES:
            path = data_dir / name
            if not read_json_object(path):
                raise DataError(f"{path} is empty", source=name)
            info = zipfile.ZipInfo(name, FILE_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            # The same on every operating system: a file that all can read
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, _read_file(path), compresslevel=9)
    return package.getvalue()


def find_package_errors(data_dir: Path) -> list[str]:
    """Tell if the package does not have the same data as the files."""
    path = data_dir / PACKAGE_FILENAME
    try:
        with zipfile.ZipFile(path) as archive:
            if sorted(archive.namelist()) != sorted(PACKAGE_FILES):
                return [f"{PACKAGE_FILENAME}: wrong files"]
            return [
                f"{PACKAGE_FILENAME}: {name} is not the same as the file. "
                f"Build the package again: python3 -m {__name__}"
                for name in PACKAGE_FILES
                if (data_dir / name).exists()
                and archive.read(name) != _read_file(data_dir / name)
            ]
    except (
        OSError, EOFError, RuntimeError, NotImplementedError,
        zipfile.BadZipFile, zlib.error, OperationalError,
    ) as exc:
        return [f"Could not read {path}: {exc}"]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            f"Build {PACKAGE_FILENAME}, which has all files of the languages "
            f"that are not in the datasets."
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
        log.error("The package was not built: %s", exc)
        return 1

    print(f"Done: {path}")
    print(f"Files: {len(PACKAGE_FILES)}")
    print(f"Size: {len(package) / 1000:,.1f} kB")
    print(f"SHA-256: {hashlib.sha256(package).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
