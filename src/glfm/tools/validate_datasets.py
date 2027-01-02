# src/glfm/tools/validate_datasets.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Validate the research and consumer datasets and their packed copies.

The validator checks the scripts and the tags, and that the consumer dataset has
the right languages with the data of the research dataset.
"""

import argparse
import logging
import sys
from collections import Counter
from collections.abc import Iterable
from itertools import zip_longest
from pathlib import Path

from glfm.error_lists import iter_json_object, read_json_object, report_errors
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.show import WRITING_FILENAME
from glfm.tools.all_language_tests import validate as validate_scripts
from glfm.tools.build_consumer_dataset import (
    CONSUMER_FILENAME,
    consumer_codes,
    consumer_entry,
    consumer_types,
    left_out_groups,
    load_unwritten,
)

log = logging.getLogger(__name__)

RESEARCH_FILENAME = "unified_languages.json"


def validate_research(languages: dict) -> list[str]:
    """Check the codes, tags and scripts of the research dataset."""
    errors = []
    for code, entry in languages.items():
        for field in ("id", "iso639_3"):
            if entry.get(field) != code:
                errors.append(f"{code}: {field} is {entry.get(field)!r}")
        if not entry.get("bcp47"):
            errors.append(f"{code}: no bcp47")
    tags = Counter(entry.get("bcp47") for entry in languages.values())
    errors += [
        f"{code}: bcp47 '{entry['bcp47']}' is also of another language"
        for code, entry in languages.items()
        if entry.get("bcp47") and tags[entry["bcp47"]] > 1
    ]
    errors += [
        f"{error['id']}: {error['type']} ({error['value']})"
        for error in validate_scripts(languages)[1]
    ]
    return errors


def validate_consumer(
    consumer: Iterable[tuple[str, dict]], research: dict, unwritten: set[str]
) -> list[str]:
    """Check that the consumer dataset agrees with the research dataset.

    The languages of the consumer dataset are read one at a time.
    """
    expected = consumer_codes(
        research, unwritten, left_out_groups(), consumer_types()
    )
    found, different = set(), set()
    for code, entry in consumer:
        found.add(code)
        if code in expected and entry != consumer_entry(research[code], expected):
            different.add(code)
    errors = [
        f"{code}: missing from the consumer dataset"
        for code in sorted(expected - found)
    ]
    errors += [
        f"{code}: must not be in the consumer dataset"
        for code in sorted(found - expected)
    ]
    errors += [
        f"{code}: the consumer dataset has other data than the research dataset"
        for code in sorted(different)
    ]
    return errors


def is_same_data(path: Path, packed: Path) -> bool:
    """Tell whether a packed dataset has the same languages in the same order."""
    return all(
        item == other for item, other in zip_longest(
            iter_json_object(path), iter_json_object(packed)
        )
    )


def validate_files(data_dir: Path) -> list[str]:
    """Return the errors of the datasets in the data directory."""
    errors = []
    readable = set()
    # Only the research dataset is in memory as a whole, and only once.
    for name in (RESEARCH_FILENAME, CONSUMER_FILENAME):
        try:
            log.info("Reading: %s", data_dir / name)
            for _item in iter_json_object(data_dir / name):
                pass
            readable.add(name)
            if not is_same_data(data_dir / name, data_dir / f"{name}.gz"):
                errors.append(f"{name}.gz has other data than {name}")
        except (OperationalError, DataError) as exc:
            errors.append(str(exc))
    try:
        if RESEARCH_FILENAME in readable:
            research = read_json_object(data_dir / RESEARCH_FILENAME)
            errors += validate_research(research)
            if CONSUMER_FILENAME in readable:
                errors += validate_consumer(
                    iter_json_object(data_dir / CONSUMER_FILENAME),
                    research,
                    load_unwritten(data_dir / WRITING_FILENAME),
                )
    except (OperationalError, DataError) as exc:
        errors.append(str(exc))
    except (KeyError, TypeError, AttributeError) as exc:
        errors.append(f"The structure of a dataset is wrong: {exc!r}")
    return errors


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    data_dir = get_data_dir()
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Validate the research and consumer datasets.",
    )
    parser.add_argument(
        "--errors", type=Path,
        default=data_dir / "validation" / "dataset_errors.json",
        help="File for the errors (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s", stream=sys.stdout)
    return report_errors(args.errors, validate_files(data_dir), "Datasets")


if __name__ == "__main__":
    raise SystemExit(main())
