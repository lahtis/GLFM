"""Tests for glfm.tools.validate_language_files. The data is made up."""

import copy
import json
import sys

import pytest

from glfm.tools import validate_language_files as validator
from glfm.tools.merge_language_data import merge_language_data

DATES = {"short": "d.M.y"}
RELATIVE = {"lang": "bbb", "group": "g", "shared_groups": 2, "distance_km": 1}
FILES = {
    "writing_status.json": {
        "writing_status": "written", "sil_unwritten": False,
        "scripts_in_use": ["Latn"], "main_script": "Latn",
    },
    "language_formats.json": {
        "text_direction": "ltr", "date_locale": "aa", "date_formats": DATES,
    },
    "region_formats.json": {"aa": {"date_formats": DATES, "time_formats": {}}},
    "language_names.json": {"native_name": "Alfa", "name_locale": "aa"},
    "plural_rules.json": {
        "plural_locale": "aa", "plural_rules": {"aa": {"cardinal": {}}},
    },
    "punctuation.json": {
        "punctuation_locale": "aa",
        "punctuation": {"aa": {"punctuation_marks": "."}},
    },
    "alphabets.json": {
        "alphabet_locale": "aa", "alphabets": {"aa": {"letters": "a"}},
    },
    "related_languages.json": {"lineage_of": "aaa", "related_languages": [
        {"lang": "bbb", "group": "g", "shared_groups": 2, "distance_km": 0},
        {"lang": "ccc", "group": "g", "shared_groups": 2, "distance_km": None},
    ], "region_language": "ccc"},
}
SCRIPT = {
    "direction": "ltr", "has_case": True, "needs_ime": False,
    "breaks_between_letters": None,
}
# A language that nothing is known of
EMPTY = {
    "writing_status.json": {
        "writing_status": "", "sil_unwritten": None, "scripts_in_use": [],
        "main_script": "",
    },
    "language_formats.json": {
        "text_direction": "", "date_locale": "", "date_formats": {},
    },
    "region_formats.json": {},
    "language_names.json": {"native_name": "", "name_locale": ""},
    "plural_rules.json": {"plural_locale": "", "plural_rules": {}},
    "punctuation.json": {"punctuation_locale": "", "punctuation": {}},
    "alphabets.json": {"alphabet_locale": "", "alphabets": {}},
    "related_languages.json": {
        "lineage_of": "", "related_languages": [], "region_language": "",
    },
}


@pytest.fixture
def run(monkeypatch, tmp_path):
    """Return a function that validates the files and returns the errors."""
    monkeypatch.setattr(validator, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["validate_language_files"])

    def _run(change=None, merge=True, database=True):
        files = {
            name: {"aaa": copy.deepcopy(FILES[name]), "bbb": EMPTY[name],
                   "ccc": EMPTY[name]}
            for name in FILES
        }
        if change:
            change(files)
        for name, data in files.items():
            (tmp_path / name).write_text(
                data if isinstance(data, str) else json.dumps(data)
            )
        languages = {"aaa": {}, "bbb": {}, "ccc": {}}
        if merge:
            languages = merge_language_data(languages, {
                name: data for name, data in files.items()
                if isinstance(data, dict)
            })
        if database:
            (tmp_path / "unified_languages.json").write_text(
                json.dumps(languages)
            )
        code = validator.main()
        path = tmp_path / "validation" / "language_file_errors.json"
        errors = json.loads(path.read_text()) if path.exists() else []
        assert code == bool(errors)
        return errors

    return _run


def test_good_files_have_no_errors(run, capsys):
    assert validator.CHECKS.keys() == FILES.keys()
    assert run() == []
    assert "Language files validation OK" in capsys.readouterr().out


