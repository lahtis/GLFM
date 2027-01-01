"""The build step fills written_scripts. The data is made up."""

import pytest

import glfm.build_unified as builder
from glfm.logic.collect_scripts import collect_scripts
from glfm.show import format_language
from glfm.tools.all_language_tests import validate


@pytest.fixture
def unified(monkeypatch):
    def iso(code, short=""):
        return {"name": code, "iso639_1": short, "iso639_3": code}

    sources = {
        "load_iso_639": {
            "aaa": iso("aaa", "aa"), "bbb": iso("bbb"), "ccc": iso("ccc"),
            "ddd": iso("ddd"), "eee": iso("eee"),
            "fff": iso("fff"), "ggg": iso("ggg"),
        },
        "load_iso_639_5": {},
        "load_wiktionary_languages": {},
        "load_written_languages": {"bbb": {"scripts": ["Arab", "Grek"]}},
        "load_glottolog": {},
        "load_pos_stats": {},
        "load_uralic_languages": {"zzz"},
        "load_override_scripts": {},
        # The scripts of aaa and bbb are known, so these are not used.
        "load_writing_status": {
            "aaa": ["Grek"], "bbb": ["Hebr"], "eee": ["Cyrl", "Latn"],
        },
    }
    for name, data in sources.items():
        monkeypatch.setattr(builder, name, lambda data=data: data)
    monkeypatch.setattr(
        builder, "load_cldr_likely_subtags",
        lambda _config: {"aa": "aa-Latn-XA", "ddd": "ddd-Latn-XA"},
    )
    monkeypatch.setattr(
        builder, "load_cldr_language_scripts",
        lambda _config: {
            "aa": ["Cyrl", "Latn", "Arab"], "bbb": ["Latn"], "ccc": ["Cyrl"],
        },
    )
    monkeypatch.setattr(
        builder, "load_cldr_macrolanguages",
        # The script of eee is already known, and CLDR does not know zz.
        lambda _config: {
            "bbb": "aa", "eee": "aa", "fff": "aa", "ggg": "zz",
        },
    )
    return builder.build_unified({})


def test_written_scripts_has_all_scripts_and_the_default_first(unified):
    assert unified["aaa"]["default_script"] == "Latn"
    assert unified["aaa"]["written_scripts"] == ["Latn", "Cyrl", "Arab"]
    assert unified["bbb"]["written_scripts"] == ["Arab", "Grek", "Latn"]
    assert unified["ddd"]["written_scripts"] == ["Latn"]


def test_other_fields_do_not_change(unified):
    # Without a default script, the language is still not written.
    assert unified["ccc"]["written"] is False
    assert unified["ccc"]["written_scripts"] == []
    assert unified["aaa"]["bcp47"] == "aa-Latn-XA"
    assert validate(unified)[1] == []


def test_missing_script_is_filled_in(unified):
    assert unified["eee"]["default_script"] == "Cyrl"
    assert unified["eee"]["written_scripts"] == ["Cyrl", "Latn"]
    assert unified["eee"]["written"] is True
    # The region is not known, so it is not in the tag.
    assert unified["eee"]["bcp47"] == "eee-Cyrl"


def test_missing_script_is_that_of_the_macrolanguage(unified):
    assert unified["fff"]["default_script"] == "Latn"
    assert unified["fff"]["written_scripts"] == ["Latn"]
    # The region of the macrolanguage is not used.
    assert unified["fff"]["default_region"] == "001"
    assert unified["fff"]["bcp47"] == "fff-Latn"
    assert unified["ggg"]["written"] is False


def test_known_script_is_not_replaced(unified):
    assert unified["aaa"]["written_scripts"] == ["Latn", "Cyrl", "Arab"]
    assert unified["bbb"]["default_script"] == "Arab"
    assert "Hebr" not in unified["bbb"]["written_scripts"]


def test_show_lists_the_other_scripts(unified):
    assert "Latn (also Cyrl, Arab)" in format_language(unified, "aaa", 0)
    assert "also" not in format_language(unified, "ddd", 0)


def test_special_codes_and_repeated_scripts_are_left_out():
    assert collect_scripts("Latn", ["Zxxx", "Latn", "Cyrl"], ["Cyrl", ""]) == [
        "Latn", "Cyrl"
    ]


def test_default_script_must_be_first(unified):
    unified["aaa"]["written_scripts"].reverse()
    errors = validate(unified)[1]
    assert [e["type"] for e in errors] == ["default_script_is_not_first"]


def test_distance_fields_are_empty_before_the_distances(unified):
    for entry in unified.values():
        assert entry["distance_type"] == entry["distance_source"] == ""
        assert entry["distance_bases"] == entry["nearest_languages"] == []
