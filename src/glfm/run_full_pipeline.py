#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.1
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#

import argparse
import importlib
import logging
import os
import subprocess
import sys
import threading
from datetime import UTC, datetime
from pathlib import Path
from typing import IO, TextIO, cast

from glfm.download_records import read_record, write_record
from glfm.errors import ConfigError
from glfm.paths import get_data_dir, get_wiktextract_path

log = logging.getLogger(__name__)


# --- Step definitions -------------------------------------------------------
# Note: `download` is NOT part of the default pipeline.
#   - `download` is unnecessary because the pipeline builds the data itself.
#     Use separately: python3 -m glfm.download --tier consumer
#   - `pos_stats` requires ~3 GB of raw data. Use --with-pos, which will
#     download the Wiktextract dump automatically if it is missing.
STEPS = [
    ("generate",  "Generate ISO files",
     "glfm.tools.generate_iso_files", "producer"),
    ("glottolog", "Build Glottolog JSON",
     "glfm.tools.build_glottolog_json", "producer"),
    ("writing",   "Build writing status",
     "glfm.tools.build_writing_status", "optional"),
    ("build",     "Build unified database",
     "glfm.build_unified", "producer"),
    ("formats",   "Build formats, names, plurals, marks, letters and scripts",
     "glfm.tools.build_language_formats", "optional"),
    ("related",   "Build related languages",
     "glfm.tools.build_related_languages", "optional"),
    ("compute",   "Compute nearest languages",
     "glfm.tools.compute_nearest_languages", "producer"),
    ("merge",     "Merge the files of the languages into the dataset",
     "glfm.tools.merge_language_data", "producer"),
    ("consumer",  "Build consumer dataset",
     "glfm.tools.build_consumer_dataset", "producer"),
    ("bcp47",     "Validate BCP-47 tags",
     "glfm.tools.validate_bcp47", "validator"),
    ("fallbacks", "Validate fallback chains",
     "glfm.tools.validate_fallbacks", "validator"),
    ("iso",       "Validate ISO consistency",
     "glfm.tools.validate_iso_consistency", "validator"),
    ("pos",       "Validate POS statistics",
     "glfm.tools.validate_pos_stats", "validator"),
    ("glotto",    "Validate Glottolog data",
     "glfm.tools.validate_glottolog", "validator"),
    ("datasets",  "Validate datasets and nearest languages",
     "glfm.tools.validate_datasets", "validator"),
    ("files",     "Validate the files of the languages and scripts",
     "glfm.tools.validate_language_files", "validator"),
    ("report",    "Generate validation report",
     "glfm.tools.generate_report", "validator"),
    ("output",    "Copy the validated datasets to the output directory",
     "glfm.tools.copy_datasets", "producer"),
    ("viz",       "Generate fallback graph",
     "glfm.tools.visualize_fallbacks", "optional"),
]

# Step added only with --with-pos
POS_STEP = (
    "pos_stats",
    "Compute POS statistics (requires ~3 GB raw data)",
    "glfm.tools.build_pos_stats",
    "optional",
)

# How the types of the steps are shown
KIND_MARKERS = {
    "producer": "[required]",
    "validator": "[validator]",
    "optional": "[optional]",
}

# Options of the command and what they do, for --help
EXAMPLES = [
    ("", "Run all steps"),
    ("--with-pos", "Run all steps and count the POS statistics"),
    ("--skip compute", "Leave out the nearest languages, which need the data extra"),
    ("--only consumer", "Build only the consumer dataset again"),
    ("--continue", "Go on with a run that was interrupted"),
    ("--list", "Show the steps and run nothing"),
]

# Module used to download the Wiktextract dump (only if --with-pos and
# the file is missing). The name of the file is in the settings.
WIKTEXTTRACT_DOWNLOAD_MODULE = "glfm.tools.download_wiktextract"

TIMEOUTS = {
    "compute": None,      # no timeout (heavy)
    "build": 600,
    "generate": 300,
    "glottolog": 300,
    "consumer": 300,
    "formats": 1800,      # downloads the CLDR package if it has changed
    "pos_stats": None,    # POS computation may take a long time
    "wiktextract": 3600,  # download may take a long time
}
DEFAULT_TIMEOUT = 300

# Modules of the data extra that the steps import
STEP_IMPORTS = {
    "compute": ("numpy", "lang2vec.lang2vec"),
}

# Steps that are left of a run. The file is removed when the run is ready.
STATE_FILENAME = "pipeline_state.json"

# Seconds to wait for the last output of a step that was killed.
OUTPUT_TIMEOUT = 5