@pytest.mark.parametrize(("name", "fields", "message"), [
    ("writing_status.json", {"writing_status": "maybe"}, "unknown"),
    ("writing_status.json", {"sil_unwritten": True}, "does not agree"),
    ("writing_status.json", {"main_script": "Cyrl"}, "main_script"),
    ("writing_status.json", {
        "writing_status": "unwritten", "scripts_in_use": [], "main_script": "",
    }, "no source"),
    ("language_formats.json", {"text_direction": "up"}, "text_direction"),
    ("language_formats.json", {"date_locale": ""}, "do not agree"),
    ("language_formats.json", {"date_formats": {"short": "y"}}, "other dates"),
    ("language_formats.json", {"date_locale": "zz"}, "no dates"),
    ("region_formats.json", {"zz": {"date_formats": {}, "time_formats": {}}},
     "no formats in zz"),
    ("language_names.json", {"native_name": ""}, "do not agree"),
    ("plural_rules.json", {"plural_locale": "zz"}, "wrong structure"),
    ("punctuation.json", {"punctuation": {"aa": {}}}, "no data in aa"),
    ("alphabets.json", {"alphabets": None}, "wrong structure"),
    ("related_languages.json", {"lineage_of": ""}, "without a lineage"),
    ("related_languages.json", {"region_language": "zzz"},
     "not in the database: zzz"),
    ("related_languages.json", {"region_language": None}, "not text"),
    ("related_languages.json", {"lineage_of": "zzz"}, "not in the database: zzz"),
    ("related_languages.json", {"related_languages": None}, "wrong structure"),
    ("related_languages.json", {"related_languages": [RELATIVE, RELATIVE]},
     "many times"),
    ("related_languages.json", {"related_languages": [
        {**RELATIVE, "distance_km": 5}, {**RELATIVE, "lang": "ccc"},
    ]}, "not in order"),
    ("related_languages.json", {"related_languages": [
        {**RELATIVE, "lang": "zzz"},
    ]}, "not in the database: zzz"),
    ("related_languages.json", {"related_languages": [
        {**RELATIVE, "lang": "aaa"},
    ]}, "its own relative"),
])
def test_wrong_entry_is_told(run, name, fields, message):
    errors = run(lambda files: files[name]["aaa"].update(fields))
    assert any("aaa" in error and message in error for error in errors)


def test_every_file_must_have_the_same_languages(run):
    def change(files):
        names = files["language_names.json"]
        names["zzz"] = names.pop("bbb")

    assert run(change) == [
        "language_names.json: bbb is missing",
        "language_names.json: zzz is not a language of the database",
    ]


def test_missing_files_are_told_but_not_errors(run, capsys):
    assert run(lambda files: files.pop("alphabets.json")) == []
    text = capsys.readouterr().out
    assert "does not exist" in text
    assert "alphabets.json" in text


def test_files_must_be_merged_into_the_dataset(run, tmp_path):
    (tmp_path / "scripts.json").write_text(json.dumps({"Latn": SCRIPT}))
    errors = run(merge=False)
    # Also the languages that nothing is known of must have the fields.
    assert "data of alphabets.json (3 languages)" in "\n".join(errors)
    assert len(errors) == len(FILES) + 1
    (tmp_path / "scripts.json").write_text("{")
    assert ["scripts.json" in error for error in run()] == [True]


@pytest.mark.parametrize(("scripts", "message"), [
    ({"Latn": SCRIPT, "Arab": {**SCRIPT, "direction": ""}}, None),
    ({}, "no scripts"),
    ({"latn": SCRIPT}, "latn: not a code"),
    ({"Latn": 1}, "Latn: wrong structure"),
    ({"Latn": {"direction": "ltr"}}, "Latn: wrong structure"),
    ({"Latn": {**SCRIPT, "direction": "up"}}, "unknown direction 'up'"),
    ({"Latn": {**SCRIPT, "has_case": 1}}, "has_case is 1"),
    ({"Latn": {**SCRIPT, "direction": "rtl"}}, "another direction than aaa"),
])
def test_scripts(scripts, message):
    languages = {
        "aaa": {"default_script": "Latn"},
        # CLDR does not know the script, and there is no script.
        "bbb": {"default_script": "Xxxx"}, "ccc": {"default_script": ""},
    }
    formats = {code: {"text_direction": "ltr"} for code in languages}
    errors = validator.validate_scripts(scripts, languages, formats)
    if message is None:
        assert errors == []
    else:
        assert len(errors) == 1
        assert message in errors[0]


def test_missing_file_of_the_scripts_is_told(run, capsys):
    assert run() == []
    assert "scripts.json does not exist" in capsys.readouterr().out


@pytest.mark.parametrize("content", ["{", "[]"])
def test_broken_file_is_an_error(run, content):
    assert len(run(lambda files: files.update(
        {"alphabets.json": content}
    ))) == 1


def test_database_is_needed(run):
    assert "Could not read" in run(database=False)[0]
