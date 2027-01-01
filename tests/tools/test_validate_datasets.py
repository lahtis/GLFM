"""Tests for glfm.tools.validate_datasets. The languages are made up."""

import copy
import gzip
import json
import sys

import pytest

from glfm.tools import validate_datasets as validator


def _language(code, *neighbors, **fields):
    return {
        "id": code, "iso639_3": code, "bcp47": f"{code}-Latn",
        "default_script": "Latn", "default_region": "001", "written": True,
        "written_scripts": ["Latn"], "language_type": "L",
        "distance_type": "made-up",
        "nearest_languages": [
            {"lang": other, "distance": number / 10}
            for number, other in enumerate(neighbors)
        ],
        **fields,
    }


RESEARCH = {
    "aaa": _language("aaa", "bbb", "ccc", "ddd"),
    "bbb": _language("bbb", "aaa"),
    # Extinct, and not written
    "ccc": _language("ccc", language_type="E"),
    "ddd": _language("ddd"),
}
LANG2VEC = ("nearest_languages", "distance_type")
CONSUMER = {
    code: {k: v for k, v in RESEARCH[code].items() if k not in LANG2VEC}
    for code in ("aaa", "bbb")
}
STATUS = {"ddd": {"writing_status": "unwritten"}}


@pytest.fixture
def run(monkeypatch, tmp_path):
    """Return a function that validates the datasets and returns the errors."""
    monkeypatch.setattr(validator, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["validate_datasets"])
    # Not the settings of the user
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))

    def write(name, data):
        text = json.dumps(data)
        (tmp_path / name).write_text(text)
        (tmp_path / f"{name}.gz").write_bytes(gzip.compress(text.encode()))

    def _run(research=RESEARCH, consumer=CONSUMER, change=None):
        write("unified_languages.json", research)
        write("languages_top20.json", consumer)
        (tmp_path / "writing_status.json").write_text(json.dumps(STATUS))
        if change:
            change(tmp_path)
        code = validator.main()
        path = tmp_path / "validation" / "dataset_errors.json"
        errors = json.loads(path.read_text()) if path.exists() else []
        assert code == bool(errors)
        return errors

    return _run


def test_good_datasets_have_no_errors(run, capsys):
    assert run() == []
    assert "Datasets validation OK" in capsys.readouterr().out


@pytest.mark.parametrize(("code", "fields", "message"), [
    ("aaa", {"id": "xxx"}, "aaa: id is 'xxx'"),
    ("aaa", {"bcp47": ""}, "aaa: no bcp47"),
    ("aaa", {"bcp47": "bbb-Latn"}, "also of another language"),
    ("aaa", {"written_scripts": []}, "written_but_empty_scripts"),
    ("aaa", {"distance_type": ""}, "without distance_type"),
    ("aaa", _language("aaa", "zzz"), "unknown nearest languages ['zzz']"),
    ("aaa", _language("aaa", "aaa"), "is its own nearest language"),
    ("aaa", _language("aaa", "bbb", "bbb"), "repeated nearest languages"),
    ("aaa", {"nearest_languages": [
        {"lang": "bbb", "distance": 0.2}, {"lang": "ccc", "distance": 0.1},
    ]}, "wrong order"),
    ("aaa", {"nearest_languages": [{"lang": "bbb"}]}, "structure"),
])
def test_errors_of_the_research_dataset(run, code, fields, message):
    research = copy.deepcopy(RESEARCH)
    research[code].update(fields)
    assert any(message in error for error in run(research=research))


def test_errors_of_the_consumer_dataset(run):
    wrong = {
        "aaa": {**CONSUMER["aaa"], "name": "other"},
        "ddd": _language("ddd"),
    }
    errors = run(consumer=wrong)
    assert "bbb: missing from the consumer dataset" in errors
    assert "ddd: must not be in the consumer dataset" in errors
    assert any(error.startswith("aaa: the consumer") for error in errors)


def test_relatives_of_the_consumer_dataset(run):
    related = [{"lang": "bbb"}, {"lang": "ccc"}]
    research = copy.deepcopy(RESEARCH)
    consumer = copy.deepcopy(CONSUMER)
    research["aaa"]["related_languages"] = related
    consumer["aaa"]["related_languages"] = related[:1]
    assert run(research, consumer) == []
    # ccc is extinct, so it is not in the consumer dataset.
    consumer["aaa"]["related_languages"] = related
    assert len(run(research, consumer)) == 1


def test_data_of_lang2vec_must_not_be_in_the_consumer_dataset(run):
    errors = run(consumer={**CONSUMER, "aaa": RESEARCH["aaa"]})
    assert errors == [
        "aaa: the consumer dataset has other data than the research dataset"
    ]


@pytest.mark.parametrize(("name", "content", "message"), [
    ("unified_languages.json.gz", gzip.compress(b"{}"), "other data"),
    ("languages_top20.json.gz", b"broken", "Could not read"),
    ("languages_top20.json", b"{", "Invalid JSON"),
    ("unified_languages.json", b"[]", "Expected a JSON object"),
    ("languages_top20.json", None, "Could not read"),
])
def test_broken_files_are_told(run, name, content, message):
    def change(directory):
        if content is None:
            (directory / name).unlink()
        else:
            (directory / name).write_bytes(content)

    assert any(message in error for error in run(change=change))


def test_old_list_is_removed(run, tmp_path):
    assert run(consumer={})
    assert run() == []
    assert not (tmp_path / "validation" / "dataset_errors.json").exists()
