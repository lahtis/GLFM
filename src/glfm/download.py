#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.2.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Download a data package to the directory of the datasets (paths.output_dir,
# by default ~/.local/share/glfm/).
# Usage:
#     python3 -m glfm.download                    # consumer
#     python3 -m glfm.download --tier research    # research
#     python3 -m glfm.download --force
#
# The addresses and sums of the data are in download.conf. The newest one is
# fetched from the repository. Without it, that of the package is used.
#
# All outbound HTTP goes through glfm.utils.safe_http (vendored from SHL).
#

import argparse
import gzip
import hashlib
import json
import logging
import os
import urllib.request
import zlib
from pathlib import Path

from glfm.config import (
    DEFAULT_CONFIG,
    check_download_conf,
    load_config,
    parse_download_conf,
)
from glfm.download_records import read_record, write_record
from glfm.errors import ConfigError, OperationalError
from glfm.logs import configure_logging
from glfm.packages import write_reports
from glfm.responses import read_complete_response
from glfm.utils.safe_http import safe_urlopen
from glfm.utils.safe_http_common import SafeHTTPError

log = logging.getLogger(__name__)

TIERS = ("consumer", "research")

# Filename for each tier (saved as-is, .gz)
TIER_FILENAMES = {
    "consumer": "languages_top20.json.gz",
    "research": "unified_languages.json.gz",
}

# Upper bound for a single download (safety net against runaway responses).
MAX_DOWNLOAD_BYTES = 100 * 1024 * 1024  # 100 MB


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
    temporary = retryable

    return OperationalError(
        str(exc),
        source=source,
        kind=exc.kind,
        status_code=exc.status_code,
        temporary=temporary,
        retryable=retryable,
    )


def _check_dataset(data: bytes, expected_sha256: str, source: str) -> None:
    """Raise OperationalError if the data is not a usable dataset."""
    problem = ""
    if expected_sha256:
        digest = hashlib.sha256(data).hexdigest()
        if digest != expected_sha256.lower():
            problem = (
                f"SHA256 mismatch: got {digest}, expected {expected_sha256}. "
                f"If you changed {source}.url, change sha256 too"
            )
    if not problem:
        try:
            languages = json.loads(gzip.decompress(data))
        except (OSError, EOFError, zlib.error, ValueError) as e:
            problem = f"The file is not gzipped JSON: {e}"
        else:
            if not isinstance(languages, dict) or not languages:
                problem = "The file has no languages"
    if problem:
        raise OperationalError(
            problem, source=source, kind="invalid_response"
        )


def fetch_download_conf(config: dict) -> dict[str, dict] | None:
    """Return the newest download settings from the repository of GLFM.

    Returns None if the address is empty. Raises OperationalError if no
    address gives a usable file.
    """
    settings = config["download_conf"]
    if not settings["url"]:
        return None
    for url in (settings["url"], *settings["mirrors"].values()):
        try:
            request = urllib.request.Request(
                url, headers={"User-Agent": config["http"]["user_agent"]}
            )
            with safe_urlopen(request, timeout=settings["timeout"]) as resp:
                text = read_complete_response(
                    resp, settings["max_size_kb"] * 1024
                ).decode("utf-8")
            conf = parse_download_conf(text, url)
            check_download_conf(conf, url)
        except (SafeHTTPError, ConfigError, OSError, ValueError) as e:
            log.warning("Could not get the download settings (%s): %s", url, e)
            continue
        log.info("Download settings: %s", url)
        return conf
    raise OperationalError(
        "No address gave the download settings.",
        source="download_conf",
        kind="transport",
        temporary=True,
        retryable=True,
    )


def _needs_download(output: Path, marker: Path, url: str) -> bool:
    """Tell whether the file is missing or from another address.

    A file that was not downloaded, such as a dataset that the pipeline has
    built, is never replaced without --force.
    """
    if not output.exists():
        return True
    record = read_record(marker)
    if record.get("url") == url:
        log.info("Data already exists: %s", output)
        return False
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    if record.get("sha256") == digest:
        log.info("The address has changed, downloading again: %s", output)
        return True
    log.warning(
        "%s was not replaced, because it may be built on this computer or "
        "downloaded with an older version of GLFM. Use --force to replace it "
        "with %s",
        output, url,
    )
    return False


