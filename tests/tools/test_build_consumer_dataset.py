"""Tests for glfm.tools.build_consumer_dataset. The languages are made up."""

import gzip
import json

import pytest

from glfm.errors import DataError
from glfm.tools import build_consumer_dataset as builder


def _language(written=True, language_type="L"):
    return {
        "written": written, "language_type": language_type, "family": "X",
    }


LANGUAGES = {
    "aaa": _language(),
    "bbb": _language(),
    "ccc": _language(),
    "ddd": _language(),
    "eee": _language(language_type="E"),
    "fff": _language(written=False),
    "ggg": _language(),
}
STATUS = {
    "aaa": {"writing_status": "written"},
    "bbb": {"writing_status": "unwritten"},
    # Not known, because the sources do not agree
    "ccc": {"writing_status": "", "sil_unwritten": True},
    "ddd": {"writing_status": ""},
    "eee": {"writing_status": "written"},
    # ggg is missing, so it is not known either.
}


@pytest.fixture
def build(monkeypatch, tmp_path):
    """Return a function that builds the dataset and returns it."""
    # Not the settings of the user
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))

    def run(status, languages=LANGUAGES):
        source = tmp_path / "unified_languages.json"
        source.write_text(json.dumps(languages))
        if status is not None:
            (tmp_path / "writing_status.json").write_text(status)
        output = tmp_path / "out.json"
        packed = tmp_path / "out.json.gz"
        builder.build_consumer_dataset(source, output, packed)
        # The research dataset keeps all languages.
        assert json.loads(source.read_text()) == languages
        result = json.loads(output.read_text())
        assert json.loads(gzip.decompress(packed.read_bytes())) == result
        return result

    return run


def test_dead_and_unwritten_languages_are_left_out(build, caplog, capsys):
    result = build(json.dumps(STATUS))
    assert list(result) == ["aaa", "ccc", "ddd", "ggg"]
    text = capsys.readouterr().out
    assert "  unwritten: 1\n" in text
    assert "  type_or_not_written: 2\n" in text
    assert caplog.text == ""


@pytest.mark.parametrize("status", [None, "{", "[1]", '{"bbb": 1}', '{"bbb": {}}'])
def test_missing_status_file_causes_a_warning(build, caplog, status):
    result = build(status)
    assert list(result) == ["aaa", "bbb", "ccc", "ddd", "ggg"]
    assert "glfm.tools.build_writing_status" in caplog.text


def test_sign_languages_are_left_out(build, capsys):
    sign = _language()
    sign["glottolog"] = {"lineage": ["asli1244", "sign1238"]}
    languages = {**LANGUAGES, "sss": sign}
    result = build(json.dumps(STATUS), languages=languages)
    assert list(result) == ["aaa", "ccc", "ddd", "ggg"]
    assert "  left_out_group: 1\n" in capsys.readouterr().out


def test_merged_data_is_kept_without_the_relatives_that_are_left_out(build):
    related = [{"lang": code} for code in ("bbb", "ccc", "eee", "ggg")]
    languages = {**LANGUAGES, "aaa": {
        **LANGUAGES["aaa"], "native_name": "Alfa", "related_languages": related,
    }}
    result = build(json.dumps(STATUS), languages=languages)
    assert result["aaa"]["native_name"] == "Alfa"
    assert result["aaa"]["related_languages"] == [{"lang": "ccc"}, {"lang": "ggg"}]


def test_types_of_the_languages_are_in_the_settings(build, monkeypatch):
    languages = {
        **LANGUAGES,
        "con": _language(language_type="C"),
        "cun": _language(language_type="C", written=False),
        "his": _language(language_type="H"),
        "non": _language(language_type=""),
    }
    monkeypatch.delenv("GLFM_CONSUMER_LANGUAGE_TYPES", raising=False)
    # Constructed languages are in the dataset, if they are written.
    living = ["aaa", "ccc", "ddd", "ggg"]
    status = json.dumps(STATUS)
    assert list(build(status, languages)) == [*living, "con", "non"]
    monkeypatch.setenv("GLFM_CONSUMER_LANGUAGE_TYPES", "L")
    assert list(build(status, languages)) == [*living, "non"]


def test_files_have_the_same_format_as_json_dump(tmp_path):
    data = {"aaa": {"name": "Ä\n", "list": [1, {}], "x": {"y": []}}, "bbb": {}}
    path, packed = tmp_path / "a.json", tmp_path / "a.json.gz"
    for languages in (data, {}):
        builder.write_dataset(path, packed, iter(languages.items()))
        assert path.read_text(encoding="utf-8") == json.dumps(
            languages, ensure_ascii=False, indent=2
        )
        assert gzip.decompress(packed.read_bytes()).decode() == json.dumps(
            languages, ensure_ascii=False, separators=(",", ":")
        )


def test_broken_database_keeps_the_old_dataset(tmp_path, monkeypatch):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    source, output = tmp_path / "unified_languages.json", tmp_path / "out.json"
    packed = tmp_path / "out.json.gz"
    source.write_text(json.dumps(LANGUAGES)[:-1])
    output.write_text("old")
    packed.write_text("old")
    with pytest.raises(DataError, match="Invalid JSON"):
        builder.build_consumer_dataset(source, output, packed)

    def broken():
        yield "aaa", {}
        raise DataError("broken", source="test")

    with pytest.raises(DataError, match="broken"):
        builder.write_dataset(output, packed, broken())
    assert output.read_text() == packed.read_text() == "old"
    assert not list(tmp_path.glob("*.tmp"))
