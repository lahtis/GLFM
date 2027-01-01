"""Tests for glfm.tools.copy_datasets. The datasets are made up."""

import json
import sys

import pytest

from glfm.tools import copy_datasets as copier
from glfm.tools.generate_report import file_sum

NAMES = ("languages_top20.json.gz", "unified_languages.json.gz")


@pytest.fixture
def copy(monkeypatch, tmp_path):
    """Return a function that copies, and returns the contents of the copies."""
    output = tmp_path / "validation" / "output"
    output.mkdir(parents=True)
    monkeypatch.setattr(copier, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(copier, "get_output_dir", lambda: output)
    monkeypatch.setattr(sys, "argv", ["copy_datasets"])
    for name in NAMES:
        (tmp_path / name).write_text(f"new {name}")
        (output / name).write_text("old")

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
        assert {path.name for path in output.iterdir()} == set(NAMES)
        texts = {name: (output / name).read_text() for name in NAMES}
        assert texts == {
            name: "old" if code else f"new {name}" for name in NAMES
        }
        return code

    return run


def test_validated_datasets_are_copied(copy, tmp_path):
    assert copy() == 0
    # The originals stay, because the pipeline needs them.
    assert all((tmp_path / name).exists() for name in NAMES)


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
