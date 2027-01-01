"""Tests for glfm.tools.build_consumer_dataset. The languages are made up."""

import gzip
import json

import pytest

from glfm.tools import build_consumer_dataset as builder


def _language(*neighbors, written=True, language_type="L"):
    return {
        "written": written, "language_type": language_type, "family": "X",
        "nearest_languages": [
            {"lang": code, "distance": number / 10}
            for number, code in enumerate(neighbors)
        ],
    }


LANGUAGES = {
    "aaa": _language("bbb", "ccc", "ddd", "eee", "fff", "ggg"),
    "bbb": _language("aaa"),
    "ccc": _language("aaa"),
    "ddd": _language("aaa"),
    "eee": _language("aaa", language_type="E"),
    "fff": _language("aaa", written=False),
    "ggg": _language("bbb"),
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

    def run(status, top_k=20, languages=LANGUAGES):
        source = tmp_path / "unified_languages.json"
        source.write_text(json.dumps(languages))
        if status is not None:
            (tmp_path / "writing_status.json").write_text(status)
        output = tmp_path / "out.json"
        packed = tmp_path / "out.json.gz"
        builder.build_consumer_dataset(source, output, packed, top_k)
        # The research dataset keeps all languages.
        assert json.loads(source.read_text()) == languages
        result = json.loads(output.read_text())
        assert json.loads(gzip.decompress(packed.read_bytes())) == result
        return result

    return run


def _neighbors(language):
    return [item["lang"] for item in language["nearest_languages"]]


def test_dead_and_unwritten_languages_are_left_out(build, caplog, capsys):
    result = build(json.dumps(STATUS))
    assert list(result) == ["aaa", "ccc", "ddd", "ggg"]
    assert _neighbors(result["aaa"]) == ["ccc", "ddd", "ggg"]
    assert _neighbors(result["ggg"]) == []
    text = capsys.readouterr().out
    assert "  unwritten: 1\n" in text
    assert "  not_living_written: 2\n" in text
    assert caplog.text == ""


def test_next_neighbor_replaces_an_unwritten_one(build):
    result = build(json.dumps(STATUS), top_k=2)
    assert _neighbors(result["aaa"]) == ["ccc", "ddd"]


@pytest.mark.parametrize("status", [None, "{", "[1]", '{"bbb": 1}', '{"bbb": {}}'])
def test_missing_status_file_causes_a_warning(build, caplog, status):
    result = build(status)
    assert list(result) == ["aaa", "bbb", "ccc", "ddd", "ggg"]
    assert "glfm.tools.build_writing_status" in caplog.text


def test_sign_languages_are_left_out(build, capsys):
    sign = _language("aaa")
    sign["glottolog"] = {"lineage": ["asli1244", "sign1238"]}
    languages = {**LANGUAGES, "sss": sign}
    languages["ccc"] = _language("sss", "aaa")
    result = build(json.dumps(STATUS), languages=languages)
    assert list(result) == ["aaa", "ccc", "ddd", "ggg"]
    assert _neighbors(result["ccc"]) == ["aaa"]
    assert "  left_out_group: 1\n" in capsys.readouterr().out


def test_merged_data_is_kept_without_the_relatives_that_are_left_out(build):
    related = [{"lang": code} for code in ("bbb", "ccc", "eee", "ggg")]
    languages = {**LANGUAGES, "aaa": {
        **LANGUAGES["aaa"], "native_name": "Alfa", "related_languages": related,
    }}
    result = build(json.dumps(STATUS), languages=languages)
    assert result["aaa"]["native_name"] == "Alfa"
    assert result["aaa"]["related_languages"] == [{"lang": "ccc"}, {"lang": "ggg"}]
