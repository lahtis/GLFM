"""The validators remove their old lists of errors. The data is made up."""

import json
import sys

import pytest

from glfm.loaders import load_iso_639
from glfm.tools import (
    validate_fallbacks,
    validate_glottolog,
    validate_iso_consistency,
    validate_pos_stats,
)

GOOD = {"aaa": {
    "iso639_3": "aaa", "fallback": "aaa", "pos_stats": {"noun": 1},
    "glottolog": {},
}}

# The validator, its file, and a change that is an error
VALIDATORS = [
    (validate_fallbacks, "fallback_errors.json", {"fallback": "zzz"}),
    (validate_glottolog, "glottolog_errors.json", {"glottolog": {
        "glottocode": "wrong", "latitude": 999,
    }}),
    (validate_iso_consistency, "iso_errors.json", {"iso639_3": "wrong"}),
    (validate_pos_stats, "pos_stats_errors.json", {"pos_stats": {"noun": -1}}),
]


@pytest.fixture
def run(monkeypatch, tmp_path):
    def _run(validator, change):
        data = {"aaa": {**GOOD["aaa"], **change}}
        (tmp_path / "unified_languages.json").write_text(json.dumps(data))
        return validator.main()

    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setattr(sys, "argv", ["validator"])
    monkeypatch.setattr(load_iso_639, "load_iso_639_5", lambda: {"xxx": {}})
    for validator, _name, _change in VALIDATORS:
        monkeypatch.setattr(validator, "get_data_dir", lambda: tmp_path)
    return _run


@pytest.mark.parametrize(("validator", "name", "change"), VALIDATORS)
def test_old_list_is_removed_when_there_are_no_errors(
    run, tmp_path, validator, name, change
):
    path = tmp_path / "validation" / name
    assert run(validator, {}) == 0  # There is no list to remove.
    assert run(validator, change) == 1
    assert json.loads(path.read_text())
    other = path.with_name("other.json")
    other.write_text("[]")

    assert run(validator, {}) == 0
    assert not path.exists()
    assert other.exists()


@pytest.mark.parametrize(("validator", "name", "change"), VALIDATORS)
def test_list_that_cannot_be_removed_is_reported(
    run, tmp_path, caplog, validator, name, change
):
    (tmp_path / "validation" / name).mkdir(parents=True)
    assert run(validator, {}) == 1
    assert "Could not remove" in caplog.text
