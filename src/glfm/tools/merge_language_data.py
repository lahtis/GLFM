# src/glfm/tools/merge_language_data.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Merge the files of the languages into the research dataset.

The steps of the pipeline write new kinds of data, such as the alphabets and the
related languages, to files of their own. This step adds them to the entries of
the languages, so that the dataset has all data in one file. The consumer dataset
is made from it and gets the same fields. The other fields do not change.

A file that is missing or broken is left out with a warning, because the steps
that make the files are optional.
"""

import argparse
import logging
from pathlib import Path

from glfm.error_lists import read_json_object
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.show import (
    FILE_FIELDS,
    REGION_FORMATS_FIELD,
    REGIONS_FILENAME,
)
from glfm.tools.build_consumer_dataset import write_dataset
from glfm.tools.build_language_formats import SCRIPTS_FILENAME

log = logging.getLogger(__name__)

UNIFIED_FILENAME = "unified_languages.json"
SCRIPT_PROPERTIES_FIELD = "script_properties"

# The files that are merged, in the order of the new fields
MERGED_FILES = (*FILE_FIELDS, REGIONS_FILENAME, SCRIPTS_FILENAME)


def new_fields(name: str, data: dict, code: str, entry: dict) -> dict:
    """Return the fields that a language gets from the data of a file."""
    if name == SCRIPTS_FILENAME:
        # The keys of this file are scripts, so a language gets its own ones.
        return {SCRIPT_PROPERTIES_FIELD: {
            script: data[script]
            for script in entry.get("written_scripts") or [] if script in data
        }}
    item = data.get(code)
    if not isinstance(item, dict):
        return {}
    if name == REGIONS_FILENAME:
        # The keys of the item are locales.
        return {REGION_FORMATS_FIELD: item}
    return {field: item[field] for field in FILE_FIELDS[name] if field in item}


def merge_language_data(languages: dict, files: dict[str, dict]) -> dict:
    """Return the languages with the data of the files."""
    result = {}
    for code, entry in languages.items():
        result[code] = dict(entry)
        for name, data in files.items():
            result[code].update(new_fields(name, data, code, entry))
    return result


def count_differences(languages: dict, name: str, data: dict) -> int:
    """Return the number of languages that do not have the data of the file."""
    return sum(
        any(
            field not in entry or entry[field] != value
            for field, value in new_fields(name, data, code, entry).items()
        )
        for code, entry in languages.items()
    )


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            f"Merge the files of the languages into {UNIFIED_FILENAME}. Build "
            f"the consumer dataset after this."
        ),
    )
    parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s")

    data_dir = get_data_dir()
    path: Path = data_dir / UNIFIED_FILENAME
    packed = data_dir / f"{UNIFIED_FILENAME}.gz"
    files = {}
    try:
        languages = read_json_object(path)
        for name in MERGED_FILES:
            try:
                files[name] = read_json_object(data_dir / name)
            except (OperationalError, DataError) as exc:
                log.warning("%s is not merged: %s", name, exc)
        try:
            result = merge_language_data(languages, files)
        except (TypeError, ValueError, AttributeError) as exc:
            raise DataError(
                f"Wrong structure in {path}: {exc!r}", source=UNIFIED_FILENAME,
            ) from exc
        write_dataset(path, packed, result.items())
    except (OperationalError, DataError) as exc:
        log.error("The data was not merged: %s", exc)
        return 1

    print(f"Done: {path}")
    print(f"Languages: {len(result)}")
    print(f"Merged files: {len(files)}/{len(MERGED_FILES)}")
    print(f"Packed size: {packed.stat().st_size / 1000:,.1f} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
