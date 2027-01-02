#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#

import argparse
import gzip
import json
import logging
import os
from collections import Counter
from collections.abc import Iterable, Iterator
from pathlib import Path

from glfm.config import load_config
from glfm.error_lists import iter_json_object
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir
from glfm.show import LANGUAGE_TYPES, WRITING_FILENAME

log = logging.getLogger(__name__)

# The number in the name is from the time when the dataset had 20 nearby
# languages. The name stays, because programs and the downloads use it.
CONSUMER_FILENAME = "languages_top20.json"

# The fields that tell whether a language is in the consumer dataset
SELECTION_FIELDS = ("written", "language_type", "glottolog")


def is_written_and_of_types(entry: dict, types: set[str]) -> bool:
    """Tell whether a language is written and its type is one of the types.

    A language whose type is not known is accepted.
    """
    if not entry.get("written", False):
        return False
    language_type = entry.get("language_type", "")
    return not language_type or language_type in types


def left_out_groups() -> set[str]:
    """Return the groups of Glottolog that are not in the consumer dataset."""
    return set(load_config()["consumer"]["left_out_groups"].split())


def consumer_types() -> set[str]:
    """Return the types of the languages that are in the consumer dataset."""
    return set(load_config()["consumer"]["language_types"].split())


def consumer_codes(
    languages: dict, unwritten: set[str], groups: set[str], types: set[str]
) -> set[str]:
    """Return the languages of the consumer dataset.

    They are written and of the types, which are by default the living and the
    constructed languages. They are not in the groups of Glottolog, which are by
    default the sign languages.
    """
    return {
        code for code, entry in languages.items()
        if is_written_and_of_types(entry, types)
        and code not in unwritten
        and groups.isdisjoint((entry.get("glottolog") or {}).get("lineage") or [])
    }


def count_left_out(
    languages: dict,
    codes: set[str],
    unwritten: set[str],
    groups: set[str],
    types: set[str],
) -> Counter[str]:
    """Count the languages that are not in the consumer dataset, by reason.

    Each language is counted once, by the first reason that applies: its type,
    its group, and that it is unwritten or not known to be written.
    """
    reasons: Counter[str] = Counter()
    for code, entry in languages.items():
        if code in codes:
            continue
        ltype = entry.get("language_type", "")
        tree = entry.get("glottolog") or {}
        lineage = tree.get("lineage") or []
        if ltype and ltype not in types:
            reason = f"Type: {LANGUAGE_TYPES.get(ltype, ltype)}"
        elif found := [i for i, group in enumerate(lineage) if group in groups]:
            names = tree.get("lineage_names") or lineage
            reason = f"Group: {names[found[0]]}"
        elif code in unwritten:
            reason = "Unwritten"
        else:
            reason = "Not known to be written"
        reasons[reason] += 1
    return reasons


def load_unwritten(path: Path) -> set[str]:
    """Return the languages that writing_status.json tells to be unwritten.

    A language whose status is not known is not in the result. The file is
    optional: without it, the result is empty.
    """
    try:
        statuses = json.loads(path.read_text(encoding="utf-8"))
        return {
            code for code, item in statuses.items()
            if item["writing_status"] == "unwritten"
        }
    except FileNotFoundError:
        problem = "it does not exist"
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        problem = f"{type(e).__name__}: {e}"
    log.warning(
        "Unwritten languages are not left out, because %s cannot be used: %s. "
        "Build it with: glfm pipeline --only writing",
        path, problem,
    )
    return set()


def consumer_entry(entry: dict, codes: set[str]) -> dict:
    """Return the data that a language has in the consumer dataset.

    The relatives that are not in the dataset are left out.
    """
    result = dict(entry)
    if "related_languages" in result:
        result["related_languages"] = [
            item for item in result["related_languages"] if item["lang"] in codes
        ]
    return result