def available_steps(with_pos: bool) -> list[tuple[str, str, str, str]]:
    """Return the steps in the order in which they run.

    The build step reads pos_stats.json, so the POS statistics are
    computed before it.
    """
    steps = list(STEPS)
    if with_pos:
        build_at = [step[0] for step in steps].index("build")
        steps.insert(build_at, POS_STEP)
    return steps


def missing_imports(steps: list[tuple[str, str, str, str]]) -> dict[str, str]:
    """Return the modules that the steps need but cannot import, with the errors.

    The modules are really imported, because an installed package can also fail
    when a package that it needs is missing.
    """
    missing = {}
    for step in steps:
        for name in STEP_IMPORTS.get(step[0], ()):
            try:
                importlib.import_module(name)
            except ImportError as e:
                missing[name] = str(e)
    return missing


def _save_state(path: Path, state: dict) -> None:
    """Save the steps that are left. Without the file, only --continue fails."""
    try:
        write_record(path, state)
    except OSError as e:
        print(f"[WARN] Could not write {path}: {e}")
        print("[WARN] --continue does not work for this run.")


def _load_state(path: Path) -> dict:
    """Return the state of the interrupted run, or an empty dict."""
    state = read_record(path)
    known = {step[0] for step in available_steps(with_pos=True)}

    def are_steps(name: str) -> bool:
        keys = state.get(name)
        return isinstance(keys, list) and all(
            isinstance(key, str) and key in known for key in keys
        )

    options = state.get("options")
    if (
        all(are_steps(name) for name in ("left", "failed", "skipped"))
        and state["left"]
        and isinstance(options, dict)
        and all(
            value is None or (type(value) is int and value > 0)
            for value in options.values()
        )
    ):
        return state
    return {}


def setup_logging(log_dir: Path) -> Path:
    """Set up a Tee logger that writes to both stdout and a log file."""
    log_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    log_path = log_dir / f"pipeline_{stamp}.log"
    log_file = open(log_path, "w", encoding="utf-8")

    class Tee:
        def __init__(self, *streams):
            self.streams = streams

        def write(self, msg):
            for s in self.streams:
                try:
                    s.write(msg)
                except UnicodeEncodeError:
                    # The terminal does not know all characters.
                    encoding = s.encoding or "ascii"
                    s.write(msg.encode(encoding, "replace").decode(encoding))
                s.flush()

        def flush(self):
            for s in self.streams:
                s.flush()

    sys.stdout = cast(TextIO, Tee(sys.stdout, log_file))
    sys.stderr = cast(TextIO, Tee(sys.stderr, log_file))
    return log_path


def _copy_output(output: IO[str]) -> None:
    """Write the output of a step to sys.stdout, which also writes the log.

    If writing fails, the pipe is closed, so that the step does not wait.
    """
    with output as lines:
        for line in lines:
            sys.stdout.write(line)


