#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 3.0.1
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Configuration loading: download.conf + config.toml + environment variables.
#

import copy
import logging
import os
import re
import tomllib
from pathlib import Path
from typing import Any

from glfm.errors import ConfigError
from glfm.utils.safe_http_common import GLFM_USER_AGENT

log = logging.getLogger(__name__)

# Version of the config structure (NOT the package version).
# Bump this when DEFAULT_CONFIG gains/removes/renames keys.
#
# History:
#   1 — initial: sources, download, http, paths, logging
#   2 — added nearest (distance_type, max_neighbors, decimals,
#       checkpoint_interval) and sources.wiktextract
#       (url, filename, timeout); download URLs -> v1.0.7
#   3 — added sources.iso_639_2 and sources.iso_639_1 (url);
#       env vars GLFM_ISO_639_2_URL, GLFM_ISO_639_1_URL
#   4 — added sources.iso_639_5 (url)
#   5 — added sources.glottolog
#   6 — added sources.glottolog.tree_url and csv_url
#   7 — added nearest.matrix_chunk_size
#   8 — added show.neighbors
#   9 — added show.matches
#   10 — added sources.cldr_package
#   11 — added sources.cldr.language_data_url
#   12 — added backups.keep
#   13 — added sources.iso_639_3.fallback_url
#   14 — added download_conf
#   15 — added sources.langtags and sources.linguameta
#   16 — added pos_stats
#   17 — added sources.cldr.aliases_url
CONFIG_VERSION = 23

# Addresses and sums of the published datasets. The file is in the package.
DOWNLOAD_CONF = Path(__file__).with_name("download.conf")


def parse_download_conf(text: str, source: str) -> dict[str, dict]:
    """Return the download settings, with the release in the addresses.

    Raises ConfigError, which names the source, if the text cannot be used.
    """
    try:
        conf = tomllib.loads(text)
        release = conf.pop("release")
        for dataset in conf.values():
            dataset["url"] = dataset["url"].replace("{release}", release)
            dataset["mirrors"] = {
                name: url.replace("{release}", release)
                for name, url in dataset.get("mirrors", {}).items()
            }
    except (ValueError, KeyError, TypeError, AttributeError) as e:
        raise ConfigError(
            f"Cannot use {source}: {type(e).__name__}: {e}"
        ) from e
    return conf


def read_download_conf(path: Path) -> dict[str, dict]:
    """Return the download settings of a file."""
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, ValueError) as e:
        raise ConfigError(f"Cannot read {path}: {e}") from e
    return parse_download_conf(text, str(path))