def download_data(force: bool = False, tier: str = "consumer") -> Path:
    """
    Download a data package to the directory of the datasets.

    The directory is paths.output_dir, by default ~/.local/share/glfm/. The
    other programs read the datasets there. The validation reports in the
    package are written next to it.

    The file is saved as-is (.json.gz) — callers decompress it into
    memory when needed.

    Args:
        force: replace the file even if it is from the same address or was
            not downloaded
        tier: "consumer" or "research"

    Returns:
        Path to the directory of the file
    """
    from glfm.paths import get_output_dir

    if tier not in TIERS:
        raise ValueError(f"Unknown tier: {tier}. Choices: {TIERS}")

    config = load_config()
    fetched = True
    try:
        if downloads := fetch_download_conf(config):
            config = load_config(downloads)
    except OperationalError as e:
        fetched = False
        log.warning("%s Using those of this version of GLFM.", e)
    output_dir = get_output_dir()
    filename = TIER_FILENAMES[tier]
    output = output_dir / filename
    marker = output_dir / f".downloaded_{tier}"
    source = f"download.{tier}"

    # Get tier-specific config
    download_cfg = config["download"].get(tier)
    if not download_cfg:
        raise OperationalError(
            f"Config: download.{tier} is missing. Check config.toml.",
            source=source,
            kind="invalid_response",
        )

    # The settings of this version can be older than the saved file.
    if (
        not fetched and not force and output.exists()
        and download_cfg["url"] == DEFAULT_CONFIG["download"][tier]["url"]
    ):
        log.warning("Could not check for new data. Keeping %s", output)
        return output_dir

    try:
        if not force and not _needs_download(
            output, marker, download_cfg["url"]
        ):
            return output_dir
    except OSError as e:
        raise OperationalError(
            f"Could not read {output}: {e}",
            source="filesystem",
            kind="transport",
        ) from e

    # Try primary URL, then mirrors
    urls = [download_cfg["url"]]
    for _name, url in download_cfg.get("mirrors", {}).items():
        if url != download_cfg["url"]:
            urls.append(url)

    expected_sha256 = download_cfg.get("sha256", "")
    data: bytes | None = None
    last_error: OperationalError | None = None

    for url in urls:
        try:
            log.info("Downloading (%s): %s", tier, url)
            request = urllib.request.Request(
                url, headers={"User-Agent": config["http"]["user_agent"]}
            )
            with safe_urlopen(
                request, timeout=download_cfg["timeout"]
            ) as resp:
                answer = read_complete_response(resp, MAX_DOWNLOAD_BYTES)
            log.info("Downloaded (%s): %.1f kB", tier, len(answer) / 1024)
            _check_dataset(answer, expected_sha256, source)
            data = answer
            break
        except OperationalError as e:
            last_error = e
            log.warning("Unusable file (%s): %s", url, e)
            continue
        except SafeHTTPError as e:
            last_error = _safe_http_to_operational(e, source=source)
            log.warning(
                "Download failed (%s): [%s] %s",
                url, e.kind, e,
            )
            continue
        except OSError as e:
            # safe_urlopen wraps network errors into SafeHTTPError,
            # but catch OSError for disk/permission errors just in case.
            last_error = OperationalError(
                str(e),
                source=source,
                kind="transport",
                temporary=True,
                retryable=True,
            )
            log.warning("Download failed (%s): %s", url, e)
            continue

    if data is None:
        if last_error is not None:
            raise last_error
        raise OperationalError(
            "All downloads failed.",
            source=source,
            kind="transport",
        )

    if expected_sha256:
        log.info("SHA256 verified (%s)", tier)
    else:
        # Security-relevant: the content was checked only for its format.
        log.warning(
            "No SHA256 configured for %s — download integrity NOT verified. "
            "Set download.%s.sha256 in config.toml for production use.",
            tier, tier,
        )

    # Save as-is (.json.gz) — do NOT extract, do NOT delete output_dir
    output_dir.mkdir(parents=True, exist_ok=True)

    tmp = output.with_suffix(output.suffix + ".tmp")
    try:
        with open(tmp, "wb") as f:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(output)
        write_reports(data, output)
        # The main address also when the file came from a mirror, because the
        # mirrors have the same file.
        write_record(marker, {
            "url": download_cfg["url"],
            "sha256": hashlib.sha256(data).hexdigest(),
        })
    except OSError as e:
        raise OperationalError(
            f"Could not write {output}: {e}",
            source="filesystem",
            kind="transport",
        ) from e

    log.info("Done (%s): %s (%.1f kB)", tier, output, len(data) / 1024)
    return output_dir


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    sizes = load_config()["download"]
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Download GLFM data to the directory of the datasets "
            "(default: ~/.local/share/glfm/)."
        ),
    )
    parser.add_argument(
        "--tier", choices=TIERS, default="consumer",
        help=(
            f"Data package: consumer ({sizes['consumer']['size_kt']} kB) "
            f"or research ({sizes['research']['size_mb']} MB)"
        ),
    )
    parser.add_argument(
        "--force", action="store_true",
        help="Force re-download",
    )
    args = parser.parse_args(argv)

    configure_logging(
        format="%(levelname)s %(message)s",
    )

    try:
        path = download_data(force=args.force, tier=args.tier)
    except OperationalError as exc:
        log.error("Download error: %s", exc)
        if exc.retryable:
            log.error("Error is temporary — try again later.")
        return 1
    except ValueError as exc:
        log.error("Invalid argument: %s", exc)
        return 1

    # Report only the downloaded file's size, not the whole cache.
    filename = TIER_FILENAMES[args.tier]
    output = path / filename
    if output.exists():
        size_kt = output.stat().st_size / 1024
        print()
        print(f"Data ({args.tier}): {output}")
        print(f"Size: {size_kt:.1f} kB")
    else:
        print(f"Data ({args.tier}): {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
