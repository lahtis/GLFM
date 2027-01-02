#!/usr/bin/env python3
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
# Version 1.1.1
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
# Run the validators and generate a report of its own for each dataset
# (Markdown + HTML), and the errors of both (JSON).
#

import argparse
import hashlib
import html
import json
import logging
import os
import re
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path

from glfm.download import TIER_FILENAMES
from glfm.error_lists import iter_json_object
from glfm.errors import DataError, OperationalError
from glfm.loaders.load_iso_639 import load_iso_639_5
from glfm.logs import configure_logging
from glfm.packages import report_path
from glfm.paths import get_bundled_data_dir, get_data_dir
from glfm.tools.build_consumer_dataset import (
    SELECTION_FIELDS,
    WRITING_FILENAME,
    consumer_types,
    count_left_out,
    left_out_groups,
    load_unwritten,
)
from glfm.tools.validate_language_files import NOT_CHECKED

log = logging.getLogger(__name__)

TOOLS = Path(__file__).resolve().parent
ERRORS_FILENAME = "validation_errors.json"
# The reports of the earlier versions, which had one report for both datasets
OLD_REPORTS = ("validation_report.md", "validation_report.html")
# A path with at least two parts. The addresses of web pages do not match.
ABSOLUTE_PATH = re.compile(
    r"""(?<![\w.~/:<-])(?:~|/[^\s/:'"<>]+)(?:/[^\s/:'"<>]+)*/([^\s/:'"<>]+)"""
)

VALIDATORS = {
    "bcp47": TOOLS / "validate_bcp47.py",
    "fallbacks": TOOLS / "validate_fallbacks.py",
    "iso": TOOLS / "validate_iso_consistency.py",
    "pos_stats": TOOLS / "validate_pos_stats.py",
    "glottolog": TOOLS / "validate_glottolog.py",
    "datasets": TOOLS / "validate_datasets.py",
    "language_files": TOOLS / "validate_language_files.py",
}

# These are run for each dataset. The values are the names of their lists of
# errors, if they write one.
DATASET_VALIDATORS = {
    "bcp47": "",
    "fallbacks": "fallback_errors.json",
    "iso": "iso_errors.json",
    "pos_stats": "pos_stats_errors.json",
    "glottolog": "glottolog_errors.json",
}

# The titles of the reports
DATASET_TITLES = {
    "research": "GLFM Research Dataset",
    "consumer": "GLFM Consumer Dataset",
}

LEFT_OUT_TITLE = "Removed from the Consumer Dataset"

# The titles of the validators in the reports
TITLES = {
    "bcp47": "BCP‑47",
    "fallbacks": "Fallback",
    "iso": "ISO",
    "pos_stats": "POS statistics",
    "glottolog": "Glottolog",
    "datasets": "Datasets (both)",
    "language_files": "Language files (shared)",
}
# What these validators print when there are no errors
OK_MARKERS = {
    "pos_stats": "POS stats validation OK",
    "datasets": "Datasets validation OK",
    "language_files": "Language files validation OK",
}


# The fields that summarize_audit reads
AUDIT_FIELDS = ("iso639_5", "glottocode", "glottolog")


def summarize_audit(data: dict, iso639_5_code_count: int) -> dict:
    """Summarize ISO 639-5 assignment and Glottolog lineage coverage."""
    total = len(data)
    assigned = sum(
        bool(info.get("iso639_5"))
        for info in data.values()
        if isinstance(info, dict)
    )
    with_glottocode = sum(
        bool(info.get("glottocode"))
        for info in data.values()
        if isinstance(info, dict)
    )
    with_lineage = sum(
        bool((info.get("glottolog") or {}).get("lineage"))
        for info in data.values()
        if isinstance(info, dict)
        and isinstance(info.get("glottolog"), dict)
    )
    return {
        "total_languages": total,
        "iso639_5_assigned": assigned,
        "iso639_5_unassigned": total - assigned,
        "iso639_5_coverage_percent": round(assigned * 100 / total, 1)
        if total else 0.0,
        "iso639_5_registry_codes": iso639_5_code_count,
        "glottocode_records": with_glottocode,
        "lineage_records": with_lineage,
    }


def _atomic_write_text(path: Path, content: str) -> None:
    """Atomic text write."""
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + ".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            f.write(content)
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(path)
    except OSError as e:
        raise OperationalError(
            f"Could not write {path}: {e}",
            source="filesystem",
            kind="transport",
        ) from e


