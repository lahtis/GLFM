#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#

import os
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=1)
def _get_cache_dir_cached() -> Path:
    """Internal: resolve cache dir once and cache it."""
    from glfm.config import load_config

    config = load_config()

    if cache_dir := config["paths"]["cache_dir"]:
        return Path(cache_dir).expanduser().resolve()

    name: str = config["paths"]["cache_dir_name"]
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        return Path(xdg) / name

    return Path.home() / ".cache" / name


def get_cache_dir() -> Path:
    """User cache (downloadable data)."""
    return _get_cache_dir_cached()


@lru_cache(maxsize=1)
def _get_data_dir_cached() -> Path:
    """Internal: resolve data dir once and cache it."""
    from glfm.config import load_config

    config = load_config()

    if data_dir := config["paths"]["data_dir"]:
        return Path(data_dir).expanduser().resolve()

    subdir: str = config["paths"]["data_subdir"]
    return get_cache_dir() / subdir


def get_data_dir() -> Path:
    """Downloadable data (iso_639_3, glottolog, cldr, ...)."""
    return _get_data_dir_cached()


def get_output_dir() -> Path:
    """The finished datasets, which the other programs read.

    They are not in the cache, because it can be emptied, and not in the
    directory of the program, because it can be read-only.
    """
    from glfm.config import load_config

    paths = load_config()["paths"]
    if output_dir := paths["output_dir"]:
        return Path(output_dir).expanduser().resolve()
    xdg = os.environ.get("XDG_DATA_HOME")
    root = Path(xdg) if xdg else Path.home() / ".local" / "share"
    name: str = paths["output_dir_name"]
    return root / name


def get_wiktextract_path() -> Path:
    """The Wiktextract dump, named by sources.wiktextract.filename."""
    from glfm.config import load_config

    filename: str = load_config()["sources"]["wiktextract"]["filename"]
    return get_data_dir() / filename


def get_bundled_data_dir() -> Path:
    """Bundled data (override_scripts, uralic_languages)."""
    return Path(__file__).resolve().parent / "data"
