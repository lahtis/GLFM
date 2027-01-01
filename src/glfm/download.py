#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.2.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Download a data package to the current directory, or with --install to the
# directory of the datasets (paths.output_dir, by default ~/.local/share/glfm/),
# where glfm show reads it.
# Usage:
#     python3 -m glfm.download                    # consumer
#     python3 -m glfm.download --tier research    # research
#     python3 -m glfm.download --install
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


def _needs_download(
    output: Path, marker: Path, url: str, expected_sha256: str
) -> bool:
    """Tell whether the file is missing or from another address.

    A file that is the same as the published one is up to date, wherever it
    came from. Another file that was not downloaded, such as a dataset that the
    pipeline has built, is never replaced without --force.
    """
    if not output.exists():
        return True
    record = read_record(marker)
    if record.get("url") == url:
        log.info("Data already exists: %s", output)
        return False
    digest = hashlib.sha256(output.read_bytes()).hexdigest()
    if digest == expected_sha256.lower():
        log.info("The newest data is already here: %s", output)
        # Later versions of the data can then replace the file.
        write_record(marker, {"url": url, "sha256": digest})
        return False
    if record.get("sha256") == digest:
        log.info("The address has changed, downloading again: %s", output)
        return True
    log.warning(
        "Nothing was downloaded: %s is not the published file. It may be built "
        "on this computer. Use --force to replace it with %s",
        output, url,
    )
    return False


def _download_settings(tier: str) -> tuple[dict, dict, bool]:
    """Return the settings, those of the tier, and if they are the newest."""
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

    download_cfg = config["download"].get(tier)
    if not download_cfg:
        raise OperationalError(
            f"Config: download.{tier} is missing. Check config.toml.",
            source=f"download.{tier}",
            kind="invalid_response",
        )
    # The settings of this version can be older than a saved file.
    newest = (
        fetched
        or download_cfg["url"] != DEFAULT_CONFIG["download"][tier]["url"]
    )
    return config, download_cfg, newest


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

    config, download_cfg, newest = _download_settings(tier)
    output_dir = get_output_dir()
    output = output_dir / TIER_FILENAMES[tier]
    marker = output_dir / f".downloaded_{tier}"

    if not newest and not force and output.exists():
        log.warning("Could not check for new data. Keeping %s", output)
        return output_dir

    try:
        if not force and not _needs_download(
            output, marker, download_cfg["url"],
            download_cfg.get("sha256", ""),
        ):
            return output_dir
    except OSError as e:
        raise OperationalError(
            f"Could not check {output}: {e}",
            source="filesystem",
            kind="transport",
        ) from e

    data = _fetch_dataset(tier, download_cfg, config["http"]["user_agent"])
    try:
        _save_dataset(data, output_dir, tier, download_cfg["url"])
    except OSError as e:
        raise OperationalError(
            f"Could not write {output}: {e}",
            source="filesystem",
            kind="transport",
        ) from e
    log.info("Done (%s): %s (%.1f kB)", tier, output, len(data) / 1024)
    return output_dir


def download_here(force: bool = False, tier: str = "consumer") -> Path:
    """Download a data package to the current directory.

    glfm show does not read it there: download_data() saves the package for it.
    Another file with the same name is kept with .old at the end of its name.

    Args:
        force: download also if the newest file is here already
        tier: "consumer" or "research"

    Returns:
        Path to the file in the current directory
    """
    config, download_cfg, newest = _download_settings(tier)
    target = Path.cwd() / TIER_FILENAMES[tier]
    try:
        saved = target.read_bytes() if target.exists() else b""
        if saved and not force:
            if not newest:
                log.warning("Could not check for new data. Keeping %s", target)
                return target
            expected = download_cfg.get("sha256", "").lower()
            if hashlib.sha256(saved).hexdigest() == expected:
                log.info("The newest data is already here: %s", target)
                return target
        data = _fetch_dataset(tier, download_cfg, config["http"]["user_agent"])
        if saved and saved != data:
            old = target.with_name(target.name + ".old")
            target.replace(old)
            log.info("The earlier file is now %s", old)
        _write_file(data, target)
        log.info("Done (%s): %s", tier, target)
    except OSError as e:
        raise OperationalError(
            f"Could not save {target}: {e}",
            source="filesystem",
            kind="transport",
        ) from e
    return target


def _fetch_dataset(tier: str, download_cfg: dict, user_agent: str) -> bytes:
    """Return the published data from the main address or a mirror."""
    source = f"download.{tier}"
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
                url, headers={"User-Agent": user_agent}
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
    return data


def _write_file(data: bytes, output: Path) -> None:
    """Write the file atomically."""
    tmp = output.with_suffix(output.suffix + ".tmp")
    with open(tmp, "wb") as f:
        f.write(data)
        f.flush()
        os.fsync(f.fileno())
    tmp.replace(output)


def _save_dataset(data: bytes, output_dir: Path, tier: str, url: str) -> None:
    """Save the data, its reports and its address to the datasets."""
    output_dir.mkdir(parents=True, exist_ok=True)
    output = output_dir / TIER_FILENAMES[tier]
    _write_file(data, output)
    write_reports(data, output)
    # The main address also when the file came from a mirror, because the
    # mirrors have the same file.
    write_record(output_dir / f".downloaded_{tier}", {
        "url": url,
        "sha256": hashlib.sha256(data).hexdigest(),
    })


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    sizes = load_config()["download"]
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Download GLFM data to the current directory, or with --install "
            "to the directory where glfm show reads it."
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
        "--install", action="store_true",
        help=(
            "Save the data for glfm show to the directory of the datasets "
            "(default: ~/.local/share/glfm/)"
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
        if args.install:
            directory = download_data(force=args.force, tier=args.tier)
            output = directory / TIER_FILENAMES[args.tier]
        else:
            output = download_here(force=args.force, tier=args.tier)
    except OperationalError as exc:
        log.error("Download error: %s", exc)
        if exc.retryable:
            log.error("Error is temporary — try again later.")
        return 1
    except ValueError as exc:
        log.error("Invalid argument: %s", exc)
        return 1

    print()
    print(f"Data ({args.tier}): {output}")
    print(f"Size: {output.stat().st_size / 1024:.1f} kB")
    if not args.install:
        print("For glfm show, download the data with --install.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