def _atomic_write_json(path: Path, data: dict) -> None:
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


def file_sum(path: Path) -> str | None:
    """Return the SHA-256 sum of a file, or None if it cannot be read."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def hide_paths(text: str, data_dir: Path) -> str:
    """Leave only the names of the files, because the reports are published.

    The directories tell the name of the user.
    """
    # These are replaced first, because their names can have spaces.
    for directory in (data_dir, TOOLS, Path.cwd(), Path.home()):
        if directory != Path(directory.anchor):
            text = re.sub(
                rf"{re.escape(str(directory))}(?![\w.-])", "/\0", text
            )
    return ABSOLUTE_PATH.sub(r"\1", text).replace("/\0", ".")


def run_validation(
    script: Path, options: Sequence[str] = (), timeout: int = 120
) -> tuple[str, str, int]:
    try:
        result = subprocess.run(
            [sys.executable, str(script), *options],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        return result.stdout.strip(), result.stderr.strip(), result.returncode
    except subprocess.TimeoutExpired:
        return "", f"Timeout ({timeout}s)", 124
    except FileNotFoundError:
        return "", f"Script not found: {script}", 127


def _clean_output(stdout: str, ok_markers: list[str]) -> list[str]:
    if not stdout:
        return []
    for marker in ok_markers:
        if marker in stdout:
            return []
    return stdout.splitlines()


def _validator_errors(result: dict, ok_markers: list[str]) -> list[str]:
    errors = _clean_output(result["stdout"], ok_markers)
    if result["returncode"] and not errors:
        errors = [
            result["stderr"]
            or f"Validator exited with status {result['returncode']}"
        ]
    return errors


def _run_validator(key: str, data_dir: Path, tier: str = "") -> dict:
    """Run a validator for one dataset, or for all of them without a tier."""
    options = []
    if tier:
        name = TIER_FILENAMES[tier].removesuffix(".gz")
        options = ["--input", str(data_dir / name)]
        if errors_name := DATASET_VALIDATORS[key]:
            prefix = "" if tier == "research" else f"{tier}_"
            path = data_dir / "validation" / f"{prefix}{errors_name}"
            options += ["--errors", str(path)]
    script = VALIDATORS[key]
    log.info("Running: %s %s", script.name, tier)
    stdout, stderr, rc = run_validation(script, options)
    return {
        "stdout": hide_paths(stdout, data_dir),
        "stderr": hide_paths(stderr, data_dir),
        "returncode": rc,
    }


def _read_glottolog_source(path: Path) -> dict:
    """Return where the Glottolog metadata came from."""
    if not path.exists():
        return {"source": "not_recorded"}
    try:
        source = json.loads(path.read_text(encoding="utf-8"))
    except (ValueError, OSError) as exc:
        log.warning("Could not read Glottolog source metadata: %s", exc)
        return {"source": "invalid_metadata"}
    return source if isinstance(source, dict) else {"source": "invalid_metadata"}


def describe_left_out(data_dir: Path) -> dict:
    """Tell what the consumer dataset does not have of the research dataset.

    Everything is counted from the two datasets. Without them, the result is
    empty.
    """
    try:
        research_path, consumer_path = (
            data_dir / TIER_FILENAMES[tier].removesuffix(".gz")
            for tier in ("research", "consumer")
        )
        # Only what is counted is kept of each language.
        research: dict[str, dict] = {}
        related: dict[str, int] = {}
        fields: set[str] = set()
        for code, entry in iter_json_object(research_path):
            research[code] = {
                field: entry[field] for field in SELECTION_FIELDS if field in entry
            }
            related[code] = len(entry.get("related_languages", []))
            fields.update(entry)
        codes: set[str] = set()
        consumer_fields: set[str] = set()
        relatives = 0
        for code, entry in iter_json_object(consumer_path):
            codes.add(code)
            consumer_fields.update(entry)
            relatives += (
                related.get(code, 0) > len(entry.get("related_languages", []))
            )
        fields -= consumer_fields
        reasons = count_left_out(
            research, codes, load_unwritten(data_dir / WRITING_FILENAME),
            left_out_groups(), consumer_types(),
        )
    except (OperationalError, DataError, AttributeError, TypeError) as exc:
        log.warning("Could not tell what was left out: %s", exc)
        return {}
    return {
        "research_languages": len(research),
        "languages": reasons.total(),
        "reasons": dict(reasons.most_common()),
        "fields": sorted(fields),
        "languages_with_fewer_relatives": relatives,
    }


def _left_out_lines(left_out: dict) -> list[str]:
    """Return the lines of the report about the data that was left out."""
    lines = [
        f"Languages left out: {left_out['languages']} of the "
        f"{left_out['research_languages']} languages of the research dataset. "
        f"Each is counted once:",
        *(f"{name}: {count}" for name, count in left_out["reasons"].items()),
        f"Fields left out: {', '.join(left_out['fields']) or 'none'}",
    ]
    if count := left_out["languages_with_fewer_relatives"]:
        lines.append(
            f"Languages whose related languages were partly left out, because "
            f"they are not in the dataset: {count}"
        )
    return lines


def generate_report() -> None:
    """Write a report for each dataset, and the errors of both to one file."""
    data_dir = get_data_dir()
    validation_dir = data_dir / "validation"
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    glottolog_source = _read_glottolog_source(data_dir / "glottolog_source.json")

    # Before the validators: a file that changes during them has another sum.
    sums = {name: file_sum(data_dir / name) for name in TIER_FILENAMES.values()}

    # These read both datasets, so they are run once.
    shared = {
        key: _run_validator(key, data_dir)
        for key in VALIDATORS if key not in DATASET_VALIDATORS
    }
    errors: dict = {}
    for tier in DATASET_TITLES:
        results = {
            key: _run_validator(key, data_dir, tier) for key in DATASET_VALIDATORS
        }
        errors[tier] = _write_dataset_report(
            tier, results | shared, data_dir, timestamp, glottolog_source,
            describe_left_out(data_dir) if tier == "consumer" else {},
        )
    # copy_datasets copies only the files that these validators have checked.
    errors["datasets_sha256"] = sums
    _atomic_write_json(validation_dir / ERRORS_FILENAME, errors)
    for name in OLD_REPORTS:
        (validation_dir / name).unlink(missing_ok=True)
    log.info("Errors JSON: %s", validation_dir / ERRORS_FILENAME)


def _write_dataset_report(
    tier: str,
    results: dict,
    data_dir: Path,
    timestamp: str,
    glottolog_source: dict,
    left_out: dict,
) -> dict:
    """Write the report of one dataset and return its errors and figures."""
    dataset = data_dir / TIER_FILENAMES[tier].removesuffix(".gz")
    report_title = f"{DATASET_TITLES[tier]} – Validation Report"
    # uralic_languages.json is bundled with the package, not in the
    # data directory.
    uralic_file = get_bundled_data_dir() / "uralic_languages.json"
    uralic_warning = None
    if not uralic_file.exists() or uralic_file.stat().st_size == 0:
        uralic_warning = (
            "Warning: uralic_languages.json missing or empty. "
            "All languages will have uralicNLP=False"
        )

    iso_errors = _validator_errors(
        results["iso"],
        ["All ISO codes are valid"],
    )
    iso639_5_errors = [
        error
        for error in iso_errors
        if "iso639_5" in error or "ISO 639-5" in error
    ]
    errors_json = {
        "bcp47": _validator_errors(
            results["bcp47"],
            ["BCP-47 validation OK"],
        ),
        "bcp47_stderr": (
            results["bcp47"]["stderr"].splitlines()
            if results["bcp47"]["stderr"] else []
        ),
        "fallbacks": _validator_errors(
            results["fallbacks"],
            ["All fallback chains are valid"],
        ),
        "fallbacks_stderr": (
            results["fallbacks"]["stderr"].splitlines()
            if results["fallbacks"]["stderr"] else []
        ),
        "iso": [
            error
            for error in iso_errors
            if "iso639_5" not in error and "ISO 639-5" not in error
        ],
        "iso639_5_codes": iso639_5_errors,
        "iso_stderr": (
            results["iso"]["stderr"].splitlines()
            if results["iso"]["stderr"] else []
        ),
        "glottolog": _validator_errors(
            results["glottolog"],
            ["Glottolog validation OK"],
        ),
        "glottolog_stderr": (
            results["glottolog"]["stderr"].splitlines()
            if results["glottolog"]["stderr"] else []
        ),
    }
    for key, marker in OK_MARKERS.items():
        errors_json[key] = _validator_errors(results[key], [marker])
        errors_json[f"{key}_stderr"] = results[key]["stderr"].splitlines()
    errors_json["returncodes"] = {
        key: result["returncode"] for key, result in results.items()
    }

    lang_count = 0
    languages = {}
    if dataset.exists():
        try:
            languages = {
                code: {
                    field: entry[field] for field in AUDIT_FIELDS if field in entry
                }
                for code, entry in iter_json_object(dataset)
                if isinstance(entry, dict)
            }
            lang_count = len(languages)
        except (OperationalError, DataError) as e:
            log.warning("%s", e)
    else:
        log.warning("The dataset is missing: %s", dataset)

    audit_summary = summarize_audit(
        languages,
        len(load_iso_639_5()),
    )
    audit_summary["glottolog_source"] = glottolog_source
    errors_json["audit_summary"] = audit_summary
    left_out_lines = []
    if left_out:
        errors_json["left_out"] = left_out
        left_out_lines = _left_out_lines(left_out)

    def status(key: str) -> str:
        if errors_json[key]:
            return "Errors found"
        # A file that was not checked is not known to be good.
        missing = (
            results[key]["stdout"].count(NOT_CHECKED) if key in results else 0
        )
        return f"OK, but files not checked: {missing}" if missing else "OK"

    md = f"""# {report_title}
