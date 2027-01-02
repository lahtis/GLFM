# src/glfm/show.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Show the data of one language from a downloaded or built dataset."""

import argparse
import gzip
import json
import logging
import re
import sys
from pathlib import Path

from glfm.config import load_config
from glfm.download import TIER_FILENAMES
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir, get_output_dir

log = logging.getLogger(__name__)

# The dataset with the most languages is used first.
TIER_ORDER = ("research", "consumer")

# Text directions and date formats, the names of the languages in the
# languages themselves, and plural rules, from glfm.tools.build_language_formats
FORMATS_FILENAME = "language_formats.json"
NAMES_FILENAME = "language_names.json"
PLURALS_FILENAME = "plural_rules.json"
# Quotation and punctuation marks of every locale that has its own
PUNCTUATION_FILENAME = "punctuation.json"
# Letters of every locale that has its own
ALPHABETS_FILENAME = "alphabets.json"
# Whether the languages are written, from glfm.tools.build_writing_status
WRITING_FILENAME = "writing_status.json"
# Date and time formats of every locale of the languages
REGIONS_FILENAME = "region_formats.json"
# Nearest relatives, from glfm.tools.build_related_languages
RELATED_FILENAME = "related_languages.json"

# The fields of the languages in the files. They are also in the datasets, if
# glfm.tools.merge_language_data has merged the files into them.
FILE_FIELDS = {
    WRITING_FILENAME: (
        "writing_status", "sil_unwritten", "scripts_in_use", "main_script",
    ),
    FORMATS_FILENAME: (
        "text_direction", "date_locale", "date_formats", "date_numbers",
    ),
    NAMES_FILENAME: ("native_name", "name_locale"),
    PLURALS_FILENAME: ("plural_locale", "plural_rules"),
    PUNCTUATION_FILENAME: ("punctuation_locale", "punctuation"),
    ALPHABETS_FILENAME: ("alphabet_locale", "alphabets"),
    RELATED_FILENAME: ("lineage_of", "related_languages", "region_language"),
}
# The field of the datasets that has the data of REGIONS_FILENAME
REGION_FORMATS_FIELD = "region_formats"
# Fields that have the data of every locale. Only the default one is shown.
ALL_LOCALES_FIELDS = ("punctuation", "alphabets", REGION_FORMATS_FIELD)

DIRECTION_NAMES = {"ltr": "left to right", "rtl": "right to left"}

# A language with a script, a region or both: fi-FI, fi_FI, fi-Latn-FI
TAG_PATTERN = re.compile(
    r"([a-z]{2,3})(?=[-_])(?:[-_][a-z]{4})?(?:[-_](?:[a-z]{2}|[0-9]{3}))?"
)

# SIL Language_Type
LANGUAGE_TYPES = {
    "L": "living",
    "E": "extinct",
    "H": "historical",
    "A": "ancient",
    "C": "constructed",
    "S": "special",
}


def find_dataset(tier: str | None = None) -> Path:
    """Return the dataset of the tier, or the first one that exists."""
    output_dir = get_output_dir()
    for name in (tier,) if tier else TIER_ORDER:
        path = output_dir / TIER_FILENAMES[name]
        if path.exists():
            return path
    option = f" --tier {tier}" if tier else ""
    raise OperationalError(
        f"No dataset in {output_dir}. Download it first: "
        f"glfm download{option} --install",
        source="filesystem",
        kind="transport",
    )


def load_dataset(path: Path) -> dict:
    """Read a gzipped dataset."""
    try:
        with gzip.open(path, "rt", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, EOFError) as e:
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


def _load_entry(filename: str, code: str, entry: dict) -> dict | None:
    """Return the data of a language that an optional file has, or None.

    The data is taken from the entry of the dataset, if it has been merged there.
    """
    if filename == REGIONS_FILENAME:
        if isinstance(entry.get(REGION_FORMATS_FIELD), dict):
            return dict(entry[REGION_FORMATS_FIELD])
    elif all(field in entry for field in FILE_FIELDS[filename]):
        return {field: entry[field] for field in FILE_FIELDS[filename]}
    path = get_data_dir() / filename
    if not path.exists():
        return None
    try:
        return dict(
            json.loads(path.read_text(encoding="utf-8")).get(code, {})
        )
    except (OSError, ValueError, TypeError, AttributeError) as e:
        log.warning("Could not read %s: %s", path, e)
        return None


