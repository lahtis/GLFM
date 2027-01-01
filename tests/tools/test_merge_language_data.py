"""Tests for glfm.tools.merge_language_data. The data is made up."""

import copy
import gzip
import json
import sys

import pytest

from glfm import show
from glfm.tools import merge_language_data as merger

LANGUAGES = {
    "aaa": {"name": "Alpha", "written_scripts": ["Latn", "Arab", "Xxxx"]},
    "bbb": {"name": "Beta", "written_scripts": []},
}
FILES = {
    **{
        name: {
            code: {field: f"{field} of {code}" for field in fields}
            for code in LANGUAGES
        }
        for name, fields in show.FILE_FIELDS.items()
    },
    "region_formats.json": {"aaa": {"aa-XA": {"date_formats": {}}}, "bbb": {}},
    "scripts.json": {
        "Latn": {"direction": "ltr"}, "Arab": {"direction": "rtl"},
        "Cyrl": {"direction": "ltr"},
    },
}


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(merger, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["merge_language_data"])
    (tmp_path / "unified_languages.json").write_text(json.dumps(LANGUAGES))
    for name, data in FILES.items():
        (tmp_path / name).write_text(json.dumps(data))
    return tmp_path


def _read(data_dir):
    path = data_dir / "unified_languages.json"
    data = json.loads(path.read_text())
    packed = data_dir / "unified_languages.json.gz"
    assert json.loads(gzip.decompress(packed.read_bytes())) == data
    return data


def test_every_language_gets_the_data_of_every_file(data_dir):
    assert set(merger.MERGED_FILES) == FILES.keys()
    assert merger.main() == 0
    result = _read(data_dir)
    # Every key is still a language.
    assert list(result) == ["aaa", "bbb"]
    for code, entry in result.items():
        assert entry["name"] == LANGUAGES[code]["name"]
        assert entry["alphabets"] == f"alphabets of {code}"
        for fields in show.FILE_FIELDS.values():
            assert all(entry[field] == f"{field} of {code}" for field in fields)
    assert result["aaa"]["region_formats"] == {"aa-XA": {"date_formats": {}}}
    assert result["aaa"]["script_properties"] == {
        "Latn": {"direction": "ltr"}, "Arab": {"direction": "rtl"},
    }
    assert result["bbb"]["script_properties"] == {}


def test_merging_again_replaces_the_old_data(data_dir):
    merger.main()
    first = _read(data_dir)
    merger.main()
    assert _read(data_dir) == first
    changed = copy.deepcopy(FILES["language_names.json"])
    changed["aaa"]["native_name"] = "new"
    (data_dir / "language_names.json").write_text(json.dumps(changed))
    merger.main()
    first["aaa"]["native_name"] = "new"
    assert _read(data_dir) == first


@pytest.mark.parametrize("text", [None, "{"])
def test_file_that_cannot_be_read_is_left_out(data_dir, caplog, text):
    path = data_dir / "alphabets.json"
    if text is None:
        path.unlink()
    else:
        path.write_text(text)
    assert merger.main() == 0
    result = _read(data_dir)
    assert "alphabets" not in result["aaa"]
    assert "native_name" in result["aaa"]
    assert "alphabets.json is not merged" in caplog.text


def test_broken_database_does_not_change(data_dir):
    path = data_dir / "unified_languages.json"
    for text in ("{", '{"aaa": 1}'):
        path.write_text(text)
        assert merger.main() == 1
        assert path.read_text() == text


def test_differences_are_counted():
    result = merger.merge_language_data(LANGUAGES, FILES)
    for name, data in FILES.items():
        assert merger.count_differences(result, name, data) == 0
    assert merger.count_differences(LANGUAGES, "alphabets.json", {
        "aaa": {"alphabets": {}},
    }) == 1