**Generated:** {timestamp}

**Dataset:** {dataset.name}

## Summary
- Total languages: **{lang_count}**
- BCP‑47 validation: {status("bcp47")}
- Fallback validation: {status("fallbacks")}
- ISO validation: {status("iso")}
- ISO 639-5 registry check: {status("iso639_5_codes")}
- POS statistics validation: {status("pos_stats")}
- Glottolog validation: {status("glottolog")}
- {TITLES["datasets"]} validation: {status("datasets")}
- {TITLES["language_files"]} validation: {status("language_files")}
- Glottolog source: **{glottolog_source.get("source", "unknown")}**
- Glottolog source records: **{glottolog_source.get("record_count", "unknown")}**; source lineages: **{glottolog_source.get("lineage_count", "unknown")}**
- ISO 639-5 assignment: **{audit_summary["iso639_5_assigned"]}/{lang_count}** ({audit_summary["iso639_5_coverage_percent"]}%)
- ISO 639-5 registry codes: **{audit_summary["iso639_5_registry_codes"]}**
- Glottocode records: **{audit_summary["glottocode_records"]}/{lang_count}**; lineages: **{audit_summary["lineage_records"]}/{lang_count}**
"""
    if uralic_warning:
        md += f"\n**{uralic_warning}**\n"

    if left_out_lines:
        md += f"\n## {LEFT_OUT_TITLE}\n"
        md += "".join(f"- {line}\n" for line in left_out_lines)

    md += "\n---\n"
    for key, title in TITLES.items():
        out = results[key]["stdout"] or "No output"
        err = results[key]["stderr"]
        md += f"\n## {title} Validation Output\n{out}\n"
        if err:
            md += f"\n**stderr:**\n```\n{err}\n```\n"

    md += "\n---\n"
    packed = data_dir / "validation" / TIER_FILENAMES[tier]
    md_path = report_path(packed, ".md")
    _atomic_write_text(md_path, md)

    def render_errors(title: str, error_list: list[str]) -> str:
        if not error_list:
            return (
                f"<h3>{html.escape(title)}</h3>"
                f"<p class='ok'>No errors.</p>"
            )
        rows = "".join(
            f"<tr><td>{html.escape(e)}</td></tr>" for e in error_list
        )
        return (
            f"<h3>{html.escape(title)}</h3>"
            f"<table border='1' cellpadding='5' cellspacing='0'>"
            f"<tr><th>Error</th></tr>{rows}</table>"
        )

    errors_html = ""
    errors_html += render_errors("BCP-47 Errors", errors_json["bcp47"])
    errors_html += render_errors(
        "Fallback Errors", errors_json["fallbacks"]
    )
    errors_html += render_errors("ISO Errors", errors_json["iso"])
    errors_html += render_errors(
        "ISO 639-5 Registry Errors", errors_json["iso639_5_codes"]
    )
    for key in ("pos_stats", "glottolog", "datasets", "language_files"):
        errors_html += render_errors(f"{TITLES[key]} Errors", errors_json[key])

    html_content = f"""<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>{report_title}</title>
