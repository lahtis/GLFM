# src/glfm/tools/copy_datasets.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Copy the packed datasets to the output directory, from which they are read.

Only validated datasets are copied: the validation report must have been made of
the same files, and no validator may have found errors. Otherwise the old files
stay in the output directory. The reports are put inside the packed datasets, so
that they are always with them, and next to them for reading.
"""

import argparse
import logging
import os
import zlib
from pathlib import Path

from glfm.download import TIER_FILENAMES
from glfm.error_lists import read_json_object
from glfm.errors import DataError, OperationalError
from glfm.logs import configure_logging
from glfm.packages import REPORT_FIELDS, add_reports, report_path, write_reports
from glfm.paths import get_data_dir, get_output_dir
from glfm.tools.generate_report import ERRORS_FILENAME, file_sum

log = logging.getLogger(__name__)


def check_report(data_dir: Path) -> None:
    """Raise DataError if the datasets have not passed the validation."""
    path = data_dir / "validation" / ERRORS_FILENAME
    report = read_json_object(path)
    sums = report.get("datasets_sha256")
    for tier in TIER_FILENAMES:
        errors = report.get(tier)
        codes = errors.get("returncodes") if isinstance(errors, dict) else None
        if not isinstance(sums, dict) or not isinstance(codes, dict) or not codes:
            raise DataError(
                f"{path} is from an older version. Run first: "
                f"glfm pipeline --only report", source=path.name,
            )
        if failed := [name for name, code in codes.items() if code != 0]:
            raise DataError(
                f"The validation of the {tier} dataset found errors: "
                f"{', '.join(failed)}. See {path}", source=path.name,
            )
    for name in TIER_FILENAMES.values():
        checked = sums.get(name) if isinstance(sums, dict) else None
        if checked is None or file_sum(data_dir / name) != checked:
            raise DataError(
                f"{name} is missing or has changed after the validation. Run "
                f"first: glfm pipeline --only report", source=name,
            )


def read_dataset_reports(data_dir: Path, name: str) -> dict[str, bytes]:
    """Read the reports of one dataset. They must not tell the directories."""
    dataset = data_dir / "validation" / name
    reports = {
        ending: report_path(dataset, ending).read_bytes()
        for ending in REPORT_FIELDS.values()
    }
    for directory in (data_dir, Path.home()):
        if any(str(directory).encode() in text for text in reports.values()):
            raise DataError(
                "The report has directories of this computer. Run first: "
                "glfm pipeline --only report", source=name,
            )
    return reports


def copy_datasets(data_dir: Path, output_dir: Path) -> list[Path]:
    """Copy the datasets with their own reports inside them.

    The old ones are replaced when all have been copied.
    """
    copies = []
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
        for name in TIER_FILENAMES.values():
            reports = read_dataset_reports(data_dir, name)
            package = add_reports((data_dir / name).read_bytes(), reports)
            tmp = output_dir / f"{name}.tmp"
            with open(tmp, "wb") as f:
                f.write(package)
                f.flush()
                os.fsync(f.fileno())
            copies.append((package, tmp, output_dir / name))
        for package, tmp, path in copies:
            tmp.replace(path)
            write_reports(package, path)
    except (OSError, EOFError, zlib.error) as e:
        raise OperationalError(
            f"Could not copy the datasets to {output_dir}: {e}",
            source="filesystem",
            kind="transport",
        ) from e
    return [path for _package, _tmp, path in copies]


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog=prog,
        description=(
            "Copy the validated datasets to the output directory, from which "
            "glfm show reads them."
        ),
    )
    parser.parse_args(argv)
    configure_logging(format="%(levelname)s %(message)s")
    data_dir = get_data_dir()
    try:
        check_report(data_dir)
        paths = copy_datasets(data_dir, get_output_dir())
    except (OperationalError, DataError) as exc:
        log.error("The datasets were not copied: %s", exc)
        return 1
    for path in paths:
        print(f"Done: {path} ({path.stat().st_size / 1000:,.1f} kB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
