# src/glfm/tools/build_related_languages.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Build related_languages.json, which has the nearest relatives of the languages.

The relatives come from the family tree and the coordinates of Glottolog, which
are in the unified database. The languages that share the most groups of the
tree come first, and of these the one that is the nearest on the map. After the
nearest ones come some relatives that have a code of two letters, because
programs support them more often.

The main language of the region comes from CLDR. It is in a field of its own,
because it is usually not a relative.

Nothing is guessed: a language without relatives in the tree, such as Basque,
gets an empty list, also if it has neighbors on the map.
"""

import argparse
import json
import logging
import math
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path

from glfm.config import load_config
from glfm.error_lists import read_json_object
from glfm.errors import DataError, OperationalError
from glfm.loaders.load_cldr_likely_subtags import (
    load_cldr_likely_subtags,
    load_cldr_macrolanguages,
)
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.show import RELATED_FILENAME, WRITING_FILENAME
from glfm.tools.build_consumer_dataset import (
    consumer_codes,
    consumer_types,
    left_out_groups,
    load_unwritten,
)
from glfm.tools.build_language_formats import _write_atomically

log = logging.getLogger(__name__)

UNIFIED_FILENAME = "unified_languages.json"

# Mean radius of the Earth
EARTH_RADIUS_KM = 6371.0088

Place = tuple[float, float]


def distance_km(a: Place, b: Place) -> float:
    """Return the distance of two places along the surface of the Earth."""
    lat_a, lon_a, lat_b, lon_b = map(math.radians, (*a, *b))
    h = (
        math.sin((lat_b - lat_a) / 2) ** 2
        + math.cos(lat_a) * math.cos(lat_b) * math.sin((lon_b - lon_a) / 2) ** 2
    )
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(min(h, 1.0)))


def _codes_by_short(languages: dict) -> dict[str, str]:
    """Return the ISO 639-3 code of each ISO 639-1 code."""
    return {
        entry["iso639_1"]: code
        for code, entry in languages.items() if entry.get("iso639_1")
    }


def find_region_languages(
    languages: dict, likely_subtags: dict[str, str]
) -> dict[str, str]:
    """Return the main language of the region of each language.

    CLDR has a rule such as und-MX -> es-Latn-MX for the regions. The rule und is
    for the regions that have no rule of their own. A region with a number, such
    as 001, the world, has no main language.
    """
    by_short = _codes_by_short(languages)
    result = {}
    for code, entry in languages.items():
        region = entry.get("default_region") or ""
        if not region.isalpha():
            continue
        tag = likely_subtags.get(f"und-{region}") or likely_subtags.get("und", "")
        main_language = tag.split("-")[0]
        main_language = by_short.get(main_language, main_language)
        if main_language in languages:
            result[code] = main_language
    return result


def find_representatives(
    languages: dict, macrolanguages: dict[str, str]
) -> dict[str, str]:
    """Return the language whose place in the tree is used for each language.

    Glottolog does not have the macrolanguages. CLDR tells which language its
    data of a macrolanguage is for, such as Standard Estonian for Estonian. If
    there are many of them, none is chosen. Other languages are their own.
    """
    by_short = _codes_by_short(languages)
    members = defaultdict(list)
    for code, macro in macrolanguages.items():
        members[by_short.get(macro, macro)].append(code)

    def has_lineage(code: str) -> bool:
        entry = languages.get(code, {})
        return bool((entry.get("glottolog") or {}).get("lineage"))

    result = {}
    for code in languages:
        if has_lineage(code):
            result[code] = code
        elif len(members[code]) == 1 and has_lineage(members[code][0]):
            result[code] = members[code][0]
    return result


def build_related_languages(
    languages: dict,
    macrolanguages: dict[str, str],
    likely_subtags: dict[str, str],
    relatives: set[str],
    max_languages: int,
    two_letter_languages: int,
    ignored_groups: Iterable[str] = (),
) -> dict[str, dict]:
    """Return the nearest relatives and the region language of every language.

    If the nearest relatives have fewer than two_letter_languages languages with
    a code of two letters, the nearest of the other ones are added to the end.
    Only the languages in relatives are relatives of others. The ignored groups
    do not make languages relatives.
    """
    ignored = set(ignored_groups)
    region_languages = find_region_languages(languages, likely_subtags)
    sources = find_representatives(languages, macrolanguages)
    lineages: dict[str, list[str]] = {}
    places: dict[str, Place] = {}
    members = defaultdict(list)
    two_letter_members = defaultdict(list)
    for code, source in sources.items():
        facts = languages[source]["glottolog"]
        # The smallest group is first, and the family is last.
        lineages[code] = [g for g in facts["lineage"] if g not in ignored]
        latitude, longitude = facts.get("latitude"), facts.get("longitude")
        if latitude is not None and longitude is not None:
            places[code] = (float(latitude), float(longitude))
        if code in relatives:
            for group in lineages[code]:
                members[group].append(code)
                if languages[code].get("iso639_1"):
                    two_letter_members[group].append(code)

    def by_distance(code: str, others: list[str]) -> list[tuple[float, str]]:
        # The languages whose place is not known are last.
        return sorted(
            (
                distance_km(places[code], places[other])
                if code in places and other in places else math.inf,
                other,
            )
            for other in others
        )

    result = {}
    for code in languages:
        lineage = lineages.get(code, [])
        found: list[dict] = []
        two_letter = 0
        seen = {code}
        for depth, group in enumerate(lineage):
            full = len(found) >= max_languages
            if full and two_letter >= two_letter_languages:
                break
            pool = (two_letter_members if full else members)[group]
            new = [other for other in pool if other not in seen]
            seen.update(new)
            for km, other in by_distance(code, new):
                has_two_letters = bool(languages[other].get("iso639_1"))
                if len(found) >= max_languages and not (
                    has_two_letters and two_letter < two_letter_languages
                ):
                    continue
                two_letter += has_two_letters
                found.append({
                    "lang": other,
                    "group": group,
                    "shared_groups": len(lineage) - depth,
                    "distance_km": None if km == math.inf else round(km),
                })
        result[code] = {
            "lineage_of": sources.get(code, ""),
            "related_languages": found,
            "region_language": region_languages.get(code, ""),
        }
    return result


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Build related_languages.json, the nearest relatives of the "
            "languages, from the family tree and the coordinates of Glottolog."
        ),
    )
    parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s")

    data_dir = get_data_dir()
    path: Path = data_dir / RELATED_FILENAME
    try:
        config = load_config()
        settings = config["related"]
        try:
            languages = read_json_object(data_dir / UNIFIED_FILENAME)
            result = build_related_languages(
                languages,
                load_cldr_macrolanguages(config),
                load_cldr_likely_subtags(config),
                # Only the languages of the consumer dataset
                consumer_codes(
                    languages, load_unwritten(data_dir / WRITING_FILENAME),
                    left_out_groups(),
                    consumer_types(),
                ),
                settings["max_languages"],
                settings["two_letter_languages"],
                settings["ignored_groups"].split(),
            )
        except (KeyError, TypeError, ValueError, AttributeError) as exc:
            raise DataError(
                f"Wrong structure in {data_dir / UNIFIED_FILENAME}: {exc!r}",
                source=UNIFIED_FILENAME,
            ) from exc
        _write_atomically(
            path, json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")
        )
    except (OperationalError, DataError) as exc:
        log.error("Related languages were not built: %s", exc)
        if getattr(exc, "retryable", False):
            log.error("Error is temporary — try again later.")
        return 1

    related = sum(bool(item["related_languages"]) for item in result.values())
    print(f"Done: {path}")
    print(f"Languages: {len(result)}")
    print(f"With relatives: {related}")
    print(f"Without relatives: {len(result) - related}")
    regions = sum(bool(item["region_language"]) for item in result.values())
    print(f"With a region language: {regions}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