def load_formats(code: str, dataset_entry: dict | None = None) -> dict:
    """Return the data of a language that the steps write to their own files.

    It comes from the entry of the dataset, or else from the files. Both are
    optional. Without them, the result is empty.
    """
    dataset_entry = dataset_entry or {}
    result: dict = {}
    for filename in (
        FORMATS_FILENAME, NAMES_FILENAME, PLURALS_FILENAME, WRITING_FILENAME,
        RELATED_FILENAME,
    ):
        result.update(_load_entry(filename, code, dataset_entry) or {})
    regions = _load_entry(REGIONS_FILENAME, code, dataset_entry)
    if regions is not None:
        # The times are of the same locale as the dates.
        default = regions.get(result.get("date_locale", ""))
        default = default if isinstance(default, dict) else {}
        result["time_formats"] = default.get("time_formats", {})
        result["time_numbers"] = default.get("time_numbers", {})
        result["format_locales"] = list(regions)
    by_locale: tuple[tuple[str, str, str, dict], ...] = (
        (
            PUNCTUATION_FILENAME, "punctuation_locale", "punctuation",
            {"quotation_marks": {}, "punctuation_marks": ""},
        ),
        (
            ALPHABETS_FILENAME, "alphabet_locale", "alphabets",
            {"letters": "", "other_letters": "", "index_letters": ""},
        ),
    )
    for filename, locale_field, field, empty in by_locale:
        entry = _load_entry(filename, code, dataset_entry)
        if entry is None:
            continue
        # Only the default locale, because the letters can be thousands.
        locale = entry.get(locale_field, "")
        locales = entry.get(field)
        data = locales.get(locale) if isinstance(locales, dict) else None
        data = data if isinstance(data, dict) else {}
        result[locale_field] = locale
        for name, missing in empty.items():
            result[name] = data.get(name, missing)
    return result


def find_languages(languages: dict, query: str) -> list[str]:
    """Return the ISO 639-3 codes of the languages that match the query.

    The query is an ISO 639-3, 639-1 or 639-2 code, a Glottocode, a whole name
    or a language tag, in this order. Only a name can match more than one
    language. The script and the region of a tag do not affect the result.
    """
    wanted = query.strip().casefold()
    if not wanted:
        return []
    if wanted in languages:
        return [wanted]
    for fields in (
        ("iso639_1",),
        ("iso639_2B", "iso639_2T"),
        ("glottocode",),
        ("name", "official_name"),
    ):
        found = [
            code for code, entry in languages.items()
            if any(
                str(entry.get(field) or "").casefold() == wanted
                for field in fields
            )
        ]
        if found:
            return found
    if tag := TAG_PATTERN.fullmatch(wanted):
        language = tag[1]
        if language in languages:
            return [language]
        return [
            code for code, entry in languages.items()
            if entry.get("iso639_1") == language
        ]
    return []


def find_by_part(languages: dict, query: str) -> list[str]:
    """Return the codes of the languages whose name contains the query.

    The names in which a word starts with the query come first.
    """
    wanted = query.strip().casefold()
    if not wanted:
        return []
    word_start = re.compile(rf"\b{re.escape(wanted)}")
    found = []
    for code, entry in languages.items():
        names = [
            str(entry.get(field) or "").casefold()
            for field in ("name", "official_name")
        ]
        if any(wanted in name for name in names):
            starts = any(word_start.search(name) for name in names)
            found.append((not starts, names[0], code))
    return [code for _later, _name, code in sorted(found)]


def _name(languages: dict, code: str) -> str:
    name = languages.get(code, {}).get("name")
    return f"{name} ({code})" if name else code


def format_language(
    languages: dict, code: str, neighbors: int, formats: dict | None = None,
) -> str:
    """Return a summary of the language. Unknown facts are left out."""
    entry = languages[code]
    family = " / ".join(
        value for value in (entry.get("family"), entry.get("iso639_5")) if value
    )
    codes = dict.fromkeys(
        entry.get(field)
        for field in ("iso639_1", "iso639_2B", "iso639_2T", "iso639_3")
    )
    language_type = entry.get("language_type", "")
    fallback = entry.get("fallback")
    script = entry.get("default_script") or ""
    others = [s for s in entry.get("written_scripts") or [] if s != script]
    if script and others:
        script += f" (also {', '.join(others)})"
    formats = formats or {}
    direction = formats.get("text_direction", "")
    dates = formats.get("date_formats") or {}
    times = formats.get("time_formats") or {}
    plurals = (formats.get("plural_rules") or {}).get(
        formats.get("plural_locale"), {}
    )
    quotes = formats.get("quotation_marks") or {}
    rows = [
        ("Own name", formats.get("native_name")),
        ("Tag", entry.get("bcp47")),
        ("ISO 639", ", ".join(value for value in codes if value)),
        ("Type", LANGUAGE_TYPES.get(language_type, language_type)),
        ("Script", script),
        ("Writing", formats.get("writing_status")),
        ("Direction", DIRECTION_NAMES.get(direction, direction)),
        ("Region", entry.get("default_region")),
        ("Date", " | ".join(
            dict.fromkeys(
                dates[length] for length in ("short", "long")
                if dates.get(length)
            )
        )),
        ("Time", times.get("short")),
        ("Quotes", " ".join(
            f"{quotes[start]}\u2026{quotes[end]}"
            for start, end in (("start", "end"), ("inner_start", "inner_end"))
            if quotes.get(start) and quotes.get(end)
        )),
        ("Plurals", ", ".join(plurals.get("cardinal", {}))),
        ("Family", family),
        ("Glottocode", entry.get("glottocode")),
        (
            "Fallback",
            _name(languages, fallback) if fallback and fallback != code else "",
        ),
    ]
    lines = [_name(languages, code)]
    lines += [f"  {label + ':':12}{value}" for label, value in rows if value]
    related = (formats.get("related_languages") or [])[:neighbors]
    if related:
        lines.append("  Related languages:")
        lines += [f"    {_name(languages, item['lang'])}" for item in related]
    region_language = formats.get("region_language")
    if region_language and region_language != code:
        lines.append(f"  Region language: {_name(languages, region_language)}")
    return "\n".join(lines)


