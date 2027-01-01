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

import argparse
import json
import logging
import os
import sys
from pathlib import Path

from glfm.error_lists import remove_error_list
from glfm.errors import OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir

log = logging.getLogger(__name__)


def _atomic_write_json(path: Path, data) -> None:
    """Atomic JSON write."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def _detect_loop(
    start: str,
    data: dict,
    max_depth: int = 100,
) -> str | None:
    visited = set()
    current = start
    for _ in range(max_depth):
        if current in visited:
            return current
        visited.add(current)
        if current not in data:
            return None
        next_fb = data[current].get("fallback")
        if not next_fb or next_fb == current:
            return None
        current = next_fb
    return current


def validate_fallbacks(data: dict) -> list[str]:
    errors: list[str] = []
    for lang_id, info in data.items():
        if not isinstance(info, dict):
            continue
        fb = info.get("fallback")
        if not fb:
            errors.append(f"{lang_id}: missing fallback")
            continue
        if not isinstance(fb, str):
            errors.append(
                f"{lang_id}: fallback is not a string "
                f"({type(fb).__name__})"
            )
            continue
        if fb not in data:
            errors.append(
                f"{lang_id}: fallback '{fb}' does not exist"
            )
            continue
        loop_node = _detect_loop(fb, data)
        if loop_node is not None:
            errors.append(
                f"{lang_id}: fallback loop detected ({loop_node})"
            )
    return errors


def main() -> int:
    data_root = get_data_dir()
    default_input = data_root / "unified_languages.json"
    default_errors = (
        data_root / "validation" / "fallback_errors.json"
    )

    parser = argparse.ArgumentParser(
        description=(
            "Validate fallback chains in unified_languages.json."
        ),
    )
    parser.add_argument("--input", type=Path, default=default_input)
    parser.add_argument("--errors", type=Path, default=default_errors)
    args = parser.parse_args()

    configure_logging(
        format="%(levelname)s %(message)s",
        stream=sys.stdout,
    )

    if not args.input.exists():
        log.error("Input missing: %s", args.input)
        log.error("Run first: python3 -m glfm.build_unified")
        return 1

    log.info("Reading: %s", args.input)
    try:
        with open(args.input, "r", encoding="utf-8") as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        log.error("Invalid JSON in %s: %s", args.input, e)
        return 1
    except OSError as e:
        log.error("Could not read %s: %s", args.input, e)
        return 1

    if not isinstance(data, dict):
        log.error(
            "Expected a JSON object, got %s", type(data).__name__
        )
        return 1

    errors = validate_fallbacks(data)

    if errors:
        try:
            _atomic_write_json(args.errors, errors)
        except OperationalError as exc:
            log.error("%s", exc)
            return 1
        print(f"Fallback validation FAILED, see {args.errors}")
        for error in errors[:10]:
            print("  ", error)
        if len(errors) > 10:
            print(f"  ... and {len(errors) - 10} more")
        return 1

    try:
        remove_error_list(args.errors)
    except OperationalError as exc:
        log.error("%s", exc)
        return 1
    print("All fallback chains are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
