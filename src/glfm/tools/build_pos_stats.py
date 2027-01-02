#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.0
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Computes POS statistics from raw Wiktextract data.
# Requires: the Wiktextract dump in the data directory
# Produces: data/pos_stats.json
#
# This module does NOT use the network — it reads a local .jsonl.gz file.
#
# One process unpacks the file, because a gzip file can be read only from the
# beginning. It gives blocks of whole lines to worker processes, which count
# them. The order of the blocks does not affect the sums.
#

import argparse
import gzip
import json
import logging
import multiprocessing
import os
import signal
import threading
import zlib
from collections import Counter
from collections.abc import Iterator
from concurrent.futures import (
    FIRST_COMPLETED,
    Future,
    ProcessPoolExecutor,
    wait,
)
from concurrent.futures.process import BrokenProcessPool
from pathlib import Path

from glfm.config import load_config
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.paths import get_data_dir, get_wiktextract_path

log = logging.getLogger(__name__)


def _get_lang_code(entry: dict) -> str | None:
    """
    Extract language code from a Wiktextract entry.

    Wiktextract uses `lang_code` for ISO 639 codes (e.g. "fi").
    Some versions may use `lang` for the language name (e.g. "Finnish"),
    which is NOT a valid code — so we only accept `lang_code`.
    """
    code = entry.get("lang_code")
    if isinstance(code, str) and code.strip():
        return code.strip().lower()
    return None


def _atomic_write_json(path: Path, data: dict) -> None:
    """Atomic JSON write with human-readable formatting."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(
                data, f,
                ensure_ascii=False,
                indent=2,
                sort_keys=True,
            )
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def _count_lines(block: bytes) -> tuple[Counter, int, int]:
    """Count the (language, part of speech) pairs of a block of whole lines.

    Returns the counts, the number of lines and the number of broken lines.
    """
    counts: Counter[tuple[str, str]] = Counter()
    errors = 0
    lines = block.split(b"\n")
    if not lines[-1]:
        lines.pop()
    for line in lines:
        try:
            entry = json.loads(line)
        except ValueError:
            errors += 1
            continue
        if not isinstance(entry, dict):
            errors += 1
            continue
        lang = _get_lang_code(entry)
        pos = entry.get("pos")
        if lang and pos and isinstance(pos, str):
            counts[lang, pos] += 1
    return counts, len(lines), errors


def _read_blocks(path: Path, size: int) -> Iterator[bytes]:
    """Yield the unpacked file in blocks that end at the end of a line."""
    with gzip.open(path, "rb") as f:
        while block := f.read(size):
            yield block + f.readline()


def _start_worker() -> None:
    """Let the main process decide when the worker stops."""
    # Ctrl+C goes to all processes, and the main one tells about it.
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    parent = multiprocessing.parent_process()
    if parent is None:
        return

    def stop_with_parent() -> None:
        # If the main process is killed, the worker would wait forever.
        parent.join()
        os._exit(1)

    threading.Thread(target=stop_with_parent, daemon=True).start()


def _count_blocks(
    blocks: Iterator[bytes], workers: int
) -> Iterator[tuple[Counter, int, int]]:
    """Yield the counts of every block, in any order."""
    if workers == 1:
        yield from map(_count_lines, blocks)
        return
    pool = ProcessPoolExecutor(workers, initializer=_start_worker)
    try:
        waiting: set[Future] = set()
        for block in blocks:
            waiting.add(pool.submit(_count_lines, block))
            # Only some blocks are in the memory at the same time.
            if len(waiting) >= 2 * workers:
                done, waiting = wait(waiting, return_when=FIRST_COMPLETED)
                for future in done:
                    yield future.result()
        for future in waiting:
            yield future.result()
    finally:
        pool.shutdown(cancel_futures=True)


def choose_workers(wanted: int) -> int:
    """Return the number of processes. 0 means all cores of the computer."""
    try:
        # The cores that this process may use, for example in a container
        cores = len(os.sched_getaffinity(0))
    except AttributeError:  # Not on macOS or Windows
        cores = os.cpu_count() or 1
    return min(wanted, cores) if wanted else cores


def build_pos_stats(
    input_path: Path, output_path: Path, workers: int | None = None
) -> dict:
    """
    Compute POS statistics from raw Wiktextract data.

    workers is the number of processes that count the lines, by default
    pos_stats.workers of the settings. The result does not depend on it.

    Returns:
        {"fi": {"noun": 12345, "verb": 6789, ...}, ...}
    """
    if not input_path.exists():
        raise OperationalError(
            f"Input missing: {input_path}. "
            f"Download the Wiktextract dump (~3 GB) and save it here.",
            source="wiktextract",
            kind="transport",
        )

    settings = load_config()["pos_stats"]
    workers = choose_workers(
        settings["workers"] if workers is None else workers
    )
    block_size = max(1, settings["block_size_mb"]) * 1024 * 1024

    totals: Counter[tuple[str, str]] = Counter()
    processed = 0
    errors = 0

    log.info("Reading: %s (processes: %d)", input_path, workers)
    try:
        blocks = _read_blocks(input_path, block_size)
        for counts, lines, broken in _count_blocks(blocks, workers):
            totals.update(counts)
            errors += broken
            if (processed + lines) // 1_000_000 > processed // 1_000_000:
                log.info("  %s lines processed...", f"{processed + lines:,}")
            processed += lines
    except (EOFError, gzip.BadGzipFile, zlib.error) as e:
        raise DataError(
            f"Corrupt gzip in {input_path}: {e}",
            source="wiktextract",
        ) from e
    except BrokenProcessPool as e:
        raise OperationalError(
            f"A process that counted the lines was stopped: {e} If the memory "
            f"ran out, use a smaller pos_stats.workers or --workers",
            source="wiktextract",
            kind="transport",
        ) from e
    except OSError as e:
        raise OperationalError(
            f"Could not read {input_path}: {e}",
            source="wiktextract",
            kind="transport",
        ) from e

    used = totals.total()
    result: dict[str, dict[str, int]] = {}
    for (lang, pos), count in totals.items():
        result.setdefault(lang, {})[pos] = count

    log.info(
        "Processed %s lines, %d errors",
        f"{processed:,}", errors,
    )
    log.info(
        "Used %s / %s lines (%.1f%%)",
        f"{used:,}", f"{processed:,}",
        (used / processed * 100) if processed else 0.0,
    )
    log.info("Languages: %d", len(result))

    _atomic_write_json(output_path, result)
    log.info("Written: %s", output_path)
    return result


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    configure_logging(
        format="%(levelname)s %(message)s",
    )

    data_root = get_data_dir()
    default_input = get_wiktextract_path()
    default_output = data_root / "pos_stats.json"

    parser = argparse.ArgumentParser(
        prog=prog,
        description="Compute POS statistics from a Wiktextract dump.",
    )
    parser.add_argument(
        "--input", type=Path, default=default_input,
        help=f"Input file (default: {default_input})",
    )
    parser.add_argument(
        "--output", type=Path, default=default_output,
        help=f"Output file (default: {default_output})",
    )
    parser.add_argument(
        "--workers", type=int, default=None,
        help=(
            "Number of processes that count the lines. 1 uses only one "
            "core, and 0 all of them (default: pos_stats.workers in config)"
        ),
    )
    args = parser.parse_args(argv)
    if args.workers is not None and args.workers < 0:
        parser.error("--workers must be at least 0")

    try:
        build_pos_stats(args.input, args.output, args.workers)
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
