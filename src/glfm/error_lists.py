# src/glfm/error_lists.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""The lists of errors that the validators write, and reading of JSON files."""

import gzip
import json
import logging
import os
import zlib
from collections.abc import Iterator
from pathlib import Path
from typing import IO, Any, cast

from glfm.errors import DataError, OperationalError

log = logging.getLogger(__name__)

# Errors that a validator prints. All of them are in the list.
SHOWN_ERRORS = 10

# Characters that are read at a time from a JSON file
CHUNK_SIZE = 1_000_000
JSON_SPACES = " \t\n\r"


def remove_error_list(path: Path) -> None:
    """Remove the list of an earlier run, when there are no errors now."""
    try:
        path.unlink(missing_ok=True)
    except OSError as e:
        raise OperationalError(
            f"Could not remove the old list of errors {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def report_errors(path: Path, errors: list[str], name: str) -> int:
    """Write the list of errors and print the result of a validator.

    Without errors, the old list is removed. Returns the exit status.
    """
    try:
        if not errors:
            remove_error_list(path)
            print(f"{name} validation OK")
            return 0
        write_error_list(path, errors)
    except OperationalError as exc:
        log.error("%s", exc)
        return 1
    print(f"{name} validation FAILED, see {path}")
    for error in errors[:SHOWN_ERRORS]:
        print("  ", error)
    if len(errors) > SHOWN_ERRORS:
        print(f"  ... and {len(errors) - SHOWN_ERRORS} more")
    return 1


def write_error_list(path: Path, errors: list[str]) -> None:
    """Write the list of errors of a validator atomically."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(errors, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def _iter_items(file: IO[str]) -> Iterator[tuple[str, Any]]:
    """Yield the keys and values of the JSON object in an open file."""
    decoder = json.JSONDecoder()
    text, at, before = "", 0, 0  # before: characters that were dropped
    ended = False

    def read_more() -> None:
        """Drop the characters that were used, and read the next ones."""
        nonlocal text, at, before, ended
        # A value that is longer than the text makes the chunks longer, so that
        # it is not read again and again.
        chunk = file.read(max(CHUNK_SIZE, len(text) - at))
        ended = not chunk
        text, at, before = text[at:] + chunk, 0, before + at

    def next_character() -> str:
        """Return the next character that is not a space, or "" at the end."""
        nonlocal at
        while True:
            while at < len(text) and text[at] in JSON_SPACES:
                at += 1
            if at < len(text) or ended:
                return text[at:at + 1]
            read_more()

    def read_value() -> Any:
        nonlocal at
        next_character()
        while True:
            try:
                value, end = decoder.raw_decode(text, at)
                # The rest of a number can be in the next chunk.
                if end < len(text) or ended:
                    at = end
                    return value
            except json.JSONDecodeError as e:
                if ended:
                    raise ValueError(f"{e.msg} (char {before + e.pos})") from e
            read_more()

    def expect(characters: str) -> str:
        nonlocal at
        found = next_character()
        if not found or found not in characters:
            raise ValueError(
                f"Expecting one of {characters} (char {before + at})"
            )
        at += 1
        return found

    if next_character() != "{":
        read_value()
        if next_character():
            raise ValueError(f"Extra data (char {before + at})")
        raise TypeError("not an object")
    at += 1
    if next_character() == "}":
        at += 1
    else:
        while True:
            if next_character() != '"':
                raise ValueError(f"Expecting a key (char {before + at})")
            key = read_value()
            expect(":")
            yield key, read_value()
            if expect(",}") == "}":
                break
    if next_character():
        raise ValueError(f"Extra data (char {before + at})")


def iter_json_object(path: Path) -> Iterator[tuple[str, Any]]:
    """Yield the keys and values of a file, also a gzipped one, one at a time.

    The file must have a JSON object. Its text is never in memory as a whole: it
    can need many times more memory than the data, because one rare character
    makes every character of a string take four bytes.

    An error in the file is raised only when it is reached.
    """
    opener: Any = gzip.open if path.suffix == ".gz" else open
    try:
        with opener(path, "rt", encoding="utf-8-sig", newline="") as file:
            yield from _iter_items(cast(IO[str], file))
    except (OSError, EOFError, zlib.error) as e:
        raise OperationalError(
            f"Could not read {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e
    except ValueError as e:
        raise DataError(f"Invalid JSON in {path}: {e}", source=path.name) from e
    except TypeError as e:
        raise DataError(
            f"Expected a JSON object in {path}", source=path.name
        ) from e


def read_json_object(path: Path) -> dict:
    """Read a file, also a gzipped one, that has a JSON object."""
    return dict(iter_json_object(path))
