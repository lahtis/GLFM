# src/glfm/tools/build_writing_status.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Build writing_status.json, which tells whether the languages are written.

There are two sources. langtags of SIL marks the languages that are not written,
and LinguaMeta of Google has the scripts in which the languages are written.
The scripts that Google has only assumed from the country are not used.
Neither of them knows all languages, and they do not always agree. The status
is therefore given only if one of them knows it and the other does not deny it.

The field `written` of unified_languages.json has another meaning: it tells that
the script of the language is known. The build step reads `main_script` from
this file for the languages whose script the other sources do not know.
"""

import argparse
import io
import json
import logging
import zipfile
import zlib
from collections import Counter
from collections.abc import Iterable
from pathlib import PurePosixPath

from glfm.config import load_config
from glfm.errors import DataError, OperationalError
from glfm.loaders.load_iso_639 import load_iso_639
from glfm.logic.decide_default_script import _is_valid_script
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.show import WRITING_FILENAME
from glfm.tools.build_language_formats import _download, _write_atomically

log = logging.getLogger(__name__)

SIL = "langtags"
GOOGLE = "linguameta"

# The code of ISO 15924 for languages that are not written
UNWRITTEN_SCRIPT = "Zxxx"

# The files of the languages in the package of LinguaMeta
LANGUAGE_FILES = "linguameta/data/*.json"
# The source of the scripts that Google has only guessed from the country
ASSUMED = "ASSUMED_BASED_ON_LOCALE"
# Scripts with these tags are not used for normal writing.
OTHER_USES = (
    "is_historical", "is_for_transliteration", "is_for_accessibility",
)


def _invalid(source: str, message: str) -> OperationalError:
    return OperationalError(message, source=source, kind="invalid_response")


def read_langtags(data: bytes) -> dict[str, bool]:
    """Tell for each language whether SIL marks it as not written.

    False means only that there is no mark. A language can have many tags, for
    example one for each script, and then all of them must have the mark.
    """
    try:
        items = json.loads(data)
    except ValueError as e:
        raise _invalid(SIL, f"The file is not JSON: {e}") from e
    if not isinstance(items, list):
        raise _invalid(SIL, "The file is not a list of language tags")
    marks: dict[str, list[bool]] = {}
    for item in items:
        # The items about the file itself have no language.
        if isinstance(item, dict) and (code := item.get("iso639_3")):
            marks.setdefault(code, []).append(
                item.get("unwritten") is True
                or item.get("script") == UNWRITTEN_SCRIPT
            )
    result = {code: all(values) for code, values in marks.items()}
    if not any(result.values()):
        raise _invalid(SIL, "The file does not mark any unwritten language")
    return result


def _scripts(language: dict) -> dict[str, bool]:
    """Return the scripts of a language that Google knows to be in use.

    The value tells whether Google marks the script as a main one.
    """
    scripts: dict[str, bool] = {}
    for item in language.get("language_script_locale", []):
        script = item.get("script", {})
        if script.get("source") == ASSUMED or (
            any(script.get(tag) for tag in OTHER_USES)
            and not script.get("is_canonical")
        ):
            continue
        code = script.get("iso_15924_code", "").capitalize()
        # An unknown script is xxxx.
        if code != "Xxxx" and _is_valid_script(code):
            # The mark can be missing in some of the countries.
            scripts[code] = (
                scripts.get(code, False) or script.get("is_canonical") is True
            )
    return scripts


def read_linguameta(
    package: bytes, max_bytes: int
) -> dict[str, dict[str, bool]]:
    """Return the scripts of each language, and whether they are main ones.

    A language can also have no scripts.
    """
    result: dict[str, dict[str, bool]] = {}
    try:
        with zipfile.ZipFile(io.BytesIO(package)) as archive:
            files = [
                item for item in archive.infolist()
                if PurePosixPath(item.filename).match(LANGUAGE_FILES)
            ]
            if sum(item.file_size for item in files) > max_bytes:
                raise _invalid(
                    GOOGLE, f"The files are larger than {max_bytes} bytes"
                )
            for item in files:
                language = json.loads(archive.read(item))
                # Some languages do not have an ISO 639-3 code.
                if code := language.get("iso_639_3_code"):
                    found = result.setdefault(code, {})
                    for script, is_main in _scripts(language).items():
                        found[script] = found.get(script, False) or is_main
    except (
        zipfile.BadZipFile, zlib.error, EOFError, ValueError, TypeError,
        AttributeError, NotImplementedError, RuntimeError,
    ) as e:
        raise _invalid(GOOGLE, f"The package cannot be used: {e}") from e
    if not any(result.values()):
        raise _invalid(GOOGLE, "The package has no scripts of languages")
    return result


def _main_script(scripts: dict[str, bool]) -> str:
    """Return the main script, or an empty string if it is not known.

    If Google marks many scripts as main ones, the first of them is used.
    """
    marked = [script for script, is_main in scripts.items() if is_main]
    if marked:
        return marked[0]
    return next(iter(scripts)) if len(scripts) == 1 else ""


def build_writing_status(
    languages: Iterable[str],
    sil: dict[str, bool],
    google: dict[str, dict[str, bool]],
) -> dict[str, dict]:
    """Return the status and the data of both sources for each language."""
    result = {}
    for code in languages:
        unwritten = sil.get(code)
        scripts = google.get(code, {})
        if scripts:
            status = "" if unwritten else "written"
        else:
            status = "unwritten" if unwritten else ""
        result[code] = {
            "writing_status": status,
            "sil_unwritten": unwritten,
            "scripts_in_use": list(scripts),
            "main_script": _main_script(scripts),
        }
    return result


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Build writing_status.json from langtags of SIL and LinguaMeta "
            "of Google."
        ),
    )
    parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s")

    path = get_data_dir() / WRITING_FILENAME
    try:
        config = load_config()
        languages = load_iso_639()
        files = {}
        for source in (SIL, GOOGLE):
            settings = config["sources"][source]
            log.info("Downloading %s: %s", source, settings["url"])
            files[source] = _download(
                settings["url"], config["http"]["user_agent"],
                settings["timeout"], settings["max_size_mb"] * 1024 * 1024,
                source=source,
            )
        result = build_writing_status(
            languages,
            read_langtags(files[SIL]),
            read_linguameta(
                files[GOOGLE],
                config["sources"][GOOGLE]["max_size_mb"] * 1024 * 1024,
            ),
        )
        _write_atomically(
            path, json.dumps(result, ensure_ascii=False, indent=2).encode("utf-8")
        )
    except (OperationalError, DataError) as exc:
        log.error("Writing status was not built: %s", exc)
        if getattr(exc, "retryable", False):
            log.error("Error is temporary — try again later.")
        return 1

    counts = Counter(item["writing_status"] for item in result.values())
    conflicts = sum(
        bool(item["sil_unwritten"] and item["scripts_in_use"])
        for item in result.values()
    )
    print(f"Done: {path}")
    print(f"Languages: {len(result)}")
    print(f"Written: {counts['written']}")
    print(f"Unwritten: {counts['unwritten']}")
    print(f"The sources disagree: {conflicts}")
    print(f"Not known: {counts[''] - conflicts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
