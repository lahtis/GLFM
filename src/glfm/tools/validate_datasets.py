# src/glfm/tools/validate_datasets.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Validate the research and consumer datasets and their packed copies.

The validator checks the scripts, the tags and the nearest languages, and that
the consumer dataset has the right languages with the data of the research
dataset.
"""

import argparse
import logging
import sys
from collections import Counter
from pathlib import Path

from glfm.error_lists import read_json_object, report_errors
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


def validate_neighbors(languages: dict) -> list[str]:
    """Check the nearest languages, which are only in the research dataset."""
    errors = []
    for code, entry in languages.items():
        neighbors = entry.get("nearest_languages", [])
        codes = [item["lang"] for item in neighbors]
        distances = [item["distance"] for item in neighbors]
        if unknown := [c for c in codes if c not in languages]:
            errors.append(f"{code}: unknown nearest languages {unknown}")
        if code in codes:
            errors.append(f"{code}: is its own nearest language")
        if len(set(codes)) != len(codes):
            errors.append(f"{code}: repeated nearest languages")
        if distances != sorted(distances) or any(d < 0 for d in distances):
            errors.append(f"{code}: wrong order or distance of nearest languages")
        if codes and not entry.get("distance_type"):
            errors.append(f"{code}: nearest languages without distance_type")
    return errors


def validate_consumer(
    consumer: dict, research: dict, unwritten: set[str]
) -> list[str]:
    """Check that the consumer dataset agrees with the research dataset."""
    expected = consumer_codes(
        research, unwritten, left_out_groups(), consumer_types()
    )
    errors = [
        f"{code}: missing from the consumer dataset"
        for code in sorted(expected - consumer.keys())
    ]
    errors += [
        f"{code}: must not be in the consumer dataset"
        for code in sorted(consumer.keys() - expected)
    ]
    errors += [
        f"{code}: the consumer dataset has other data than the research dataset"
        for code in sorted(expected & consumer.keys())
        if consumer[code] != consumer_entry(research[code], expected)
    ]
    return errors


def validate_files(data_dir: Path) -> list[str]:
    """Return the errors of the datasets in the data directory."""
    errors = []
    datasets = {}
    for name in (RESEARCH_FILENAME, CONSUMER_FILENAME):
        try:
            log.info("Reading: %s", data_dir / name)
            datasets[name] = read_json_object(data_dir / name)
            if read_json_object(data_dir / f"{name}.gz") != datasets[name]:
                errors.append(f"{name}.gz has other data than {name}")
        except (OperationalError, DataError) as exc:
            errors.append(str(exc))
    research = datasets.get(RESEARCH_FILENAME)
    consumer = datasets.get(CONSUMER_FILENAME)
    try:
        if research is not None:
            errors += validate_research(research)
            errors += validate_neighbors(research)
        if research is not None and consumer is not None:
            errors += validate_consumer(
                consumer, research, load_unwritten(data_dir / WRITING_FILENAME)
            )
    except (KeyError, TypeError, AttributeError) as exc:
        errors.append(f"The structure of a dataset is wrong: {exc!r}")
    return errors


def main() -> int:
    data_dir = get_data_dir()
    parser = argparse.ArgumentParser(
        description="Validate the research and consumer datasets.",
    )
    parser.add_argument(
        "--errors", type=Path,
        default=data_dir / "validation" / "dataset_errors.json",
    )
    args = parser.parse_args()
    configure_logging(format="%(levelname)s %(message)s", stream=sys.stdout)
    return report_errors(args.errors, validate_files(data_dir), "Datasets")


if __name__ == "__main__":
    raise SystemExit(main())
