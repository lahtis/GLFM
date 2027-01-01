"""Tests for glfm.tools.build_related_languages. The data is made up."""

import json
import sys

import pytest

from glfm import show
from glfm.errors import OperationalError
from glfm.tools import build_related_languages as builder
from glfm.tools.build_consumer_dataset import consumer_codes


def _language(lineage=None, place=(None, None), **fields):
    return {
        "name": "X", "written": True, "language_type": "L", "iso639_1": "",
        "glottolog": {
            "lineage": lineage, "latitude": place[0], "longitude": place[1],
        },
        **fields,
    }


LANGUAGES = {
    "aaa": _language(["low", "mid", "top"], (0.0, 0.0)),
    # The same groups, but farther than bbc
    "bbb": _language(["low", "mid", "top"], (0.0, 20.0)),
    "bbc": _language(["low", "mid", "top"], (0.0, 10.0)),
    # A group of its own inside the same group
    "ccc": _language(["own", "low", "mid", "top"]),
    # Very near on the map, but not as near in the tree
    "ddd": _language(["mid", "top"], (0.0, 0.1)),
    "eee": _language(["other"], (0.0, 0.0)),
    "fff": _language([], (0.0, 0.0)),
    # These are not relatives of others.
    "old": _language(["low", "mid", "top"], (0.0, 0.0), language_type="E"),
    "non": _language(["low", "mid", "top"], (0.0, 0.0), written=False),
    "unw": _language(["low", "mid", "top"], (0.0, 0.0)),
}


def _related(result, code):
    return [item["lang"] for item in result[code]["related_languages"]]


def _build(
    languages=LANGUAGES, macro=None, limit=9, ignored=(), two=0, likely=None,
):
    return builder.build_related_languages(
        languages, macro or {}, likely or {},
        consumer_codes(languages, {"unw"}, set(), {"L"}), limit, two, ignored
    )


def test_the_tree_is_first_and_the_distance_second():
    result = _build()
    assert result.keys() == LANGUAGES.keys()
    assert result["aaa"] == {
        "lineage_of": "aaa",
        "region_language": "",
        "related_languages": [
            {"lang": "bbc", "group": "low", "shared_groups": 3, "distance_km": 1112},
            {"lang": "bbb", "group": "low", "shared_groups": 3, "distance_km": 2224},
            {"lang": "ccc", "group": "low", "shared_groups": 3, "distance_km": None},
            {"lang": "ddd", "group": "mid", "shared_groups": 2, "distance_km": 11},
        ],
    }


def test_neighbors_on_the_map_are_not_relatives():
    result = _build()
    assert _related(result, "eee") == []
    assert result["fff"] == {
        "lineage_of": "", "related_languages": [], "region_language": "",
    }


def test_dead_and_unwritten_languages_have_relatives_but_are_not_relatives():
    result = _build()
    for code in ("old", "non", "unw"):
        assert _related(result, code) == ["aaa", "bbc", "bbb", "ccc", "ddd"]


def test_number_of_relatives():
    assert _related(_build(limit=2), "aaa") == ["bbc", "bbb"]
    assert _related(_build(limit=0), "aaa") == []


def test_ignored_groups_do_not_make_relatives():
    result = _build(ignored=("mid", "top"))
    assert _related(result, "aaa") == ["bbc", "bbb", "ccc"]
    assert result["aaa"]["related_languages"][0]["shared_groups"] == 1
    assert _related(result, "ddd") == []


def test_macrolanguage_has_the_place_of_its_language():
    languages = {**LANGUAGES, "mmm": _language(iso639_1="mm")}
    result = _build(languages, {"aaa": "mm"})
    assert result["mmm"]["lineage_of"] == "aaa"
    assert _related(result, "mmm")[:2] == ["aaa", "bbc"]
    assert _related(result, "aaa")[0] == "mmm"
    # Two languages: nothing tells which of them is right.
    result = _build(languages, {"aaa": "mm", "bbb": "mmm"})
    assert result["mmm"]["lineage_of"] == ""
    assert _related(result, "mmm") == []


def test_relatives_with_two_letters_are_added_to_the_end():
    short = {
        code: {**LANGUAGES[code], "iso639_1": code[:2]}
        for code in ("bbb", "ccc", "ddd", "eee", "old")
    }
    languages = {**LANGUAGES, **short}
    # bbc is the nearest. The dead and the unrelated languages are not added.
    for two, expected in (
        (0, ["bbc"]), (1, ["bbc", "bbb"]), (2, ["bbc", "bbb", "ccc"]),
        (9, ["bbc", "bbb", "ccc", "ddd"]),
    ):
        assert _related(_build(languages, limit=1, two=two), "aaa") == expected
    # The ones among the nearest are counted.
    assert _related(_build(languages, limit=2, two=1), "aaa") == ["bbc", "bbb"]


def test_main_language_of_the_region():
    likely = {
        "und": "bb-Latn-XB", "und-XA": "aa-Latn-XA", "und-XC": "ccc-Latn-XC",
        "und-XZ": "zz-Latn-XZ",
    }
    regions = {
        "bbc": "XA", "ccc": "XC", "ddd": "XX", "eee": "001", "fff": "",
        "old": "XZ",
    }
    languages = {
        code: {**entry, "default_region": regions.get(code)}
        for code, entry in LANGUAGES.items()
    }
    languages["aaa"]["iso639_1"] = "aa"
    languages["bbb"]["iso639_1"] = "bb"
    result = _build(languages, likely=likely)
    found = {
        code: result[code]["region_language"] for code in (*regions, "non")
    }
    assert found == {
        "bbc": "aaa", "ccc": "ccc",
        # No rule of its own
        "ddd": "bbb",
        # The world, no region, and a language that is not in the database
        "eee": "", "fff": "", "old": "", "non": "",
    }


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(builder, "load_cldr_macrolanguages", lambda config: {})
    monkeypatch.setattr(builder, "load_cldr_likely_subtags", lambda config: {})
    # Not the settings of the user
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setattr(sys, "argv", ["build_related_languages"])
    (tmp_path / "unified_languages.json").write_text(json.dumps(LANGUAGES))
    (tmp_path / "writing_status.json").write_text(
        '{"unw": {"writing_status": "unwritten"}}'
    )
    return tmp_path


def test_main_writes_the_file(data_dir, capsys):
    assert builder.main() == 0
    saved = json.loads((data_dir / show.RELATED_FILENAME).read_text())
    assert saved == _build()
    assert "With relatives: 8" in capsys.readouterr().out


@pytest.mark.parametrize("text", [None, "{", "[]", '{"aaa": {"glottolog": 1}}'])
def test_old_file_is_kept_if_the_database_is_broken(data_dir, text):
    database = data_dir / "unified_languages.json"
    if text is None:
        database.unlink()
    else:
        database.write_text(text)
    path = data_dir / show.RELATED_FILENAME
    path.write_text("{}")
    assert builder.main() == 1
    assert path.read_text() == "{}"


def test_old_file_is_kept_if_cldr_does_not_answer(data_dir, monkeypatch):
    def fail(config):
        raise OperationalError("down", source="cldr", kind="timeout")

    monkeypatch.setattr(builder, "load_cldr_macrolanguages", fail)
    path = data_dir / show.RELATED_FILENAME
    path.write_text("{}")
    assert builder.main() == 1
    assert path.read_text() == "{}"
