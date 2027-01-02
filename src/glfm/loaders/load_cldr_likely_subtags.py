#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Fetch and read CLDR likelySubtags, languageData and aliases.
# URL and version are read from config (glfm.config / config.toml / env).
#

import argparse
import gzip
import json
import logging
import urllib.request
from pathlib import Path

from glfm.config import load_config
from glfm.download_records import read_record, write_record
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.responses import read_complete_response
from glfm.utils.safe_http import safe_urlopen
from glfm.utils.safe_http_common import SafeHTTPError

log = logging.getLogger(__name__)

# The files are small (<1 MB compressed).
MAX_DOWNLOAD_BYTES = 10 * 1024 * 1024  # 10 MB


def _safe_http_to_operational(
    exc: SafeHTTPError,
    source: str,
) -> OperationalError:
    """Translate SafeHTTPError into a user-facing OperationalError."""
    retryable = (
        exc.kind in ("timeout", "transport")
        or (
            exc.status_code is not None
            and exc.status_code in (429, 500, 502, 503, 504)
        )
    )
    return OperationalError(
        str(exc),
        source=source,
        kind=exc.kind,
        status_code=exc.status_code,
        temporary=retryable,
        retryable=retryable,
    )


# The files that are read, and the settings that have their addresses
URL_SETTINGS = {
    "likelySubtags": "url",
    "languageData": "language_data_url",
    "aliases": "aliases_url",
}
# Where the data is in the files, if it is not under the name of the file
DATA_KEYS = {"aliases": ("metadata", "alias", "languageAlias")}


def _find_data(raw: dict, name: str) -> dict:
    """Return the data of a CLDR file, or an empty dict if it has none."""
    try:
        data = raw["supplemental"]
        for key in DATA_KEYS.get(name, (name,)):
            data = data[key]
    except (KeyError, TypeError):
        return {}
    return data if isinstance(data, dict) else {}


def _get_cldr_config(config: dict, name: str) -> dict:
    """Return CLDR config from a loaded config dict."""
    cldr = config.get("sources", {}).get("cldr", {})
    url_setting = URL_SETTINGS[name]
    if not cldr.get(url_setting):
        raise OperationalError(
            f"Config: sources.cldr.{url_setting} is missing. "
            f"Check config.toml and the GLFM_CLDR_* variables.",
            source="cldr",
            kind="invalid_response",
        )
    http = config.get("http", {})
    return {
        "version": cldr.get("version", "unknown"),
        "url": cldr[url_setting],
        "user_agent": http["user_agent"],
        "timeout": http.get("timeout", 60),
    }


def _cldr_local_file(name: str) -> Path:
    """Return the CLDR file path, e.g. data/cldr/likelySubtags.json.gz."""
    return get_data_dir() / "cldr" / f"{name}.json.gz"


def _cldr_record_file(name: str) -> Path:
    """Return the path of the record that tells the source of the file."""
    return get_data_dir() / "cldr" / f"{name}.source.json"


def _check_cldr_data(data: bytes, name: str = "likelySubtags") -> None:
    """Raise OperationalError if the data does not have the named part."""
    try:
        part = _find_data(json.loads(data), name)
    except ValueError:
        part = {}
    if not part:
        raise OperationalError(
            f"The downloaded file has no {name} data.",
            source="cldr",
            kind="invalid_response",
        )