# Default configuration — overridden by config.toml and env vars
DEFAULT_CONFIG: dict[str, Any] = {
    "config_version": CONFIG_VERSION,
    "sources": {
        "iso_639_3": {
            "url": (
                "https://iso639-3.sil.org/sites/iso639-3/files/"
                "downloads/iso-639-3.tab"
            ),
            # For glfm.tools.build_iso_data, if url does not answer
            "fallback_url": (
                "https://raw.githubusercontent.com/haliaeetus/iso-639/"
                "master/data/iso-639-3.tab"
            ),
        },
        "iso_639_2": {
            "url": (
                "https://www.loc.gov/standards/iso639-2/"
                "ISO-639-2_utf-8.txt"
            ),
        },
        "iso_639_1": {
            "url": (
                "https://datahub.io/core/language-codes/r/"
                "language-codes.csv"
            ),
        },
        "iso_639_3_names": {
            "url": (
                "https://iso639-3.sil.org/sites/iso639-3/files/"
                "downloads/iso-639-3_Name_Index.tab"
            ),
        },
        "iso_639_3_macrolanguages": {
            "url": (
                "https://iso639-3.sil.org/sites/iso639-3/files/"
                "downloads/iso-639-3-macrolanguages.tab"
            ),
        },
        "iso_639_5": {
            "url": "https://id.loc.gov/vocabulary/iso639-5.tsv",
        },
        "cldr": {
            "version": "48.0.0",
            "url": (
                "https://raw.githubusercontent.com/unicode-org/"
                "cldr-json/48.0.0/cldr-json/cldr-core/supplemental/"
                "likelySubtags.json"
            ),
            "language_data_url": (
                "https://raw.githubusercontent.com/unicode-org/"
                "cldr-json/48.0.0/cldr-json/cldr-core/supplemental/"
                "languageData.json"
            ),
            "aliases_url": (
                "https://raw.githubusercontent.com/unicode-org/"
                "cldr-json/48.0.0/cldr-json/cldr-core/supplemental/"
                "aliases.json"
            ),
        },
        "cldr_package": {
            # All data of CLDR, for language_formats.json
            "url": (
                "https://github.com/unicode-org/cldr-json/releases/"
                "download/48.0.0/cldr-48.0.0-json-full.zip"
            ),
            "sha256": (
                "25ab2651a1a874dd62a727d3c213d7c6"
                "bf0fc269b09d2937f0499b82d99fa58e"
            ),
            "timeout": 300,
            "max_size_mb": 300,
        },
        "langtags": {
            # Languages that are not written, for writing_status.json
            "url": "https://ldml.api.sil.org/langtags.json",
            "timeout": 60,
            "max_size_mb": 50,
        },
        "linguameta": {
            # Scripts in which languages are written, for writing_status.json
            # The address has the commit, so the data does not change by itself.
            "url": (
                "https://codeload.github.com/google-research/url-nlp/zip/"
                "452a21ad3dae5668c06ceeac21ff073e1e40f9be"
            ),
            "timeout": 60,
            "max_size_mb": 100,
        },
        "wikidata": {
            "endpoint": "https://query.wikidata.org/sparql",
        },
        "glottolog": {
            "tree_url": (
                "https://zenodo.org/records/24104033/files/"
                "tree_glottolog_newick.txt?download=1"
            ),
            "csv_url": (
                "https://zenodo.org/records/24104033/files/"
                "glottolog_languoid.csv.zip?download=1"
            ),
        },
        "wiktextract": {
            # Wiktextract dump from kaikki.org (~3 GB compressed).
            # Extracted from the enwiktionary dump dated 2026-10-01.
            # Updated regularly (at least weekly).
            "url": (
                "https://kaikki.org/dictionary/"
                "raw-wiktextract-data.jsonl.gz"
            ),
            "filename": "raw-wiktextract-data.jsonl.gz",
            "timeout": 3600,
        },
    },
    "download": read_download_conf(DOWNLOAD_CONF),
    "download_conf": {
        # The newest download.conf, for glfm.download
        "url": (
            "https://codeberg.org/lahtis/GLFM/raw/branch/main/"
            "src/glfm/download.conf"
        ),
        "timeout": 30,
        "max_size_kb": 100,
        "mirrors": {
            "github": (
                "https://raw.githubusercontent.com/lahtis/GLFM/main/"
                "src/glfm/download.conf"
            ),
        },
    },
    "nearest": {
        "distance_type": "syntax_knn",
        "max_neighbors": 100,
        "decimals": [4, 6],
        "checkpoint_interval": 1000,
        "matrix_chunk_size": 128,
    },
    "consumer": {
        # Groups of Glottolog whose languages are not in the consumer dataset.
        # Separated by spaces. By default: Sign Language.
        "left_out_groups": "sign1238",
        # Types of the languages in the consumer dataset, as in ISO 639-3.
        # Separated by spaces. By default: living and constructed.
        "language_types": "L C",
    },
    "related": {
        # Relatives of each language in related_languages.json
        "max_languages": 20,
        # At least this many of them have a code of two letters, if the family
        # has so many. The missing ones are added to the end.
        "two_letter_languages": 3,
        # Groups of Glottolog that tell the kind of the languages, and not that
        # they are relatives. Separated by spaces. By default: Sign Language,
        # L1 Sign Language, Auxiliary Sign Systems and Pidgin Sign Language.
        "ignored_groups": "sign1238 deaf1237 auxi1235 pidg1253",
    },
    "pos_stats": {
        # At most this many processes. 0 means all cores.
        "workers": 8,
        "block_size_mb": 8,
    },
    "backups": {
        "keep": 10,
    },
    "show": {
        "neighbors": 5,
        "matches": 20,
    },
    "http": {
        # Has the version of GLFM
        "user_agent": GLFM_USER_AGENT,
        "timeout": 60,
    },
    "paths": {
        "cache_dir": "",
        "data_dir": "",
        "cache_dir_name": "glfm",
        "data_subdir": "data",
        # The finished datasets. Empty: output_dir_name in $XDG_DATA_HOME, or
        # else in ~/.local/share
        "output_dir": "",
        "output_dir_name": "glfm",
    },
    "logging": {
        "level": "INFO",
    },
}