def _print_json(data: dict) -> None:
    print(json.dumps(data, ensure_ascii=False, indent=2))


def _report_no_result(
    languages: dict, query: str, codes: list[str], limit: int,
    error: str, as_json: bool,
) -> None:
    """Tell that the query did not give one language, and list the others.

    JSON goes to the standard output, and text to the standard error.
    """
    message = (
        f"Several languages have the name {query}"
        if error == "ambiguous" else f"Language not found: {query}"
    )
    shown = codes[:max(limit, 0)]
    if as_json:
        _print_json({
            "error": error,
            "message": message,
            "query": query,
            "matches": [
                {"code": code, "name": languages[code].get("name")}
                for code in shown
            ],
            "total_matches": len(codes),
        })
        return
    print(message, file=sys.stderr)
    if not codes:
        return
    if error == "not_found":
        print("Names that contain it:", file=sys.stderr)
    for code in shown:
        print(f"  {_name(languages, code)}", file=sys.stderr)
    if len(codes) > len(shown):
        print(f"  and {len(codes) - len(shown)} more", file=sys.stderr)


def main(
    argv: list[str] | None = None, prog: str | None = None,
    all_data: bool = False,
) -> int:
    """Run the command. With all_data, a found language is always JSON."""
    settings = load_config()["show"]
    default_neighbors = settings["neighbors"]
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Show all data of a language in the research dataset as JSON."
            if all_data else "Show the data of a language."
        ),
    )
    parser.add_argument(
        "language", nargs="+",
        help=(
            "ISO 639 code, language tag, Glottocode or English name "
            "(e.g. fi, fin, fi-Latn-FI, finn1318, Finnish)"
        ),
    )
    parser.add_argument(
        "--tier", "-t", choices=TIER_ORDER, default=None,
        help=(
            "Dataset (default: research)" if all_data
            else "Dataset (default: research if it exists, or else consumer)"
        ),
    )
    parser.add_argument(
        "--neighbors", "-n", type=int, default=None,
        help=(
            "Number of related languages (default: all)" if all_data
            else f"Number of related languages (default: {default_neighbors}, "
            f"or all with --json)"
        ),
    )
    parser.add_argument(
        "--json", action="store_true",
        help=(
            "Print the errors and the lists of languages as JSON too"
            if all_data else
            "Print all data of the language as JSON. Lists of languages and "
            "errors are JSON too, for programs and AI"
        ),
    )
    args = parser.parse_args(argv)
    if args.neighbors is not None and args.neighbors < 0:
        parser.error("--neighbors must be at least 0")

    configure_logging(format="%(levelname)s %(message)s")

    try:
        languages = load_dataset(find_dataset(args.tier))
    except (OperationalError, DataError) as exc:
        # str(exc) ends with the source, which looks like a part of the command.
        message = exc.args[0]
        if args.json:
            _print_json({"error": "dataset", "message": message})
        else:
            log.error("%s", message)
        return 1

    # A name can have spaces: glfm show Northern Sami
    query = " ".join(args.language)
    found = find_languages(languages, query)
    if len(found) != 1:
        # Similar names are only listed, even if there is one: a program that
        # gives an unknown code must not get another language.
        _report_no_result(
            languages, query, found or find_by_part(languages, query),
            settings["matches"], "ambiguous" if found else "not_found",
            args.json,
        )
        return 1

    code = found[0]
    formats = load_formats(code, languages[code])
    if args.json or all_data:
        entry = {
            **{
                field: value for field, value in languages[code].items()
                if field not in ALL_LOCALES_FIELDS
            },
            **formats,
        }
        if "related_languages" in entry:
            # A program that reads one language does not see the others.
            entry["related_languages"] = [
                {
                    "lang": item["lang"],
                    "iso639_1": (
                        languages.get(item["lang"], {}).get("iso639_1") or ""
                    ),
                    **item,
                }
                for item in entry["related_languages"][:args.neighbors]
            ]
        _print_json(entry)
    else:
        count = (
            default_neighbors if args.neighbors is None else args.neighbors
        )
        print(format_language(languages, code, count, formats))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
