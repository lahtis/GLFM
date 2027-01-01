#!/usr/bin/env python3
# -*- coding: utf-8 -*-
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Download ISO 639 sources and generate Python modules into data/.
# Produces: iso_639_1.py, iso_639_2.py, iso_639_3.py,
#           iso_639_3_names.py, iso_639_3_macrolanguages.py,
#           iso_639_5.py
#
# URLs and settings are read from config (glfm.config / config.toml /
# environment variables). No hardcoded URLs.
#
# All outbound HTTP goes through glfm.utils.safe_http (vendored from SHL).
#

import logging
import os
import tempfile
import urllib.request
from pathlib import Path

from glfm.config import load_config
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.responses import read_complete_response
from glfm.utils.safe_http import safe_urlopen
from glfm.utils.safe_http_common import SafeHTTPError

log = logging.getLogger(__name__)

# Upper bound per ISO source (these are small files, <1 MB).
MAX_DOWNLOAD_BYTES = 10 * 1024 * 1024  # 10 MB

# Minimum plausible size for an ISO source file.
MIN_DOWNLOAD_BYTES = 500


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


def _atomic_write_text(path: Path, content: str) -> None:
    """Atomic text write."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def _get_source_config(config: dict, key: str) -> dict:
    """Return config['sources'][key] or raise OperationalError."""
    sources = config.get("sources", {})
    if key not in sources:
        raise OperationalError(
            f"Config: sources.{key} is missing",
            source=key,
            kind="invalid_response",
        )
    source: dict = sources[key]
    return source


def safe_download(
    url_key: str,
    config: dict,
    timeout: int | None = None,
    directory: Path | None = None,
) -> Path:
    """Download one source from config and save it to a directory.

    Args:
        url_key: config['sources'][key] — e.g. "iso_639_3"
        config: load_config() result
        timeout: overrides config['http']['timeout']
        directory: where to save the file (default: the data directory)
    """
    source = _get_source_config(config, url_key)
    url = source.get("url")
    if (
        url_key == "iso_639_5"
        and url in {
            "http://id.loc.gov/vocabulary/iso639-5.skos.rdf",
            "https://id.loc.gov/vocabulary/iso639-5.skos.rdf",
        }
    ):
        # Older config files point at the concept scheme, which contains
        # links to top concepts but not the complete code records.
        url = "https://id.loc.gov/vocabulary/iso639-5.tsv"
        log.info("Using the complete ISO 639-5 code-list TSV endpoint")
    if not url:
        raise OperationalError(
            f"Config: sources.{url_key}.url is missing",
            source=url_key,
            kind="invalid_response",
        )

    http = config.get("http", {})
    user_agent = http["user_agent"]
    timeout = timeout or http.get("timeout", 60)

    data_dir = directory or get_data_dir()
    suffix = ".tsv" if url_key == "iso_639_5" else ".tab"
    out = data_dir / f"{url_key}{suffix}"

    log.info("Downloading %s: %s", url_key, url)

    req = urllib.request.Request(
        url,
        headers={"User-Agent": user_agent},
    )

    try:
        with safe_urlopen(req, timeout=timeout) as resp:
            content = read_complete_response(resp, MAX_DOWNLOAD_BYTES)
    except SafeHTTPError as exc:
        raise _safe_http_to_operational(exc, source=url_key) from exc

    if len(content) < MIN_DOWNLOAD_BYTES:
        raise OperationalError(
            f"Downloaded file too small ({len(content)} bytes): {url_key}",
            source=url_key,
            kind="invalid_response",
        )

    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        with open(out, "wb") as f:
            f.write(content)
    except OSError as e:
        raise OperationalError(
            f"Could not write {out}: {e}",
            source="filesystem",
            kind="transport",
        ) from e

    log.info("Saved: %s (%.1f kB)", out, len(content) / 1024)
    return out


def _check_not_empty(data: dict) -> None:
    """Raise DataError if a source gave no records, such as an error page."""
    empty = [name for name, records in data.items() if not records]
    if empty:
        raise DataError(
            f"No records in the ISO sources: {', '.join(empty)}. "
            f"The old files were not changed.",
            source="iso_639",
        )


def generate_iso_modules() -> None:
    config = load_config()
    data_dir = get_data_dir()

    log.info("=== Downloading ISO sources ===")
    log.info("Data directory: %s", data_dir)

    from glfm.tools.parse_iso_files import parse_all_iso_files

    try:
        data_dir.mkdir(parents=True, exist_ok=True)
        staging = tempfile.TemporaryDirectory(dir=data_dir, prefix=".iso-")
    except OSError as e:
        raise OperationalError(
            f"Could not write to {data_dir}: {e}",
            source="filesystem",
            kind="transport",
        ) from e

    # The old files are replaced only when all new ones are usable.
    with staging as name:
        files = [
            safe_download(key, config, directory=Path(name))
            for key in (
                "iso_639_3",
                "iso_639_3_names",
                "iso_639_3_macrolanguages",
                "iso_639_5",
            )
        ]

        log.info("=== Parsing ISO files ===")
        try:
            data = parse_all_iso_files(*files)
        except UnicodeDecodeError as e:
            raise DataError(
                f"An ISO source is not UTF-8 text: {e}", source="iso_639"
            ) from e
        _check_not_empty(data)

        try:
            for file in files:
                file.replace(data_dir / file.name)
        except OSError as e:
            raise OperationalError(
                f"Could not write to {data_dir}: {e}",
                source="filesystem",
                kind="transport",
            ) from e

    log.info("=== Writing Python modules to data/ ===")

    modules = {
        "iso_639_1.py": f"iso_639_1 = {data['iso639_1']}\n",
        "iso_639_2.py": f"iso_639_2 = {data['iso639_2']}\n",
        "iso_639_3.py": f"iso_639_3 = {data['iso639_3']}\n",
        "iso_639_3_names.py": f"iso_639_3_names = {data['iso639_3_names']}\n",
        "iso_639_3_macrolanguages.py": (
            f"iso_639_3_macrolanguages = {data['iso639_3_macrolanguages']}\n"
        ),
        "iso_639_5.py": f"iso_639_5 = {data['iso639_5']}\n",
    }

    for name, content in modules.items():
        _atomic_write_text(data_dir / name, content)
        log.info("Written: %s", name)

    log.info("All ISO modules generated successfully.")


def main() -> int:
    configure_logging(
        format="%(levelname)s %(message)s",
    )

    try:
        generate_iso_modules()
    except OperationalError as exc:
        log.error("Source error: %s", exc)
        if exc.retryable:
            log.error("Error is temporary — try again later.")
        return 1
    except DataError as exc:
        log.error("Data error: %s", exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