# Environment variables -> config keys
ENV_MAP = {
    "GLFM_ISO_639_3_URL": ("sources", "iso_639_3", "url"),
    "GLFM_ISO_639_3_FALLBACK_URL": (
        "sources", "iso_639_3", "fallback_url"
    ),
    "GLFM_ISO_639_2_URL": ("sources", "iso_639_2", "url"),
    "GLFM_ISO_639_1_URL": ("sources", "iso_639_1", "url"),
    "GLFM_ISO_639_3_NAMES_URL": ("sources", "iso_639_3_names", "url"),
    "GLFM_ISO_639_3_MACRO_URL": (
        "sources", "iso_639_3_macrolanguages", "url"
    ),
    "GLFM_ISO_639_5_URL": ("sources", "iso_639_5", "url"),
    "GLFM_CLDR_VERSION": ("sources", "cldr", "version"),
    "GLFM_CLDR_URL": ("sources", "cldr", "url"),
    "GLFM_CLDR_LANGUAGE_DATA_URL": (
        "sources", "cldr", "language_data_url"
    ),
    "GLFM_CLDR_ALIASES_URL": ("sources", "cldr", "aliases_url"),
    "GLFM_CLDR_PACKAGE_URL": ("sources", "cldr_package", "url"),
    "GLFM_CLDR_PACKAGE_SHA256": ("sources", "cldr_package", "sha256"),
    "GLFM_LANGTAGS_URL": ("sources", "langtags", "url"),
    "GLFM_LINGUAMETA_URL": ("sources", "linguameta", "url"),
    "GLFM_WIKIDATA_ENDPOINT": ("sources", "wikidata", "endpoint"),
    "GLFM_GLOTTOLOG_TREE_URL": ("sources", "glottolog", "tree_url"),
    "GLFM_GLOTTOLOG_CSV_URL": ("sources", "glottolog", "csv_url"),
    "GLFM_WIKTEXTTRACT_URL": ("sources", "wiktextract", "url"),
    "GLFM_WIKTEXTTRACT_FILENAME": (
        "sources", "wiktextract", "filename"
    ),
    "GLFM_WIKTEXTTRACT_TIMEOUT": (
        "sources", "wiktextract", "timeout"
    ),
    "GLFM_DOWNLOAD_CONF_URL": ("download_conf", "url"),
    "GLFM_CONSUMER_URL": ("download", "consumer", "url"),
    "GLFM_CONSUMER_SHA256": ("download", "consumer", "sha256"),
    "GLFM_CONSUMER_TIMEOUT": ("download", "consumer", "timeout"),
    "GLFM_RESEARCH_URL": ("download", "research", "url"),
    "GLFM_RESEARCH_SHA256": ("download", "research", "sha256"),
    "GLFM_RESEARCH_TIMEOUT": ("download", "research", "timeout"),
    "GLFM_NEAREST_DISTANCE_TYPE": ("nearest", "distance_type"),
    "GLFM_NEAREST_MAX_NEIGHBORS": ("nearest", "max_neighbors"),
    "GLFM_NEAREST_DECIMALS": ("nearest", "decimals"),
    "GLFM_NEAREST_CHECKPOINT_INTERVAL": (
        "nearest", "checkpoint_interval"
    ),
    "GLFM_NEAREST_MATRIX_CHUNK_SIZE": (
        "nearest", "matrix_chunk_size"
    ),
    "GLFM_CONSUMER_LEFT_OUT_GROUPS": ("consumer", "left_out_groups"),
    "GLFM_CONSUMER_LANGUAGE_TYPES": ("consumer", "language_types"),
    "GLFM_RELATED_MAX_LANGUAGES": ("related", "max_languages"),
    "GLFM_RELATED_TWO_LETTER_LANGUAGES": ("related", "two_letter_languages"),
    "GLFM_RELATED_IGNORED_GROUPS": ("related", "ignored_groups"),
    "GLFM_POS_STATS_WORKERS": ("pos_stats", "workers"),
    "GLFM_BACKUPS_KEEP": ("backups", "keep"),
    "GLFM_SHOW_NEIGHBORS": ("show", "neighbors"),
    "GLFM_SHOW_MATCHES": ("show", "matches"),
    "GLFM_USER_AGENT": ("http", "user_agent"),
    "GLFM_HTTP_TIMEOUT": ("http", "timeout"),
    "GLFM_CACHE_DIR": ("paths", "cache_dir"),
    "GLFM_DATA_DIR": ("paths", "data_dir"),
    "GLFM_OUTPUT_DIR": ("paths", "output_dir"),
    "GLFM_LOG_LEVEL": ("logging", "level"),
}