def run_step(
    title: str,
    module: str,
    timeout: int | None,
    extra_args: list[str] | None = None,
) -> bool:
    """Run a single pipeline step as a subprocess."""
    print(f"\n=== {title} ===")
    print(f"Module: {module}")
    if extra_args:
        print(f"Args: {' '.join(extra_args)}")

    cmd = [sys.executable, "-m", module] + (extra_args or [])

    # The step writes to a pipe and not to the terminal, so Python is told to
    # write every line at once and to use UTF-8.
    env = {**os.environ, "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    try:
        process = subprocess.Popen(
            cmd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as e:
        print(f"[ERROR] {e}")
        return False

    output = threading.Thread(
        target=_copy_output, args=(process.stdout,), daemon=True
    )
    output.start()

    try:
        process.wait(timeout=timeout)
        output.join()
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()
        # A program that the step started can keep the pipe open.
        output.join(timeout=OUTPUT_TIMEOUT)
        print(f"\n[TIMEOUT] {title} exceeded {timeout}s - killed.")
        return False
    except KeyboardInterrupt:
        print("\n\n[CANCELLED] Pipeline interrupted by user.")
        process.terminate()
        try:
            process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            process.kill()
        sys.exit(130)

    if process.returncode != 0:
        print(f"\n[FAILED] {title} (exit {process.returncode})")
        return False

    print(f"\n[OK] {title}")
    return True


def _step_lines(with_pos: bool) -> list[str]:
    """Return the key, title and type of each step, in order."""
    steps = available_steps(with_pos)
    width = max(len(step[1]) for step in steps)
    return [
        f"  {key:12s} {title:{width}s} {KIND_MARKERS[kind]}"
        for key, title, _module, kind in steps
    ]


def build_epilog(command: str) -> str:
    """Build --help text dynamically from STEPS."""
    lines: list[str] = []

    lines.append("Available steps for --only / --skip, in order:")
    lines += _step_lines(with_pos=True)
    lines.append("")

    lines.append("Step types:")
    lines.append("  [required]   producer step - pipeline stops on failure")
    lines.append(
        "  [validator]  validator step - recorded on failure, "
        "pipeline continues"
    )
    lines.append(
        "  [optional]   optional step - skipped on failure, "
        "pipeline continues"
    )
    lines.append("")

    lines.append("Examples:")
    for options, meaning in EXAMPLES:
        lines.append(f"  {f'{command} {options}'.strip()}")
        lines.append(f"      {meaning}")
    lines.append("")

    lines.append("Notes:")
    lines.append("  - `download` is NOT part of the pipeline.")
    lines.append(
        "    Use `glfm download --install --tier consumer|research` "
        "separately."
    )
    lines.append(
        "  - `pos_stats` requires ~3 GB of raw Wiktextract data. "
        "With --with-pos, the data is downloaded automatically "
        "if missing."
    )
    lines.append(
        "  - Without POS data, `pos_stats` is an empty {} for each "
        "language."
    )

    return "\n".join(lines)


def ensure_wiktextract_data() -> bool:
    """Download the Wiktextract dump if it is missing.

    Returns True if the data is available (already present or
    successfully downloaded), False otherwise.
    """
    path = get_wiktextract_path()
    if path.exists():
        log.info(
            "Wiktextract data already present: %s (%.1f GB)",
            path, path.stat().st_size / 1e9,
        )
        return True

    print(
        f"\n[INFO] Wiktextract data missing ({path}). "
        f"Downloading (~3 GB)..."
    )
    ok = run_step(
        "Download Wiktextract dump",
        WIKTEXTTRACT_DOWNLOAD_MODULE,
        TIMEOUTS["wiktextract"],
    )
    if not ok:
        print(
            "\n[WARN] Could not download Wiktextract data. "
            "Skipping pos_stats."
        )
        return False
    return True


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Build the datasets from the sources. "
            "Without options, all steps are run."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=build_epilog(prog or "python3 -m glfm.run_full_pipeline"),
    )
    keys = [step[0] for step in available_steps(with_pos=True)]
    parser.add_argument(
        "--skip", nargs="+", default=[], metavar="KEY", choices=keys,
        help="Skip these steps (see available keys below)",
    )
    parser.add_argument(
        "--only", nargs="+", default=[], metavar="KEY", choices=keys,
        help="Run only these steps (see available keys below)",
    )
    parser.add_argument(
        "--continue", dest="resume", action="store_true",
        help=(
            "Go on with an interrupted run from the step that was not "
            "finished. The steps and options are those of that run."
        ),
    )
    parser.add_argument(
        "--with-pos",
        action="store_true",
        help=(
            "Include POS statistics (requires ~3 GB raw Wiktextract "
            "data). The data is downloaded automatically if missing."
        ),
    )
    parser.add_argument(
        "--checkpoint-interval", type=int, default=None,
        help=(
            "For compute: save progress after this many languages "
            "(defaults to [nearest].checkpoint_interval in config)."
        ),
    )
    parser.add_argument(
        "--matrix-chunk-size", type=int, default=None,
        help=(
            "For compute: number of language rows in each in-memory "
            "distance block (smaller values use less memory)."
        ),
    )
    parser.add_argument(
        "--max-neighbors", type=int, default=None,
        help=(
            "For compute: maximum neighbors stored per language "
            "(defaults to [nearest].max_neighbors in config)."
        ),
    )
    parser.add_argument(
        "--list", action="store_true",
        help=(
            "List all available steps and exit (use --with-pos to "
            "include pos_stats)"
        ),
    )
    args = parser.parse_args(argv)
    if args.checkpoint_interval is not None and args.checkpoint_interval < 1:
        parser.error("--checkpoint-interval must be at least 1")
    if args.matrix_chunk_size is not None and args.matrix_chunk_size < 1:
        parser.error("--matrix-chunk-size must be at least 1")
    if args.max_neighbors is not None and args.max_neighbors < 1:
        parser.error("--max-neighbors must be at least 1")
    if POS_STEP[0] in args.only and not args.with_pos:
        parser.error(f"--only {POS_STEP[0]} needs --with-pos")

    if args.resume and (
        args.skip or args.only or args.with_pos or args.list
        or args.max_neighbors is not None
    ):
        parser.error(
            "--continue uses the steps of the interrupted run. It can be used "
            "only with --checkpoint-interval and --matrix-chunk-size"
        )

    all_steps = available_steps(args.with_pos)

    if args.list:
        print("\n".join(_step_lines(args.with_pos)))
        return 0

    if args.only:
        steps = [s for s in all_steps if s[0] in args.only]
    else:
        steps = [s for s in all_steps if s[0] not in args.skip]

    # Resolve data/log paths here, not at module import time.
    try:
        output_root = get_data_dir()
        log_dir = output_root / "logs"
    except (ConfigError, OSError) as e:
        print(f"[ERROR] Could not resolve data directory: {e}")
        return 1

    state_path = output_root / STATE_FILENAME
    old_state = _load_state(state_path)
    failed: list[str] = []
    skipped: list[str] = []
    options = {
        "checkpoint_interval": args.checkpoint_interval,
        "matrix_chunk_size": args.matrix_chunk_size,
        "max_neighbors": args.max_neighbors,
    }
    if args.resume:
        if not old_state:
            print(f"[ERROR] There is no interrupted run to continue: {state_path}")
            return 1
        steps = [
            step for step in available_steps(with_pos=True)
            if step[0] in old_state["left"]
        ]
        failed, skipped = old_state["failed"], old_state["skipped"]
        # A smaller chunk, for example, can be what the step needs.
        for name, value in options.items():
            if value is None:
                options[name] = old_state["options"].get(name)

    # Before anything is downloaded, and before the state of an interrupted run
    # is replaced.
    if missing := missing_imports(steps):
        needing = [step[0] for step in steps if step[0] in STEP_IMPORTS]
        print(f"[ERROR] Packages are missing. Steps that need them: "
              f"{', '.join(needing)}")
        for name, error in missing.items():
            print(f"   - {name}: {error}")
        print(f"Python in use: {sys.executable}")
        print('Install them in a virtual environment: pip install "glfm[data]"')
        print('In a clone of the repository: pip install -e ".[data]"')
        if not args.resume:
            print(f"Or leave the steps out: --skip {' '.join(needing)}")
        print("Nothing was run.")
        return 1

    try:
        log_path = setup_logging(log_dir)
    except OSError as e:
        print(f"[ERROR] Could not set up logging: {e}")
        return 1

    print("========================================")
    print(" FULL PIPELINE EXECUTION")
    print("========================================")
    print(f"Log: {log_path}")
    print(f"Steps: {', '.join(s[0] for s in steps)}")
    if args.resume:
        print("Continuing the interrupted run")
    elif old_state:
        print(
            f"[INFO] The previous run stopped at {old_state['left'][0]}. "
            f"This is a new run, so it cannot be continued any more."
        )
    with_pos = any(step[0] == POS_STEP[0] for step in steps)
    if with_pos:
        print("POS statistics: enabled (--with-pos)")

    def save_state(steps_left: list) -> None:
        _save_state(state_path, {
            "left": [step[0] for step in steps_left],
            "failed": failed,
            "skipped": skipped,
            "options": options,
        })

    if steps:
        save_state(steps)

    # If --with-pos is given and pos_stats is in the step list,
    # ensure the Wiktextract dump is present. Download it if missing.
    if with_pos and not ensure_wiktextract_data():
        # Drop pos_stats from the step list, keep going.
        steps = [s for s in steps if s[0] != "pos_stats"]
        print("[INFO] pos_stats removed from this run.")

    stopped = False

    for index, (key, title, module, kind) in enumerate(steps):
        timeout = TIMEOUTS.get(key, DEFAULT_TIMEOUT)
        extra_args: list[str] = []
        if key == "compute":
            for name, value in options.items():
                if value is not None:
                    extra_args.extend([f"--{name.replace('_', '-')}", str(value)])

        ok = run_step(title, module, timeout, extra_args)

        if not ok:
            if kind == "producer":
                print(f"\n[STOP] Producer step failed: {title}")
                stopped = True
                break
            elif kind == "optional":
                print(f"\n[SKIP] Optional step failed: {title}")
                skipped.append(key)
            else:
                failed.append(key)
        # A failed validator or optional step does not run again either.
        if index + 1 < len(steps):
            save_state(steps[index + 1:])

    if stopped:
        failed.append(key)
    else:
        try:
            state_path.unlink(missing_ok=True)
        except OSError as e:
            print(f"[WARN] Could not remove {state_path}: {e}")

    print("\n========================================")
    if not failed:
        print(" FULL PIPELINE COMPLETED SUCCESSFULLY")
        if skipped:
            print(
                f" (optional steps skipped: "
                f"{', '.join(skipped)})"
            )
        print(f" Reports in {output_root}/validation/")
    else:
        print(" PIPELINE COMPLETED WITH ERRORS")
        for failed_key in failed:
            print(f"   - {failed_key}: failed")
        if stopped:
            print(" Go on from this step: glfm pipeline --continue")
    print("========================================")

    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())
