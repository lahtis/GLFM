# src/glfm/tools/build_language_formats.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Build the files of formats, names, plurals, marks and scripts from CLDR.

language_formats.json has the text directions and date formats of the languages,
region_formats.json the date and time formats of every locale of the languages,
language_names.json their names in the languages themselves, plural_rules.json
their plural rules, punctuation.json their quotation and punctuation marks,
alphabets.json their letters, and scripts.json the properties of the scripts.

The direction is the direction of the default script of the language. The date
formats are those of the CLDR locale of the language. The CLDR package is
downloaded only if its address has changed, and only the needed parts are saved.
"""

import argparse
import gzip
import hashlib
import io
import json
import logging
import os
import re
import urllib.request
import zipfile
import zlib
from pathlib import Path, PurePosixPath

from glfm.config import load_config
from glfm.download_records import read_record, write_record
from glfm.errors import DataError, OperationalError
from glfm.loaders.load_cldr_likely_subtags import load_cldr_macrolanguages
from glfm.logic.resolve_cldr_key import resolve_cldr_key
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.responses import read_complete_response
from glfm.show import (
    ALPHABETS_FILENAME,
    FORMATS_FILENAME,
    NAMES_FILENAME,
    PLURALS_FILENAME,
    PUNCTUATION_FILENAME,
    REGIONS_FILENAME,
    find_dataset,
    load_dataset,
)
from glfm.utils.safe_http import safe_urlopen
from glfm.utils.safe_http_common import SafeHTTPError

log = logging.getLogger(__name__)

SOURCE = "cldr_package"

# Increase this when the contents of the saved parts change.
PARTS_VERSION = 7

# Files of the CLDR package
SCRIPTS_FILE = ("cldr-core", "scriptMetadata.json")
LIKELY_FILE = ("cldr-core", "supplemental", "likelySubtags.json")
PARENTS_FILE = ("cldr-core", "supplemental", "parentLocales.json")
COVERAGE_FILE = ("cldr-core", "coverageLevels.json")
# The files of the plural rules, and the keys of the rules in them
PLURAL_FILES: dict[tuple[str, ...], str] = {
    ("cldr-core", "supplemental", "plurals.json"): "cardinal",
    ("cldr-core", "supplemental", "ordinals.json"): "ordinal",
}
DATES_DIRECTORY = ("cldr-dates-full", "main")
DATES_FILE = "ca-gregorian.json"
NAMES_DIRECTORY = ("cldr-localenames-full", "main")
NAMES_FILE = "languages.json"
# The files of the characters, and the keys of the data in them
MISC_DIRECTORY = ("cldr-misc-full", "main")
MISC_FILES = {"characters.json": "characters", "delimiters.json": "delimiters"}

# The names of the quotation marks in CLDR and in punctuation.json
QUOTATION_MARKS = {
    "quotationStart": "start",
    "quotationEnd": "end",
    "alternateQuotationStart": "inner_start",
    "alternateQuotationEnd": "inner_end",
}
# The names of the sets of letters in CLDR and in alphabets.json
LETTERS = {
    "exemplarCharacters": "letters",
    "auxiliary": "other_letters",
    "index": "index_letters",
}
# An item of a set of characters: a, {dz}, a-z, or one with a backslash
SET_ITEM = re.compile(
    r"\{(?P<text>(?:\\.|[^\\{}])+)\}"
    r"|(?P<first>\\u[0-9A-Fa-f]{4}|\\[^u]|[^\\{}\[\]])"
    r"(?:-(?P<last>\\u[0-9A-Fa-f]{4}|\\[^u]|[^\\{}\[\] ]))?",
    re.DOTALL,
)

# The locale whose data the other locales inherit
ROOT_LOCALE = "und"

LENGTHS = ("full", "long", "medium", "short")
DIRECTIONS = {"YES": "rtl", "NO": "ltr"}
ANSWERS = {"YES": True, "NO": False}

SCRIPTS_FILENAME = "scripts.json"


def _invalid(message: str) -> OperationalError:
    return OperationalError(message, source=SOURCE, kind="invalid_response")


def _script_properties(item: dict) -> dict:
    """Return the properties of a script. An unknown one is empty or None."""
    return {
        "direction": DIRECTIONS.get(item.get("rtl", ""), ""),
        "has_case": ANSWERS.get(item.get("hasCase", "")),
        "needs_ime": ANSWERS.get(item.get("ime", "")),
        "breaks_between_letters": ANSWERS.get(item.get("lbLetters", "")),
    }


def _formats(data: dict, locale: str, kind: str) -> dict:
    """Return the patterns of the locale, and their number systems if any.

    The kind is dateFormats or timeFormats.
    """
    calendar = data["main"][locale]["dates"]["calendars"]["gregorian"]
    patterns, numbers = {}, {}
    for length in LENGTHS:
        value = calendar[kind].get(length, "")
        # For example {"_value": "d/M/yy", "_numbers": "M=romanlow"}
        if isinstance(value, dict):
            numbers[length] = value.get("_numbers", "")
            value = value.get("_value", "")
        if value:
            patterns[length] = value
    return {"patterns": patterns, "numbers": numbers}


def _own_name(data: dict, locale: str) -> str:
    """Return the name of the language of the locale in the locale itself."""
    names = data["main"][locale]["localeDisplayNames"].get("languages", {})
    language = locale.split("-")[0]
    name: str = names.get(language, "")
    # CLDR can give the code in place of an unknown name.
    return "" if name == language else name


def _unescape(text: str) -> str:
    """Return the characters of text that can have \\u200C or \\-."""
    return re.sub(
        r"\\u([0-9A-Fa-f]{4})|\\(.)",
        lambda match: chr(int(match[1], 16)) if match[1] else match[2],
        text, flags=re.DOTALL,
    )


def _characters(text: str) -> str:
    """Return the items of a CLDR set of characters, separated by spaces."""
    if not (text.startswith("[") and text.endswith("]")):
        raise ValueError(f"Not a set of characters: {text[:50]!r}")
    items: list[str] = []
    at, end = 1, len(text) - 1
    while at < end:
        if text[at] == " ":
            at += 1
            continue
        match = SET_ITEM.match(text, at, end)
        if not match:
            raise ValueError(f"Unknown set of characters: {text[at:at + 50]!r}")
        if match["text"]:
            items.append(_unescape(match["text"]))
        else:
            first = _unescape(match["first"])
            last = _unescape(match["last"] or match["first"])
            items += map(chr, range(ord(first), ord(last) + 1))
        at = match.end()
    return " ".join(dict.fromkeys(items))


def _marks(
    misc: dict[str, dict], parents: dict, covered: set[str],
) -> dict[str, dict]:
    """Return the quotation and punctuation marks of each locale.

    Marks that are only inherited from the root are left out, unless CLDR has
    basic data for the locale.
    """
    def is_known(kind: str, locale: str, value: object, name: str = "") -> bool:
        root = misc[kind][ROOT_LOCALE]
        return value != (root[name] if name else root) or _is_covered(
            locale, parents, covered
        )

    result = {}
    for locale in misc["delimiters"].keys() & misc["characters"].keys():
        quotes = misc["delimiters"][locale]
        marks = misc["characters"][locale]["punctuation"]
        result[locale] = {
            "quotation_marks": {
                name: quotes[key] for key, name in QUOTATION_MARKS.items()
            } if is_known("delimiters", locale, quotes) else {},
            "punctuation_marks": _characters(marks) if is_known(
                "characters", locale, marks, "punctuation"
            ) else "",
        }
    return _without_repeats(result)


def _alphabets(characters: dict[str, dict]) -> dict[str, dict]:
    """Return the letters of each locale. The root has no letters."""
    return _without_repeats({
        locale: {
            name: _characters(sets.get(key, "[]"))
            for key, name in LETTERS.items()
        }
        for locale, sets in characters.items()
    })


def _without_repeats(locales: dict[str, dict]) -> dict[str, dict]:
    """Leave out the locales that have the same data as a more general one.

    For example, fi-FI is left out if it has the same data as fi.
    """
    result: dict[str, dict] = {}
    for locale in sorted(locales, key=lambda name: (name.count("-"), name)):
        general = locale.rpartition("-")[0]
        while general and general not in result:
            general = general.rpartition("-")[0]
        data = locales[locale]
        known = data != result[general] if general else any(data.values())
        if locale != ROOT_LOCALE and known:
            result[locale] = data
    return result


def _plural_rules(data: dict, kind: str) -> dict:
    """Return the rules of each locale without their examples.

    The kind is cardinal (1 day) or ordinal (1st day).
    """
    return {
        locale: {
            key.removeprefix("pluralRule-count-"): rule.split("@")[0].strip()
            for key, rule in rules.items()
        }
        for locale, rules in data["supplemental"][f"plurals-type-{kind}"].items()
    }


def _is_covered(locale: str, parents: dict, covered: set[str]) -> bool:
    """Tell whether CLDR has basic data for the locale or for its parents."""
    while locale and locale != ROOT_LOCALE:
        if locale in covered:
            return True
        locale = parents.get(locale, locale.rpartition("-")[0])
    return False


def read_package(package: bytes, max_bytes: int) -> dict:
    """Return the needed parts of the CLDR package, which is a zip file."""
    scripts, likely, locales, names = {}, {}, {}, {}
    times, parents, covered = {}, {}, set()
    plurals: dict[str, dict] = {}
    misc: dict[str, dict] = {key: {} for key in MISC_FILES.values()}
    try:
        with zipfile.ZipFile(io.BytesIO(package)) as archive:
            files = []
            for info in archive.infolist():
                parts = PurePosixPath(info.filename).parts
                if (
                    parts in (
                        SCRIPTS_FILE, LIKELY_FILE, PARENTS_FILE, COVERAGE_FILE,
                        *PLURAL_FILES,
                    )
                    or (parts[:2] == DATES_DIRECTORY
                        and parts[3:] == (DATES_FILE,))
                    or (parts[:2] == NAMES_DIRECTORY
                        and parts[3:] == (NAMES_FILE,))
                    or (parts[:2] == MISC_DIRECTORY
                        and len(parts) == 4 and parts[3] in MISC_FILES)
                ):
                    files.append((parts, info))
            if sum(info.file_size for _parts, info in files) > max_bytes:
                raise _invalid("The CLDR package is too large.")
            for parts, info in files:
                data = json.loads(archive.read(info))
                if parts == SCRIPTS_FILE:
                    scripts = {
                        script: _script_properties(item)
                        for script, item in data["scriptMetadata"].items()
                    }
                elif parts == LIKELY_FILE:
                    likely = data["supplemental"]["likelySubtags"]
                elif parts == PARENTS_FILE:
                    parents = data["supplemental"]["parentLocales"][
                        "parentLocale"
                    ]
                elif parts == COVERAGE_FILE:
                    covered = set(data["effectiveCoverageLevels"])
                elif kind := PLURAL_FILES.get(parts):
                    plurals[kind] = _plural_rules(data, kind)
                elif parts[:2] == DATES_DIRECTORY:
                    locale = parts[2]
                    locales[locale] = _formats(data, locale, "dateFormats")
                    times[locale] = _formats(data, locale, "timeFormats")
                elif parts[:2] == MISC_DIRECTORY:
                    key = MISC_FILES[parts[3]]
                    misc[key][parts[2]] = data["main"][parts[2]][key]
                elif name := _own_name(data, parts[2]):
                    names[parts[2]] = name
        marks = _marks(misc, parents, covered)
        alphabets = _alphabets(misc["characters"])
    except (
        zipfile.BadZipFile, zlib.error, EOFError, NotImplementedError,
        RuntimeError, ValueError, KeyError, TypeError, AttributeError,
    ) as e:
        raise _invalid(f"The CLDR package cannot be read: {e!r}") from e

    # Without the root locale, the inherited formats would not be noticed.
    root = locales.pop(ROOT_LOCALE, None)
    root_times = times.pop(ROOT_LOCALE, None)
    if not (
        scripts and likely and locales and names and root
        and parents and covered
        and plurals.get("cardinal") and plurals.get("ordinal")
        and marks and alphabets
    ):
        raise _invalid("The CLDR package does not have the needed files.")
    # A locale that has only the formats of the root has no data of its own.
    locales = {
        locale: formats for locale, formats in locales.items()
        if formats["patterns"] and formats != root
    }
    # The time formats of the root are also right for many languages, such as
    # German. They are used if CLDR has basic data for the language.
    times = {
        locale: formats for locale, formats in times.items()
        if formats["patterns"] and (
            formats != root_times or _is_covered(locale, parents, covered)
        )
    }
    return {
        "scripts": scripts, "likely": likely, "locales": locales,
        "names": names, "times": times, "plurals": plurals,
        "marks": marks, "alphabets": alphabets,
    }


def _write_atomically(path: Path, data: bytes) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def _download(
    url: str, user_agent: str, timeout: int, max_bytes: int,
    source: str = SOURCE,
) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": user_agent})
    try:
        with safe_urlopen(request, timeout=timeout) as response:
            return read_complete_response(response, max_bytes)
    except SafeHTTPError as e:
        retryable = (
            e.kind in ("timeout", "transport")
            or e.status_code in (429, 500, 502, 503, 504)
        )
        raise OperationalError(
            str(e),
            source=source,
            kind=e.kind,
            status_code=e.status_code,
            temporary=retryable,
            retryable=retryable,
        ) from e


def load_cldr_parts(config: dict, force: bool = False) -> dict:
    """Return the parts of the CLDR package, and download it if needed.

    If the download fails, the old file is kept.
    """
    settings = config["sources"][SOURCE]
    expected = settings["sha256"].lower()
    directory = get_data_dir() / "cldr"
    path = directory / "package_parts.json.gz"
    record_path = directory / "package_parts.source.json"
    record = {
        "url": settings["url"], "sha256": expected, "parts": PARTS_VERSION,
    }
    if not force and path.exists() and read_record(record_path) == record:
        log.info("CLDR package already read: %s", path)
        return load_dataset(path)

    log.info("Downloading the CLDR package: %s", settings["url"])
    max_bytes = settings["max_size_mb"] * 1024 * 1024
    package = _download(
        settings["url"], config["http"]["user_agent"],
        settings["timeout"], max_bytes,
    )
    if expected:
        digest = hashlib.sha256(package).hexdigest()
        if digest != expected:
            raise _invalid(
                f"SHA256 mismatch: got {digest}, expected {expected}. If you "
                f"changed sources.{SOURCE}.url, change sha256 too."
            )
    else:
        log.warning("No SHA256 configured for the CLDR package.")
    parts = read_package(package, max_bytes)
    _write_atomically(path, gzip.compress(json.dumps(parts).encode("utf-8")))
    try:
        write_record(record_path, record)
    except OSError as e:
        raise OperationalError(
            f"Could not write {record_path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e
    return parts


def _script_of(locale: str, likely: dict[str, str]) -> str:
    """Return the script that a CLDR locale is written in."""
    subtags = locale.split("-")
    for tag in (locale, likely.get(locale, ""), likely.get(subtags[0], "")):
        for subtag in tag.split("-")[1:]:
            if len(subtag) == 4 and subtag.isalpha():
                return subtag
    return ""


def _cldr_code(entry: dict, code: str) -> str:
    """Return the code that CLDR uses for a language."""
    return entry.get("cldr_code") or resolve_cldr_key(code, entry)


def add_cldr_codes(
    languages: dict, macrolanguages: dict[str, str], parts: dict,
) -> dict:
    """Return the languages with the field cldr_code where CLDR uses another code.

    CLDR can have the data of a language with the code of its macrolanguage.
    The code is used only if CLDR does not know the language with its own code
    and has data of the macrolanguage in the script of the language.
    """
    likely = parts["likely"]
    scripts: dict[str, set[str]] = {}
    for name in ("locales", "times", "marks", "alphabets"):
        for locale in parts[name]:
            scripts.setdefault(locale.split("-")[0], set()).add(
                _script_of(locale, likely)
            )
    result = {}
    for code, entry in languages.items():
        own = resolve_cldr_key(code, entry)
        other = macrolanguages.get(own, "")
        script = entry.get("default_script")
        if script and own not in likely and script in scripts.get(other, ()):
            entry = {**entry, "cldr_code": other}
        result[code] = entry
    return result


def find_locale(entry: dict, locales: dict, likely: dict) -> str:
    """Return the locale of a language in locales, or an empty string.

    A locale that is written in another script than the language is not used.
    """
    language = _cldr_code(entry, entry.get("id", ""))
    script = entry.get("default_script", "")
    region = entry.get("default_region", "")
    for subtags in (
        (language, script, region), (language, region), (language, script),
        (language,),
    ):
        locale = "-".join(subtag for subtag in subtags if subtag)
        if locale in locales and (
            not script or _script_of(locale, likely) == script
        ):
            return locale
    return ""


def build_language_formats(languages: dict, parts: dict) -> dict:
    """Return the direction and the date formats of every language."""
    result = {}
    for code, entry in languages.items():
        locale = find_locale(entry, parts["locales"], parts["likely"])
        formats = parts["locales"].get(locale, {})
        result[code] = {
            "text_direction": parts["scripts"].get(
                entry.get("default_script", ""), {}
            ).get("direction", ""),
            "date_locale": locale,
            "date_formats": formats.get("patterns", {}),
            "date_numbers": formats.get("numbers", {}),
        }
    return result


def build_language_names(languages: dict, parts: dict) -> dict:
    """Return the name of every language in the language itself."""
    result = {}
    for code, entry in languages.items():
        locale = find_locale(entry, parts["names"], parts["likely"])
        result[code] = {
            "native_name": parts["names"].get(locale, ""),
            "name_locale": locale,
        }
    return result


def build_region_formats(languages: dict, parts: dict) -> dict:
    """Return the date and time formats of every locale of each language."""
    dates, times = parts["locales"], parts["times"]
    empty: dict = {"patterns": {}, "numbers": {}}
    locales: dict[str, dict] = {}
    for locale in sorted(dates.keys() | times.keys()):
        date = dates.get(locale, empty)
        time = times.get(locale, empty)
        locales.setdefault(locale.split("-")[0], {})[locale] = {
            "date_formats": date["patterns"],
            "date_numbers": date["numbers"],
            "time_formats": time["patterns"],
            "time_numbers": time["numbers"],
        }
    return {
        code: locales.get(_cldr_code(entry, code), {})
        for code, entry in languages.items()
    }


def build_plural_rules(languages: dict, parts: dict) -> dict:
    """Return the plural rules of every locale of each language."""
    cardinal = parts["plurals"]["cardinal"]
    ordinal = parts["plurals"]["ordinal"]
    locales: dict[str, dict] = {}
    for locale in sorted(cardinal.keys() | ordinal.keys()):
        locales.setdefault(locale.split("-")[0], {})[locale] = {
            "cardinal": cardinal.get(locale, {}),
            "ordinal": ordinal.get(locale, {}),
        }
    result = {}
    for code, entry in languages.items():
        language = _cldr_code(entry, code)
        rules = locales.get(language, {})
        locale = find_locale(entry, rules, parts["likely"])
        if not locale and language in rules:
            # The rules of a language are for all scripts that have no others.
            locale = language
        result[code] = {"plural_locale": locale, "plural_rules": rules}
    return result


def _build_by_locale(
    languages: dict, parts: dict, name: str, locale_field: str, field: str,
) -> dict:
    """Return the locales of each language, and which one is the default.

    The default is for the default script and region of the language.
    """
    locales: dict[str, dict] = {}
    for locale in sorted(parts[name]):
        language = locale.split("-")[0]
        locales.setdefault(language, {})[locale] = parts[name][locale]
    result = {}
    for code, entry in languages.items():
        own = locales.get(_cldr_code(entry, code), {})
        known = {
            locale: data for locale, data in own.items() if any(data.values())
        }
        result[code] = {
            locale_field: find_locale(entry, known, parts["likely"]),
            field: own,
        }
    return result


def build_punctuation(languages: dict, parts: dict) -> dict:
    """Return the quotation and punctuation marks of each language."""
    return _build_by_locale(
        languages, parts, "marks", "punctuation_locale", "punctuation"
    )


def build_alphabets(languages: dict, parts: dict) -> dict:
    """Return the letters of each language."""
    return _build_by_locale(
        languages, parts, "alphabets", "alphabet_locale", "alphabets"
    )


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Build language_formats.json, region_formats.json, "
            "language_names.json, plural_rules.json, punctuation.json, "
            "alphabets.json and scripts.json from CLDR."
        ),
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Download the CLDR package again",
    )
    args = parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s")

    data_dir = get_data_dir()
    try:
        languages = load_dataset(find_dataset())
        config = load_config()
        parts = load_cldr_parts(config, force=args.force)
        # The name of a macrolanguage can be the name of a group of languages,
        # so it is not used for a single language.
        names = build_language_names(languages, parts)
        languages = add_cldr_codes(
            languages, load_cldr_macrolanguages(config), parts
        )
        result = build_language_formats(languages, parts)
        regions = build_region_formats(languages, parts)
        plurals = build_plural_rules(languages, parts)
        punctuation = build_punctuation(languages, parts)
        alphabets = build_alphabets(languages, parts)
        files = {
            FORMATS_FILENAME: result,
            REGIONS_FILENAME: regions,
            NAMES_FILENAME: names,
            PLURALS_FILENAME: plurals,
            PUNCTUATION_FILENAME: punctuation,
            ALPHABETS_FILENAME: alphabets,
            SCRIPTS_FILENAME: parts["scripts"],
        }
        for filename, data in files.items():
            _write_atomically(
                data_dir / filename,
                json.dumps(data, ensure_ascii=False, indent=2).encode("utf-8"),
            )
    except (OperationalError, DataError) as exc:
        log.error("Language formats were not built: %s", exc)
        if getattr(exc, "retryable", False):
            log.error("Error is temporary — try again later.")
        return 1

    directions = sum(bool(item["text_direction"]) for item in result.values())
    dates = sum(bool(item["date_formats"]) for item in result.values())
    for filename in files:
        print(f"Done: {data_dir / filename}")
    print(f"Languages: {len(result)}")
    print(f"With a text direction: {directions}")
    print(f"With date formats: {dates}")
    locales = [item for group in regions.values() for item in group.values()]
    print(f"Locales with date formats: "
          f"{sum(bool(item['date_formats']) for item in locales)}")
    print(f"Locales with time formats: "
          f"{sum(bool(item['time_formats']) for item in locales)}")
    own_names = sum(bool(item["native_name"]) for item in names.values())
    print(f"With an own name: {own_names}")
    with_rules = sum(bool(item["plural_locale"]) for item in plurals.values())
    print(f"With plural rules: {with_rules}")
    with_marks = sum(
        bool(item["punctuation_locale"]) for item in punctuation.values()
    )
    print(f"With quotation or punctuation marks: {with_marks}")
    with_letters = sum(
        bool(item["alphabet_locale"]) for item in alphabets.values()
    )
    print(f"With an alphabet: {with_letters}")
    print(f"Scripts: {len(parts['scripts'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