# The warnings that have been given. The programs read the settings many times.
_warned: set[str] = set()


def _warn(message: str) -> None:
    """Give the same warning only once."""
    # configure_logging() turns the log off for the first reading.
    if log.disabled or message in _warned:
        return
    _warned.add(message)
    log.warning("%s", message)


def check_download_conf(conf: dict[str, dict], source: str) -> None:
    """Raise ConfigError if a dataset or a part of it is missing or wrong.

    Every dataset must have a sum, so that the file cannot turn the check off.
    """
    for tier, default in DEFAULT_CONFIG["download"].items():
        dataset = conf.get(tier, {})
        problems = [
            f"{key} {problem}" for key, value in default.items()
            if (problem := _find_problem(dataset.get(key), value))
        ]
        if not problems:
            if not re.fullmatch("[0-9a-fA-F]{64}", dataset["sha256"]):
                problems.append("sha256 must have 64 hexadecimal digits")
            urls = [dataset["url"], *dataset["mirrors"].values()]
            if not all(url.startswith("https://") for url in urls):
                problems.append("the addresses must begin with https://")
        if problems:
            raise ConfigError(
                f"Cannot use {source}: [{tier}]: {'; '.join(problems)}"
            )


def load_config(downloads: dict[str, dict] | None = None) -> dict:
    """
    Load configuration in the following order:

      1. DEFAULT_CONFIG (the defaults, and download.conf of the package)
      2. config.toml (repo root or ~/.config/glfm/config.toml)
      3. Environment variables (GLFM_*)

    A value of a wrong type causes a warning and is not used.

    downloads replaces the download settings of DEFAULT_CONFIG.

    Returns a deep copy - does not share state with DEFAULT_CONFIG.
    """
    config = copy.deepcopy(DEFAULT_CONFIG)
    if downloads is not None:
        config["download"] = copy.deepcopy(downloads)

    # 1. config.toml
    config_path = get_config_path()
    if config_path.exists():
        try:
            with open(config_path, "rb") as f:
                user_config = tomllib.load(f)
        except (OSError, ValueError) as e:
            _warn(f"Config error ({config_path}): {e}. Using the defaults.")
        else:
            _check_config_version(
                user_config.pop("config_version", None), config_path
            )
            _merge(config, user_config, str(config_path))
            log.info("Loaded config: %s", config_path)
    else:
        log.debug(
            "config.toml missing (%s), using defaults", config_path
        )

    # 2. Environment variables
    for env_key, path in ENV_MAP.items():
        if value := os.environ.get(env_key):
            section = config
            for key in path[:-1]:
                section = section[key]
            default = section[path[-1]]
            parsed = _parse_env_value(value, default)
            if problem := _find_problem(parsed, default):
                _warn(f"{env_key} {problem}. It is not used.")
                continue
            section[path[-1]] = parsed
            log.debug("Env: %s -> %s", env_key, ".".join(path))

    return config


