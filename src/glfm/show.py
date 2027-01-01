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
from glfm.paths import get_data_dir

log = logging.getLogger(__name__)

# The dataset with the most languages is used first.
TIER_ORDER = ("research", "consumer")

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
    data_dir = get_data_dir()
    for name in (tier,) if tier else TIER_ORDER:
        path = data_dir / TIER_FILENAMES[name]
        if path.exists():
            return path
    option = f" --tier {tier}" if tier else ""
    raise OperationalError(
        f"No dataset in {data_dir}. Download it first: glfm download{option}",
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


def format_language(languages: dict, code: str, neighbors: int) -> str:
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
    rows = [
        ("Tag", entry.get("bcp47")),
        ("ISO 639", ", ".join(value for value in codes if value)),
        ("Type", LANGUAGE_TYPES.get(language_type, language_type)),
        ("Script", entry.get("default_script")),
        ("Region", entry.get("default_region")),
        ("Family", family),
        ("Glottocode", entry.get("glottocode")),
        (
            "Fallback",
            _name(languages, fallback) if fallback and fallback != code else "",
        ),
    ]
    lines = [_name(languages, code)]
    lines += [f"  {label + ':':12}{value}" for label, value in rows if value]
    nearest = (entry.get("nearest_languages") or [])[:neighbors]
    if nearest:
        lines.append("  Nearest languages:")
        lines += [
            f"    {item['distance']:.4f}  {_name(languages, item['lang'])}"
            for item in nearest
        ]
    return "\n".join(lines)


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    settings = load_config()["show"]
    default_neighbors = settings["neighbors"]
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Show the data of a language.",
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
        help="Dataset (default: research if it exists, or else consumer)",
    )
    parser.add_argument(
        "--neighbors", "-n", type=int, default=None,
        help=(
            f"Number of nearest languages (default: {default_neighbors}, "
            f"or all with --json)"
        ),
    )
    parser.add_argument(
        "--json", action="store_true",
        help="Print all data of the language as JSON",
    )
    args = parser.parse_args(argv)
    if args.neighbors is not None and args.neighbors < 0:
        parser.error("--neighbors must be at least 0")

    configure_logging(format="%(levelname)s %(message)s")

    try:
        languages = load_dataset(find_dataset(args.tier))
    except (OperationalError, DataError) as exc:
        log.error("%s", exc)
        return 1

    # A name can have spaces: glfm show Northern Sami
    query = " ".join(args.language)
    found = find_languages(languages, query)
    if not found:
        print(f"Language not found: {query}", file=sys.stderr)
        # Only a list, even for one name: a program that gives an unknown code
        # must not get another language.
        similar = find_by_part(languages, query)
        if similar:
            print("Names that contain it:", file=sys.stderr)
            shown = similar[:max(settings["matches"], 0)]
            for code in shown:
                print(f"  {_name(languages, code)}", file=sys.stderr)
            if len(similar) > len(shown):
                print(
                    f"  and {len(similar) - len(shown)} more", file=sys.stderr
                )
        return 1
    if len(found) > 1:
        print(f"Several languages have the name {query}:", file=sys.stderr)
        for code in found:
            print(f"  {_name(languages, code)}", file=sys.stderr)
        return 1

    code = found[0]
    if args.json:
        entry = dict(languages[code])
        if args.neighbors is not None:
            nearest = entry.get("nearest_languages") or []
            entry["nearest_languages"] = nearest[:args.neighbors]
        print(json.dumps(entry, ensure_ascii=False, indent=2))
    else:
        count = (
            default_neighbors if args.neighbors is None else args.neighbors
        )
        print(format_language(languages, code, count))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