def write_dataset(
    path: Path, packed: Path, entries: Iterable[tuple[str, dict]]
) -> None:
    """Write a dataset and its packed copy, one language at a time.

    The old files are replaced when both of the new ones are ready.
    """
    tmp = path.with_name(path.name + ".tmp")
    tmp_packed = packed.with_name(packed.name + ".tmp")
    try:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with (
                open(tmp, "w", encoding="utf-8") as plain,
                gzip.open(tmp_packed, "wt", encoding="utf-8") as compact,
            ):
                plain.write("{")
                compact.write("{")
                comma = ""
                for code, entry in entries:
                    key = json.dumps(code, ensure_ascii=False)
                    text = json.dumps(entry, ensure_ascii=False, indent=2)
                    # A line break inside a string is written as \n.
                    text = text.replace("\n", "\n  ")
                    plain.write(f"{comma}\n  {key}: {text}")
                    text = json.dumps(
                        entry, ensure_ascii=False, separators=(",", ":")
                    )
                    compact.write(f"{comma}{key}:{text}")
                    comma = ","
                plain.write("\n}" if comma else "}")
                compact.write("}")
                plain.flush()
                os.fsync(plain.fileno())
            tmp.replace(path)
            tmp_packed.replace(packed)
        finally:
            tmp.unlink(missing_ok=True)
            tmp_packed.unlink(missing_ok=True)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def build_consumer_dataset(
    input_path: Path,
    output_json: Path,
    output_gz: Path,
) -> None:
    if not input_path.exists():
        raise OperationalError(
            f"Input missing: {input_path}. "
            f"Run first: glfm pipeline --only build",
            source="filesystem",
            kind="transport",
        )

    # The dataset is read twice, one language at a time, because all of it can
    # need more memory than the computer has. The languages to keep must be
    # known before the relatives can be chosen.
    log.info("Reading: %s", input_path)
    languages = {
        code: {field: entry[field] for field in SELECTION_FIELDS if field in entry}
        for code, entry in iter_json_object(input_path)
    }

    unwritten = load_unwritten(input_path.parent / WRITING_FILENAME)
    types = consumer_types()
    codes = consumer_codes(languages, unwritten, left_out_groups(), types)
    log.info("Languages to keep: %d/%d", len(codes), len(languages))

    skip_reasons = Counter(
        "type_or_not_written" if not is_written_and_of_types(entry, types)
        else "unwritten" if code in unwritten
        else "left_out_group"
        for code, entry in languages.items() if code not in codes
    )
    missing_family = 0

    def kept_entries() -> Iterator[tuple[str, dict]]:
        nonlocal missing_family
        for code, entry in iter_json_object(input_path):
            if code in codes:
                missing_family += not entry.get("family")
                yield code, consumer_entry(entry, codes)

    write_dataset(output_json, output_gz, kept_entries())

    in_size = input_path.stat().st_size / (1024 * 1024)
    out_size = output_json.stat().st_size / (1024 * 1024)
    gz_size = output_gz.stat().st_size / 1024

    print("\nDone!")
    print(
        f"  Input:        {len(languages)} languages "
        f"({in_size:.2f} MB)"
    )
    print(
        f"  Output:       {len(codes)} languages "
        f"({out_size:.2f} MB)"
    )
    print(f"  Gzip:         {gz_size:.1f} kB")
    print(f"  JSON:         {output_json}")
    print(f"  Gzip:         {output_gz}")

    if missing_family:
        print(
            f"\n  Note: {missing_family} languages have no family field"
        )

    if skip_reasons:
        print("\nFilter reasons:")
        for reason, count in skip_reasons.most_common(10):
            print(f"  {reason}: {count}")


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    configure_logging(
        format="%(levelname)s %(message)s",
    )

    data_dir = get_data_dir()
    default_input = data_dir / "unified_languages.json"

    parser = argparse.ArgumentParser(
        prog=prog,
        description="Build consumer dataset from unified data.",
    )
    parser.add_argument(
        "-i", "--input", type=Path, default=default_input,
        help="Research dataset to read (default: %(default)s)",
    )
    parser.add_argument(
        "-o", "--output", type=Path, default=None,
        help=f"File to write (default: {data_dir / CONSUMER_FILENAME})",
    )
    args = parser.parse_args(argv)

    output_json = args.output or data_dir / CONSUMER_FILENAME
    output_gz = output_json.with_suffix(output_json.suffix + ".gz")

    try:
        build_consumer_dataset(
            input_path=args.input,
            output_json=output_json,
            output_gz=output_gz,
        )
    except OperationalError as exc:
        log.error("Source error: %s", exc)
        if exc.retryable:
            log.error("Error is temporary - try again later.")
        return 1
    except DataError as exc:
        log.error("Data error: %s", exc)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