def get_config_path() -> Path:
    """Return config.toml path."""
    if env := os.environ.get("GLFM_CONFIG"):
        return Path(env).expanduser().resolve()

    xdg = os.environ.get("XDG_CONFIG_HOME")
    if xdg:
        return Path(xdg) / "glfm" / "config.toml"

    return Path.home() / ".config" / "glfm" / "config.toml"


def _check_config_version(version: Any, config_path: Path) -> None:
    """Warn if config.toml is not of the structure of DEFAULT_CONFIG."""
    if version is None:
        _warn(
            f"config_version is missing from {config_path}. If the file fits "
            f"this version of GLFM, add: config_version = {CONFIG_VERSION}"
        )
    elif problem := _find_problem(version, CONFIG_VERSION):
        _warn(f"config_version in {config_path} {problem}.")
    elif version < CONFIG_VERSION:
        _warn(
            f"config.toml is from an older config version "
            f"(config_version={version}, current={CONFIG_VERSION}). "
            f"Missing keys will use defaults. "
            f"See config.toml in the GLFM repository for the latest "
            f"structure. (path: {config_path})"
        )
    elif version > CONFIG_VERSION:
        _warn(
            f"config.toml uses a newer config version "
            f"(config_version={version}, current={CONFIG_VERSION}). "
            f"Some settings may be ignored by this version of GLFM. "
            f"(path: {config_path})"
        )


def _find_problem(value: Any, default: object) -> str:
    """Tell why the value cannot replace the default, or return ""."""
    # In Python, bool is a kind of int.
    number = (
        isinstance(value, (int, float)) and not isinstance(value, bool)
    )
    if isinstance(default, dict):
        expected, right = "a section", isinstance(value, dict)
    elif isinstance(default, list):
        expected = "a list of whole numbers that are not negative"
        right = isinstance(value, list) and not any(
            _find_problem(item, 0) for item in value
        )
    elif isinstance(default, float):
        expected = "a number that is not negative"
        right = number and value >= 0
    elif isinstance(default, int):
        expected = "a whole number that is not negative"
        right = number and isinstance(value, int) and value >= 0
    else:
        expected, right = "text", isinstance(value, str)
    return "" if right else f"must be {expected}, and not {value!r}"


def _parse_env_value(value: str, default: object) -> object:
    """Change the text to the type of the default, if it is possible."""
    try:
        if isinstance(default, list):
            # "4,6" -> [4, 6]
            return [int(x.strip()) for x in value.split(",") if x.strip()]
        if isinstance(default, (int, float)):
            return type(default)(value)
    except ValueError:
        pass
    return value


def _merge(base: dict, override: dict, source: str, section: str = "") -> None:
    """Deep merge: the valid values of override replace those of base."""
    for key, value in override.items():
        name = f"{section}{key}"
        if key in base:
            default = base[key]
        elif section.endswith(".mirrors."):
            default = ""  # The names of the mirrors are free.
        else:
            # An unknown setting has no effect.
            base[key] = value
            continue
        if problem := _find_problem(value, default):
            _warn(f"{name} in {source} {problem}. It is not used.")
        elif isinstance(default, dict):
            _merge(default, value, source, f"{name}.")
        else:
            base[key] = value
