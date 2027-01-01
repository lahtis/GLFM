# src/glfm/logic/collect_scripts.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Collect all scripts of a language."""

from collections.abc import Iterable

from glfm.logic.decide_default_script import _is_valid_script


def collect_scripts(default: str, *sources: Iterable[str]) -> list[str]:
    """Return the scripts of the sources, the default script first.

    The list is empty if the language has no default script, so that it
    agrees with `written`.
    """
    if not default:
        return []
    scripts = [default]
    for source in sources:
        for script in source:
            if _is_valid_script(script) and script not in scripts:
                scripts.append(script)
    return scripts
