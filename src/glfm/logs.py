# src/glfm/logs.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Logging of the command-line programs."""

import logging
from typing import Any

from glfm import config

log = logging.getLogger(__name__)


def configure_logging(**kwargs: Any) -> None:
    """Set up logging with the level in the `logging.level` setting.

    The arguments are those of logging.basicConfig(). An unknown level
    causes a warning, and INFO is used.
    """
    # The settings tell the level, so they are read before logging is ready.
    # The programs read them again and then report the problems in them.
    was_disabled = config.log.disabled
    config.log.disabled = True
    try:
        name = config.load_config()["logging"]["level"]
    finally:
        config.log.disabled = was_disabled

    level = logging.getLevelNamesMapping().get(str(name).upper())
    logging.basicConfig(
        level=logging.INFO if level is None else level, **kwargs
    )
    if level is None:
        log.warning("Unknown logging.level %r, using INFO", name)