def fetch_cldr_likely_subtags(
    config: dict,
    force: bool = False,
    name: str = "likelySubtags",
) -> Path:
    """Fetch a CLDR file, by default likelySubtags.json, and save it gzipped.

    URL and version are read from config. The file is downloaded if it is
    missing or if the URL or the version has changed. If the download fails,
    the old file is kept.

    Returns the path to the saved file.
    """
    cldr = _get_cldr_config(config, name)
    local_file = _cldr_local_file(name)

    record_file = _cldr_record_file(name)
    record = {"version": cldr["version"], "url": cldr["url"]}

    if (
        local_file.exists()
        and read_record(record_file) == record
        and not force
    ):
        log.info("CLDR data already exists: %s", local_file)
        return local_file

    log.info(
        "Downloading CLDR %s: %s", cldr["version"], cldr["url"]
    )

    req = urllib.request.Request(
        cldr["url"],
        headers={"User-Agent": cldr["user_agent"]},
    )

    try:
        with safe_urlopen(req, timeout=cldr["timeout"]) as resp:
            data = read_complete_response(resp, MAX_DOWNLOAD_BYTES)
    except SafeHTTPError as exc:
        raise _safe_http_to_operational(exc, source="cldr") from exc
    _check_cldr_data(data, name)

    try:
        local_file.parent.mkdir(parents=True, exist_ok=True)
        tmp = local_file.with_suffix(local_file.suffix + ".tmp")
        with gzip.open(tmp, "wb") as f:
            f.write(data)
            f.flush()
        tmp.replace(local_file)
        write_record(record_file, record)
    except OSError as e:
        raise OperationalError(
            f"Could not write {local_file}: {e}",
            source="filesystem",
            kind="transport",
        ) from e

    log.info(
        "Saved: %s (%.1f kB)",
        local_file, local_file.stat().st_size / 1024,
    )
    return local_file


def _load_cldr(config: dict, name: str) -> dict:
    """Read a CLDR file.

    Does NOT hit the network if the file exists and is from the URL and
    the version in the config (see fetch_cldr_likely_subtags).
    """
    local_file = fetch_cldr_likely_subtags(config, name=name)

    try:
        with gzip.open(local_file, "rt", encoding="utf-8") as f:
            raw = json.load(f)
    except (OSError, EOFError, ValueError) as e:
        raise DataError(
            f"Could not read {local_file}: {e}",
            source="cldr",
        ) from e

    data = _find_data(raw, name)
    if not data:
        raise DataError(
            f"CLDR file {local_file} does not contain {name} data",
            source="cldr",
        )

    log.info("Loaded %d CLDR %s rules", len(data), name)
    return data


def load_cldr_likely_subtags(config: dict) -> dict:
    """Read CLDR likelySubtags data.

    Returns a dict of the form: {"fi": "fi-Latn-FI", ...}
    (CLDR 48+ uses hyphens, not underscores.)
    """
    return _load_cldr(config, "likelySubtags")


def load_cldr_language_scripts(config: dict) -> dict[str, list[str]]:
    """Read the scripts of each language from CLDR languageData.

    The secondary scripts, such as historical ones, come last. Returns a
    dict of the form: {"az": ["Latn", "Arab", "Cyrl"], ...}
    """
    data = _load_cldr(config, "languageData")
    scripts: dict[str, list[str]] = {}
    for suffix in ("", "-alt-secondary"):
        for key, item in data.items():
            language, dash, rest = key.partition("-")
            if dash + rest == suffix:
                scripts.setdefault(language, []).extend(
                    item.get("_scripts", [])
                )
    return scripts


def load_cldr_macrolanguages(config: dict) -> dict[str, str]:
    """Read the macrolanguage codes that CLDR uses for single languages.

    Returns a dict of the form: {"ekk": "et", "cmn": "zh", ...}
    """
    return {
        code: item["_replacement"]
        for code, item in _load_cldr(config, "aliases").items()
        if item.get("_reason") == "macrolanguage" and item.get("_replacement")
    }


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    configure_logging(
        format="%(levelname)s %(message)s",
    )
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Fetch the CLDR files of the build step gzipped.",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Force re-download (ignore existing file)",
    )
    args = parser.parse_args(argv)

    try:
        config = load_config()
        paths = [
            fetch_cldr_likely_subtags(config, force=args.force, name=name)
            for name in URL_SETTINGS
        ]
    except OperationalError as exc:
        log.error("Source error: %s", exc)
        if exc.retryable:
            log.error("Error is temporary - try again later.")
        return 1
    except DataError as exc:
        log.error("Data error: %s", exc)
        return 1

    for path in paths:
        print(f"Done: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