<style>
body {{ font-family: Arial, sans-serif; margin: 40px; }}
pre {{ background: #f0f0f0; padding: 10px; border-radius: 6px; white-space: pre-wrap; }}
.ok {{ color: green; font-weight: bold; }}
.err {{ color: red; font-weight: bold; }}
table {{ border-collapse: collapse; margin-bottom: 20px; }}
th, td {{ border: 1px solid #ccc; padding: 5px; }}
</style>
</head>
<body>
<h1>{report_title}</h1>
<p><strong>Generated:</strong> {timestamp}</p>
<p><strong>Dataset:</strong> {dataset.name}</p>

<h2>Summary</h2>
<ul>
  <li>Total languages: <strong>{lang_count}</strong></li>
  <li>BCP‑47 validation: <span class="{'ok' if not errors_json['bcp47'] else 'err'}">{status('bcp47')}</span></li>
  <li>Fallback validation: <span class="{'ok' if not errors_json['fallbacks'] else 'err'}">{status('fallbacks')}</span></li>
  <li>ISO validation: <span class="{'ok' if not errors_json['iso'] else 'err'}">{status('iso')}</span></li>
  <li>ISO 639-5 registry check: <span class="{'ok' if not errors_json['iso639_5_codes'] else 'err'}">{status('iso639_5_codes')}</span></li>
  <li>POS statistics validation: <span class="{'ok' if not errors_json['pos_stats'] else 'err'}">{status('pos_stats')}</span></li>
  <li>Glottolog validation: <span class="{'ok' if not errors_json['glottolog'] else 'err'}">{status('glottolog')}</span></li>
  <li>{TITLES["datasets"]} validation: <span class="{'ok' if not errors_json['datasets'] else 'err'}">{status('datasets')}</span></li>
  <li>{TITLES["language_files"]} validation: <span class="{'ok' if not errors_json['language_files'] else 'err'}">{status('language_files')}</span></li>
  <li>Glottolog source: <strong>{html.escape(str(glottolog_source.get('source', 'unknown')))}</strong>; source records: <strong>{glottolog_source.get('record_count', 'unknown')}</strong></li>
  <li>ISO 639-5 assignment: <strong>{audit_summary['iso639_5_assigned']}/{lang_count}</strong> ({audit_summary['iso639_5_coverage_percent']}%); registry codes: <strong>{audit_summary['iso639_5_registry_codes']}</strong></li>
  <li>Glottocode records: <strong>{audit_summary['glottocode_records']}/{lang_count}</strong>; lineages: <strong>{audit_summary['lineage_records']}/{lang_count}</strong></li>
</ul>
"""
    if uralic_warning:
        html_content += (
            f"<p style='color:red; font-weight:bold;'>"
            f"{html.escape(uralic_warning)}</p>\n"
        )

    if left_out_lines:
        rows = "".join(
            f"  <li>{html.escape(line)}</li>\n" for line in left_out_lines
        )
        html_content += f"<h2>{LEFT_OUT_TITLE}</h2>\n<ul>\n{rows}</ul>\n"

    for key, title in TITLES.items():
        out = results[key]["stdout"] or "No output"
        err = results[key]["stderr"]
        html_content += (
            f"<h2>{title} Validation Output</h2>\n"
            f"<pre>{html.escape(out)}"
        )
        if err:
            html_content += f"\n{html.escape(err)}"
        html_content += "</pre>\n"

    html_content += (
        f"<h2>Detailed Validation Errors</h2>\n"
        f"{errors_html}\n</body></html>"
    )

    html_path = report_path(packed, ".html")
    _atomic_write_text(html_path, html_content)

    log.info("Markdown: %s", md_path)
    log.info("HTML: %s", html_path)

    print()
    print(DATASET_TITLES[tier])
    print(f"Languages: {lang_count}")
    print(f"BCP-47: {status('bcp47')}")
    print(f"Fallback: {status('fallbacks')}")
    print(f"ISO: {status('iso')}")
    for key in ("pos_stats", "glottolog", "datasets", "language_files"):
        print(f"{TITLES[key]}: {status(key)}")
    print(
        "ISO 639-5: "
        f"{audit_summary['iso639_5_assigned']}/{lang_count} "
        f"({audit_summary['iso639_5_coverage_percent']}%)"
    )
    return errors_json


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Run the validators and write a report of each dataset.",
    )
    parser.parse_args(argv)
    configure_logging(
        format="%(levelname)s %(message)s",
    )

    try:
        generate_report()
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
