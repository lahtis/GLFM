# src/glfm/tools/validate_language_files.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Validate the files that have data of the languages outside the datasets.

The files are made by build_writing_status, build_language_formats and
build_related_languages. These steps are optional, so a missing file is not an
error, but it is told.
"""

import argparse
import logging
import re
import sys
from collections.abc import Callable
from pathlib import Path

from glfm.error_lists import read_json_object, report_errors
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
from glfm.tools.build_language_formats import SCRIPTS_FILENAME
from glfm.tools.merge_language_data import count_differences
from glfm.tools.validate_datasets import RESEARCH_FILENAME

log = logging.getLogger(__name__)

DIRECTIONS = ("ltr", "rtl", "")
# The start of the line that tells of a missing file
NOT_CHECKED = "Not checked:"

# A code of ISO 15924, such as Latn
SCRIPT_CODE = re.compile("[A-Z][a-z]{3}")
# The fields of a script that are true, false or null
SCRIPT_ANSWERS = ("has_case", "needs_ime", "breaks_between_letters")


def _check_writing(entry: dict) -> str:
    status, scripts = entry["writing_status"], entry["scripts_in_use"]
    if status not in ("written", "unwritten", ""):
        return f"unknown writing_status '{status}'"
    if (status == "written") != bool(scripts and not entry["sil_unwritten"]):
        return f"writing_status '{status}' does not agree with the sources"
    if status == "unwritten" and not entry["sil_unwritten"]:
        return "unwritten, although no source tells so"
    if entry["main_script"] and entry["main_script"] not in scripts:
        return "main_script is not in scripts_in_use"
    return ""


def _check_formats(entry: dict) -> str:
    if entry["text_direction"] not in DIRECTIONS:
        return f"unknown text_direction '{entry['text_direction']}'"
    if bool(entry["date_locale"]) != bool(entry["date_formats"]):
        return "date_locale and date_formats do not agree"
    return ""


def _check_names(entry: dict) -> str:
    if bool(entry["native_name"]) != bool(entry["name_locale"]):
        return "native_name and name_locale do not agree"
    return ""


def _check_regions(entry: dict) -> str:
    for locale, formats in entry.items():
        if not formats["date_formats"] and not formats["time_formats"]:
            return f"no formats in {locale}"
    return ""


def _check_default_locale(locale_field: str, field: str) -> Callable[[dict], str]:
    def check(entry: dict) -> str:
        locale = entry[locale_field]
        if locale and not entry[field][locale]:
            return f"no data in {locale}"
        return ""

    return check


def _check_related(entry: dict) -> str:
    if not isinstance(entry["region_language"], str):
        return "region_language is not text"
    related = entry["related_languages"]
    if related and not entry["lineage_of"]:
        return "relatives without a lineage"
    if len({item["lang"] for item in related}) != len(related):
        return "the same relative many times"
    # The most shared groups first, then the nearest. Unknown places are last.
    order = [
        (
            -item["shared_groups"], item["distance_km"] is None,
            item["distance_km"] or 0,
        )
        for item in related
    ]
    return "" if order == sorted(order) else "the relatives are not in order"


# The files, and what is checked in the entry of each language
CHECKS: dict[str, Callable[[dict], str]] = {
    WRITING_FILENAME: _check_writing,
    FORMATS_FILENAME: _check_formats,
    REGIONS_FILENAME: _check_regions,
    NAMES_FILENAME: _check_names,
    PLURALS_FILENAME: _check_default_locale("plural_locale", "plural_rules"),
    PUNCTUATION_FILENAME: _check_default_locale(
        "punctuation_locale", "punctuation"
    ),
    ALPHABETS_FILENAME: _check_default_locale("alphabet_locale", "alphabets"),
    RELATED_FILENAME: _check_related,
}


def validate_file(name: str, data: dict, languages: dict) -> list[str]:
    """Return the errors of one file. It must have exactly the languages."""
    errors = [
        f"{name}: {code} is missing" for code in languages if code not in data
    ]
    for code, entry in data.items():
        if code not in languages:
            errors.append(f"{name}: {code} is not a language of the database")
            continue
        try:
            problem = CHECKS[name](entry)
        except (KeyError, TypeError, AttributeError) as exc:
            problem = f"wrong structure: {exc!r}"
        if problem:
            errors.append(f"{name}: {code}: {problem}")
    return errors


def _compare_dates(formats: dict, regions: dict) -> list[str]:
    """The default dates must be the same in both files."""
    errors = []
    for code, entry in formats.items():
        try:
            locale = entry["date_locale"]
            if locale and (
                regions[code][locale]["date_formats"] != entry["date_formats"]
            ):
                errors.append(f"{code}: other dates in {REGIONS_FILENAME}")
        except (KeyError, TypeError):
            errors.append(f"{code}: no dates in {REGIONS_FILENAME}")
    return errors


def _find_unknown_relatives(related: dict, languages: dict) -> list[str]:
    """The relatives must be other languages of the database."""
    errors = []
    for code, entry in related.items():
        try:
            names = [item["lang"] for item in entry["related_languages"]]
            names += filter(None, (entry["lineage_of"], entry["region_language"]))
            unknown = sorted({name for name in names if name not in languages})
            if code in names[:len(entry["related_languages"])]:
                errors.append(f"{RELATED_FILENAME}: {code} is its own relative")
        except (KeyError, TypeError):
            continue  # validate_file has told about the wrong structure.
        if unknown:
            errors.append(
                f"{RELATED_FILENAME}: {code}: not in the database: "
                f"{', '.join(unknown)}"
            )
    return errors


def _check_script(code: str, item: object) -> str:
    if not SCRIPT_CODE.fullmatch(code):
        return "not a code of ISO 15924"
    if not isinstance(item, dict) or item.keys() != {"direction", *SCRIPT_ANSWERS}:
        return "wrong structure"
    if item["direction"] not in DIRECTIONS:
        return f"unknown direction {item['direction']!r}"
    for field in SCRIPT_ANSWERS:
        if item[field] is not None and not isinstance(item[field], bool):
            return f"{field} is {item[field]!r}"
    return ""


def validate_scripts(scripts: dict, languages: dict, formats: dict) -> list[str]:
    """Return the errors of scripts.json.

    The direction of a language must be that of its default script. A script
    that CLDR does not know is not in the file, which is not an error.
    """
    if not scripts:
        return [f"{SCRIPTS_FILENAME}: no scripts"]
    wrong = {
        code: problem for code, item in scripts.items()
        if (problem := _check_script(code, item))
    }
    errors = [
        f"{SCRIPTS_FILENAME}: {code}: {problem}" for code, problem in wrong.items()
    ]
    for code, entry in languages.items():
        script = entry.get("default_script")
        item = formats.get(code)
        if script not in scripts or script in wrong or not isinstance(item, dict):
            continue
        if item.get("text_direction") != scripts[script]["direction"]:
            errors.append(
                f"{SCRIPTS_FILENAME}: {script} has another direction than {code}"
            )
    return errors


def validate_files(data_dir: Path) -> list[str]:
    """Return the errors of all files in the data directory."""
    try:
        languages = read_json_object(data_dir / RESEARCH_FILENAME)
    except (OperationalError, DataError) as exc:
        return [str(exc)]
    errors, files = [], {}
    for name in CHECKS:
        path = data_dir / name
        if not path.exists():
            print(f"{NOT_CHECKED} {path} does not exist")
            continue
        log.info("Reading: %s", path)
        try:
            files[name] = read_json_object(path)
        except (OperationalError, DataError) as exc:
            errors.append(str(exc))
            continue
        errors += validate_file(name, files[name], languages)
    if FORMATS_FILENAME in files and REGIONS_FILENAME in files:
        errors += _compare_dates(
            files[FORMATS_FILENAME], files[REGIONS_FILENAME]
        )
    if RELATED_FILENAME in files:
        errors += _find_unknown_relatives(files[RELATED_FILENAME], languages)
    path = data_dir / SCRIPTS_FILENAME
    if path.exists():
        log.info("Reading: %s", path)
        try:
            scripts = read_json_object(path)
            errors += validate_scripts(
                scripts, languages, files.get(FORMATS_FILENAME, {})
            )
            files[SCRIPTS_FILENAME] = scripts
        except (OperationalError, DataError) as exc:
            errors.append(str(exc))
    else:
        print(f"{NOT_CHECKED} {path} does not exist")
    for name, data in files.items():
        if count := count_differences(languages, name, data):
            errors.append(
                f"{RESEARCH_FILENAME} does not have the data of {name} "
                f"({count} languages). Merge it: "
                f"glfm pipeline --only merge consumer"
            )
    return errors


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    data_dir = get_data_dir()
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Validate the files of the writing status, formats, names, plural "
            "rules, marks, alphabets, scripts and relatives."
        ),
    )
    parser.add_argument(
        "--errors", type=Path,
        default=data_dir / "validation" / "language_file_errors.json",
        help="File for the errors (default: %(default)s)",
    )
    args = parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s", stream=sys.stdout)
    return report_errors(
        args.errors, validate_files(data_dir), "Language files"
    )


if __name__ == "__main__":
    raise SystemExit(main())
