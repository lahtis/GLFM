"""Tests for glfm.tools.copy_datasets. The datasets are made up."""

import gzip
import json
import sys

import pytest

from glfm.packages import read_reports
from glfm.tools import copy_datasets as copier
from glfm.tools.generate_report import file_sum

REPORTS = {".md": "# Räportti".encode(), ".html": b"<p>"}
NAMES = ("languages_top20.json.gz", "unified_languages.json.gz")


@pytest.fixture
def copy(monkeypatch, tmp_path):
    """Return a function that copies, and returns the contents of the copies."""
    output = tmp_path / "share"
    output.mkdir()
    (tmp_path / "validation").mkdir()
    for ending, text in REPORTS.items():
        (tmp_path / "validation" / f"validation_report{ending}").write_bytes(text)
    monkeypatch.setattr(copier, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(copier, "get_output_dir", lambda: output)
    monkeypatch.setattr(sys, "argv", ["copy_datasets"])
    for name in NAMES:
        (tmp_path / name).write_bytes(gzip.compress(f"new {name}".encode()))
        (output / name).write_bytes(gzip.compress(b"old"))

    def run(**changes):
        report = {
            "returncodes": {"bcp47": 0, "datasets": 0},
            "datasets_sha256": {name: file_sum(tmp_path / name) for name in NAMES},
            **changes,
        }
        (tmp_path / "validation" / "validation_errors.json").write_text(
            json.dumps(report)
        )
        code = copier.main()
        assert not list(output.glob("*.tmp"))
        packages = {name: (output / name).read_bytes() for name in NAMES}
        texts = {
            name: gzip.decompress(data).decode() for name, data in packages.items()
        }
        for data in packages.values():
            assert read_reports(data) == ({} if code else REPORTS)
        assert texts == {
            name: "old" if code else f"new {name}" for name in NAMES
        }
        return code

    return run


def test_validated_datasets_are_copied(copy, tmp_path):
    assert copy() == 0
    # The originals stay, because the pipeline needs them.
    assert all((tmp_path / name).exists() for name in NAMES)
    reports = {path.name for path in (tmp_path / "share").glob("*report*")}
    assert reports == {
        f"{name}_validation_report{ending}"
        for name in ("languages_top20", "unified_languages") for ending in REPORTS
    }


@pytest.mark.parametrize(("changes", "message"), [
    ({"returncodes": {"bcp47": 0, "datasets": 1}}, "found errors: datasets"),
    ({"returncodes": {}}, "older version"),
    ({"datasets_sha256": None}, "older version"),
    ({"datasets_sha256": {NAMES[0]: "0", NAMES[1]: "0"}}, "has changed"),
    ({"datasets_sha256": {NAMES[0]: None, NAMES[1]: None}}, "is missing"),
])
def test_untested_datasets_are_not_copied(copy, caplog, changes, message):
    assert copy(**changes) == 1
    assert message in caplog.text


def test_report_is_needed(copy, tmp_path, caplog):
    copy()
    (tmp_path / "validation" / "validation_errors.json").unlink()
    assert copier.main() == 1
    assert "Could not read" in caplog.text


def test_report_with_directories_is_not_published(copy, tmp_path, caplog):
    path = tmp_path / "validation" / "validation_report.md"
    path.write_text(f"Reading: {tmp_path}/a.json")
    assert copy() == 1
    assert "directories of this computer" in caplog.text
