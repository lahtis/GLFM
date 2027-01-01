"""Text directions and date formats. The CLDR package is made up."""

import gzip
import hashlib
import io
import json
import sys
import zipfile
from email.message import Message

import pytest

from glfm import cli, show
from glfm.config import load_config
from glfm.errors import OperationalError
from glfm.tools import build_language_formats as builder

ROOT = {"full": "R1", "long": "R2", "medium": "R3", "short": "R4"}


def _dates(name):
    return {length: f"{name} {length}" for length in ROOT}


LOCALES = {
    "und": ROOT,
    "aa": _dates("aa"),
    "aa-XB": _dates("aa-XB"),
    "aa-Arab": _dates("aa-Arab"),
    "bbb": ROOT,
    "cc": {**_dates("cc"), "short": {"_value": "d/M", "_numbers": "M=romanlow"}},
}
NAMES = {
    "aa": {"aa": "Alfa", "cc": "no"},
    "aa-Arab": {"aa": "\u0627\u0644\u0641"},
    "bbb": {"bbb": "bbb"},
    "ee": {"cc": "no"},
}
ROOT_TIMES = {"full": "T1", "long": "T2", "medium": "T3", "short": "T4"}
# The locales that are not here have the times of the root.
TIMES = {
    "aa-XB": {**ROOT_TIMES, "short": "H.mm"},
    "aa-Arab": {**ROOT_TIMES, "short": {"_value": "h", "_numbers": "arab"}},
}
PLURALS = {
    "aa": {"one": "n = 1 @integer 1 @decimal 1.0", "other": " @integer 0, 2"},
    "aa-Arab": {"two": "n = 2 @integer 2", "other": ""},
    "ee": {"other": " @integer 0~15"},
}
ORDINALS = {"aa": {"few": "n % 10 = 3 @integer 3", "other": ""}}


def _quotes(marks):
    return dict(zip(
        ("quotationStart", "quotationEnd", "alternateQuotationStart",
         "alternateQuotationEnd"),
        marks, strict=True,
    ))


ROOT_MARKS = ("()[]", "[, .]")
# Quotation marks and punctuation
MARKS = {
    "und": ROOT_MARKS,
    "aa": ("<>12", r"[\- , \: \[ a-c \u200C {..}]"),
    "aa-XA": ("<>12", r"[\- , \: \[ a-c \u200C {..}]"),
    "aa-XB": ("\u00ab\u00bb12", "[, .]"),
    # This would get the marks of aa, if it was left out.
    "aa-Arab": ROOT_MARKS,
    "aa-Arab-XC": ROOT_MARKS,
    "bbb": ROOT_MARKS,
    "cc": ROOT_MARKS,
}
# Letters, other letters and the letters of an index
LETTERS = {
    "und": ("[]", "[]"),
    "aa": ("[a b {ch} \u00e4]", "[q]", "[A B {CH} \u00c4]"),
    "aa-XA": ("[a b {ch} \u00e4]", "[q]", "[A B {CH} \u00c4]"),
    "aa-XB": ("[a b]", "[]"),
    "aa-Arab": ("[\u0627 \u0628]", "[]"),
    "aa-Arab-XC": ("[\u0627 \u0628]", "[]"),
}
LIKELY = {"aa": "aa-Latn-XA", "aa-XC": "aa-Arab-XC", "cc": "cc-Latn-XA"}


MACROLANGUAGES = {"aam": "aa", "aan": "aa", "aao": "aa", "aar": "aa", "ccc": "aa"}


def _plural_file(kind, locales):
    return {"supplemental": {f"plurals-type-{kind}": {
        locale: {f"pluralRule-count-{form}": rule for form, rule in rules.items()}
        for locale, rules in locales.items()
    }}}


def _package(locales=LOCALES, leave_out=()):
    files = {
        "cldr-core/scriptMetadata.json": {"scriptMetadata": {
            "Latn": {
                "rtl": "NO", "hasCase": "YES", "ime": "NO", "lbLetters": "NO",
            },
            "Arab": {
                "rtl": "YES", "hasCase": "NO", "ime": "YES", "lbLetters": "YES",
            },
            "Brai": {"rtl": "UNKNOWN", "hasCase": "UNKNOWN"},
        }},
        "cldr-core/supplemental/likelySubtags.json": {
            "supplemental": {"likelySubtags": LIKELY},
        },
        "cldr-core/supplemental/parentLocales.json": {
            "supplemental": {"parentLocales": {
                "parentLocale": {"aa-Arab": "und", "dd": "cc"},
            }},
        },
        "cldr-core/coverageLevels.json": {
            "effectiveCoverageLevels": {"cc": "basic"},
        },
        "cldr-core/supplemental/plurals.json": _plural_file("cardinal", PLURALS),
        "cldr-core/supplemental/ordinals.json": _plural_file("ordinal", ORDINALS),
        "cldr-dates-full/main/aa/other.json": {},
    }
    for locale, (quotes, punctuation) in MARKS.items():
        directory = f"cldr-misc-full/main/{locale}"
        files[f"{directory}/delimiters.json"] = {
            "main": {locale: {"delimiters": _quotes(quotes)}}
        }
        files[f"{directory}/characters.json"] = {
            "main": {locale: {"characters": {
                "punctuation": punctuation,
                **dict(zip(
                    ("exemplarCharacters", "auxiliary", "index"),
                    LETTERS.get(locale, LETTERS["und"]), strict=False,
                )),
            }}}
        }
    for locale, names in NAMES.items():
        files[f"cldr-localenames-full/main/{locale}/languages.json"] = {
            "main": {locale: {"localeDisplayNames": {"languages": names}}}
        }
    for locale, formats in locales.items():
        files[f"cldr-dates-full/main/{locale}/ca-gregorian.json"] = {
            "main": {locale: {"dates": {"calendars": {"gregorian": {
                "dateFormats": {**formats, "short-alt-variant": "no"},
                "timeFormats": TIMES.get(locale, ROOT_TIMES),
            }}}}}
        }
    package = io.BytesIO()
    with zipfile.ZipFile(package, "w") as archive:
        for name, data in files.items():
            if name not in leave_out:
                archive.writestr(name, json.dumps(data))
    return package.getvalue()


PACKAGE = _package()


def _entry(code, short="", script="", region="001"):
    return {
        "id": code, "name": code, "iso639_1": short,
        "default_script": script, "default_region": region,
    }


@pytest.fixture
def answers(monkeypatch, tmp_path):
    """Answers of the server. A download without an answer fails the test."""
    queue = []

    def fake_urlopen(_request, timeout):
        assert queue, "an unexpected download"
        body = queue.pop(0)
        response = io.BytesIO(body)
        response.headers = Message()
        response.headers["Content-Length"] = str(len(body))
        return response

    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setenv(
        "GLFM_CLDR_PACKAGE_SHA256", hashlib.sha256(PACKAGE).hexdigest()
    )
    monkeypatch.setattr(builder, "safe_urlopen", fake_urlopen)
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(
        builder, "load_cldr_macrolanguages", lambda _config: MACROLANGUAGES
    )
    monkeypatch.setattr(show, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(show, "get_output_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["build_language_formats"])
    return queue


@pytest.mark.parametrize(
    ("entry", "locale"),
    [
        (_entry("aaa", "aa", "Latn", "XA"), "aa"),
        (_entry("aaa", "aa", "Latn", "XB"), "aa-XB"),
        (_entry("aaa", "aa", "Arab", "XC"), "aa-Arab"),
        (_entry("aaa", "aa"), "aa"),
        # Only a locale in another script
        (_entry("aaa", "aa", "Cyrl", "XB"), ""),
        (_entry("ccc", "cc", "Arab"), ""),
        # Only the formats that every locale inherits
        (_entry("bbb", "", "Latn"), ""),
        (_entry("zzz", "", "Latn"), ""),
    ],
)
def test_locale_of_a_language(entry, locale):
    parts = builder.read_package(PACKAGE, 10**6)
    found = builder.find_locale(entry, parts["locales"], parts["likely"])
    assert found == locale


@pytest.mark.parametrize(
    ("entry", "name", "locale"),
    [
        (_entry("aaa", "aa", "Latn", "XB"), "Alfa", "aa"),
        # The name is in the default script of the language.
        (_entry("aaa", "aa", "Arab"), "\u0627\u0644\u0641", "aa-Arab"),
        (_entry("aaa", "aa", "Cyrl"), "", ""),
        # The code is not a name.
        (_entry("bbb", "", "Latn"), "", ""),
        # The locale does not name its own language.
        (_entry("eee", "ee"), "", ""),
        (_entry("zzz"), "", ""),
    ],
)
def test_own_name_of_a_language(entry, name, locale):
    parts = builder.read_package(PACKAGE, 10**6)
    assert builder.build_language_names({"x": entry}, parts) == {
        "x": {"native_name": name, "name_locale": locale}
    }


def test_formats_of_the_languages():
    parts = builder.read_package(PACKAGE, 10**6)
    result = builder.build_language_formats(
        {
            "aaa": _entry("aaa", "aa", "Arab"),
            "ccc": _entry("ccc", "cc", "Latn"),
            "ddd": _entry("ddd", "", "Brai"),
        },
        parts,
    )
    assert result["aaa"] == {
        "text_direction": "rtl", "date_locale": "aa-Arab",
        "date_formats": _dates("aa-Arab"), "date_numbers": {},
    }
    assert result["ccc"]["text_direction"] == "ltr"
    assert result["ccc"]["date_formats"]["short"] == "d/M"
    assert result["ccc"]["date_numbers"] == {"short": "M=romanlow"}
    # Unknown facts are empty.
    assert result["ddd"] == {
        "text_direction": "", "date_locale": "",
        "date_formats": {}, "date_numbers": {},
    }


def test_table_of_scripts(answers, tmp_path):
    _write_dataset(tmp_path)
    answers.append(PACKAGE)
    assert builder.main() == 0
    scripts = json.loads((tmp_path / "scripts.json").read_text())
    assert scripts == {
        "Latn": {
            "direction": "ltr", "has_case": True, "needs_ime": False,
            "breaks_between_letters": False,
        },
        "Arab": {
            "direction": "rtl", "has_case": False, "needs_ime": True,
            "breaks_between_letters": True,
        },
        # Unknown facts are not guessed.
        "Brai": {
            "direction": "", "has_case": None, "needs_ime": None,
            "breaks_between_letters": None,
        },
    }


def test_formats_of_the_regions():
    locales = {
        **LOCALES, "cc-XB": _dates("cc-XB"), "dd": _dates("dd"),
        "aaz": _dates("aaz"),
    }
    parts = builder.read_package(_package(locales), 10**6)
    result = builder.build_region_formats(
        {
            "aaa": _entry("aaa", "aa", "Latn"), "bbb": _entry("bbb"),
            "ccc": _entry("ccc", "cc"), "ddd": _entry("ddd", "dd"),
        },
        parts,
    )
    # All scripts and regions, but not another language that starts the same.
    assert list(result["aaa"]) == ["aa", "aa-Arab", "aa-XB"]
    assert result["aaa"]["aa-XB"] == {
        "date_formats": _dates("aa-XB"), "date_numbers": {},
        "time_formats": TIMES["aa-XB"], "time_numbers": {},
    }
    arabic = result["aaa"]["aa-Arab"]
    assert arabic["time_formats"]["short"] == "h"
    assert arabic["time_numbers"] == {"short": "arab"}
    # The times of the root are used only if CLDR covers the locale or a
    # parent of it.
    assert result["aaa"]["aa"]["time_formats"] == {}
    for code, locale in (("ccc", "cc"), ("ccc", "cc-XB"), ("ddd", "dd")):
        assert result[code][locale]["time_formats"] == ROOT_TIMES
    assert result["bbb"] == {}


def test_plural_rules():
    parts = builder.read_package(PACKAGE, 10**6)
    result = builder.build_plural_rules(
        {
            "aaa": _entry("aaa", "aa", "Latn"),
            "aab": _entry("aab", "aa", "Arab"),
            "eee": _entry("eee", "ee", "Cyrl"),
            "zzz": _entry("zzz"),
        },
        parts,
    )
    rules = {
        "aa": {
            "cardinal": {"one": "n = 1", "other": ""},
            "ordinal": {"few": "n % 10 = 3", "other": ""},
        },
        # CLDR has no ordinal rules for this one.
        "aa-Arab": {"cardinal": {"two": "n = 2", "other": ""}, "ordinal": {}},
    }
    assert result["aaa"] == {"plural_locale": "aa", "plural_rules": rules}
    assert result["aab"] == {"plural_locale": "aa-Arab", "plural_rules": rules}
    assert result["eee"]["plural_locale"] == "ee"
    assert result["zzz"] == {"plural_locale": "", "plural_rules": {}}


def _marks(quotes, punctuation):
    names = ("start", "end", "inner_start", "inner_end")
    return {
        "quotation_marks": dict(zip(names, quotes, strict=True)) if quotes else {},
        "punctuation_marks": punctuation,
    }


def test_quotation_and_punctuation_marks():
    parts = builder.read_package(PACKAGE, 10**6)
    result = builder.build_punctuation(
        {
            "aaa": _entry("aaa", "aa", "Latn", "XA"),
            "aab": _entry("aab", "aa", "Latn", "XB"),
            "aac": _entry("aac", "aa", "Arab"),
            "bbb": _entry("bbb"), "ccc": _entry("ccc", "cc"),
            "zzz": _entry("zzz"),
        },
        parts,
    )
    assert result["aaa"] == {
        "punctuation_locale": "aa",
        "punctuation": {
            "aa": _marks("<>12", "- , : [ a b c \u200c .."),
            # The marks of the root are not known to be right for this one.
            "aa-Arab": _marks("", ""),
            # aa-XA has the same marks as aa, so it is left out. Only the
            # quotation marks of aa-XB are known.
            "aa-XB": _marks("\u00ab\u00bb12", ""),
        },
    }
    assert result["aab"]["punctuation_locale"] == "aa-XB"
    assert result["aac"]["punctuation_locale"] == ""
    # CLDR has basic data for cc, so the marks of the root are right.
    assert result["ccc"] == {
        "punctuation_locale": "cc",
        "punctuation": {"cc": _marks("()[]", ", .")},
    }
    for code in ("bbb", "zzz"):
        assert result[code] == {"punctuation_locale": "", "punctuation": {}}


def test_alphabets():
    parts = builder.read_package(PACKAGE, 10**6)
    result = builder.build_alphabets(
        {
            "aaa": _entry("aaa", "aa", "Latn", "XA"),
            "aab": _entry("aab", "aa", "Arab"),
            "aac": _entry("aac", "aa", "Cyrl"),
            "ccc": _entry("ccc", "cc"),
        },
        parts,
    )
    alphabets = {
        "aa": {
            "letters": "a b ch \u00e4", "other_letters": "q",
            "index_letters": "A B CH \u00c4",
        },
        "aa-Arab": {
            "letters": "\u0627 \u0628", "other_letters": "", "index_letters": "",
        },
        "aa-XB": {"letters": "a b", "other_letters": "", "index_letters": ""},
    }
    assert result["aaa"] == {"alphabet_locale": "aa", "alphabets": alphabets}
    assert result["aab"]["alphabet_locale"] == "aa-Arab"
    # The letters of another script are not used.
    assert result["aac"]["alphabet_locale"] == ""
    # The root has no letters, so nothing is known.
    assert result["ccc"] == {"alphabet_locale": "", "alphabets": {}}


@pytest.mark.parametrize("text", ["", "a b", "[a {b]", "[a [b]]", "[{}]"])
def test_unknown_set_of_characters_is_an_error(text):
    with pytest.raises(ValueError, match="set of characters"):
        builder._characters(text)


def _write_dataset(directory):
    languages = {"aaa": _entry("aaa", "aa", "Arab"), "zzz": _entry("zzz")}
    (directory / "languages_top20.json.gz").write_bytes(
        gzip.compress(json.dumps(languages).encode())
    )
    return languages


def test_show_has_the_direction_and_the_dates(answers, tmp_path, capsys):
    languages = _write_dataset(tmp_path)
    # Without the file, nothing is added.
    cli.main(["show", "aaa", "--json"])
    assert json.loads(capsys.readouterr().out) == languages["aaa"]

    answers.append(PACKAGE)
    assert builder.main() == 0
    capsys.readouterr()
    assert cli.main(["show", "aaa"]) == 0
    text = capsys.readouterr().out
    assert "right to left" in text
    assert "aa-Arab short | aa-Arab long" in text
    assert "Time:       h\n" in text
    assert "Quotes" not in text
    assert "Plurals:    two, other\n" in text
    assert "Own name:   \u0627\u0644\u0641" in text
    cli.main(["show", "aaa", "--json"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["text_direction"] == "rtl"
    assert shown["date_formats"] == _dates("aa-Arab")
    assert shown["native_name"] == "\u0627\u0644\u0641"
    assert shown["time_formats"]["short"] == "h"
    assert shown["time_numbers"] == {"short": "arab"}
    assert shown["format_locales"] == ["aa", "aa-Arab", "aa-XB"]
    assert shown["plural_locale"] == "aa-Arab"
    assert shown["punctuation_locale"] == ""
    assert shown["quotation_marks"] == {}
    assert shown["alphabet_locale"] == "aa-Arab"
    assert shown["letters"] == "\u0627 \u0628"
    assert "alphabets" not in shown
    assert set(shown["plural_rules"]) == {"aa", "aa-Arab"}
    assert shown["name"] == "aaa"
    cli.main(["show", "zzz"])
    text = capsys.readouterr().out
    for label in ("Direction", "Date", "Time", "Plurals", "Own name"):
        assert label not in text

    # The package is not downloaded again.
    assert builder.main() == 0


@pytest.mark.parametrize("content", [b"{", b"[]", b"\xff", b'{"aaa": 1}'])
@pytest.mark.parametrize(
    "filename",
    [
        show.FORMATS_FILENAME, show.NAMES_FILENAME, show.REGIONS_FILENAME,
        show.PLURALS_FILENAME, show.PUNCTUATION_FILENAME,
        show.ALPHABETS_FILENAME,
    ],
)
def test_show_works_with_a_broken_file(
    answers, tmp_path, capsys, content, filename
):
    _write_dataset(tmp_path)
    (tmp_path / filename).write_bytes(content)
    assert cli.main(["show", "aaa"]) == 0
    assert "aaa" in capsys.readouterr().out


def test_new_address_is_downloaded(answers, monkeypatch):
    answers.append(PACKAGE)
    builder.load_cldr_parts(load_config())
    new = _package({"und": ROOT, "ee": _dates("ee")})
    monkeypatch.setenv("GLFM_CLDR_PACKAGE_URL", "https://example.com/new.zip")
    monkeypatch.setenv(
        "GLFM_CLDR_PACKAGE_SHA256", hashlib.sha256(new).hexdigest()
    )
    answers.append(new)
    assert list(builder.load_cldr_parts(load_config())["locales"]) == ["ee"]


@pytest.mark.parametrize(
    "broken",
    [
        b"<html>",
        PACKAGE[:-30],
        _package(leave_out=["cldr-core/scriptMetadata.json"]),
        _package(leave_out=["cldr-core/supplemental/likelySubtags.json"]),
        _package(leave_out=["cldr-core/supplemental/parentLocales.json"]),
        _package(leave_out=["cldr-core/coverageLevels.json"]),
        _package(leave_out=["cldr-core/supplemental/plurals.json"]),
        _package(leave_out=["cldr-core/supplemental/ordinals.json"]),
        _package(leave_out=[
            f"cldr-localenames-full/main/{locale}/languages.json"
            for locale in NAMES
        ]),
        _package({"aa": _dates("aa")}),
        _package({"und": ROOT}),
    ],
)
def test_broken_package_changes_nothing(answers, tmp_path, monkeypatch, broken):
    _write_dataset(tmp_path)
    answers.append(PACKAGE)
    assert builder.main() == 0
    files = [path for path in tmp_path.rglob("*") if path.is_file()]
    old = {path: path.read_bytes() for path in files}
    monkeypatch.setattr(sys, "argv", ["build_language_formats", "--force"])

    answers.append(broken)
    assert builder.main() == 1  # The sum is wrong.
    with pytest.raises(OperationalError):
        builder.read_package(broken, 10**6)
    assert {
        path: path.read_bytes()
        for path in tmp_path.rglob("*") if path.is_file()
    } == old


def test_too_large_package_is_not_read():
    with pytest.raises(OperationalError, match="too large"):
        builder.read_package(PACKAGE, 10)


def test_show_has_the_marks(answers, tmp_path, capsys):
    directory = tmp_path
    _write_dataset(directory)
    path = directory / show.PUNCTUATION_FILENAME
    path.write_text(json.dumps({"aaa": {
        "punctuation_locale": "aa",
        "punctuation": {"aa": _marks("<>12", ", .")},
    }}))
    assert cli.main(["show", "aaa"]) == 0
    assert "Quotes:     <\u2026> 1\u20262\n" in capsys.readouterr().out
    cli.main(["show", "aaa", "--json"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["punctuation_locale"] == "aa"
    assert shown["quotation_marks"]["inner_start"] == "1"
    assert shown["punctuation_marks"] == ", ."


def test_data_of_the_macrolanguage_is_used(answers, tmp_path, capsys):
    languages = {
        "aaa": _entry("aaa", "aa", "Latn", "XA"),
        "aam": _entry("aam", "", "Latn"),
        # Another script than the usual one of the macrolanguage
        "aar": _entry("aar", "", "Arab"),
        # A script that CLDR does not have, or not a known one
        "aan": _entry("aan", "", "Cyrl"), "aao": _entry("aao"),
        # CLDR knows this one with its own code.
        "ccc": _entry("ccc", "cc", "Latn"),
    }
    (tmp_path / "unified_languages.json.gz").write_bytes(
        gzip.compress(json.dumps(languages).encode())
    )
    answers.append(PACKAGE)
    assert builder.main() == 0
    files = {
        name: json.loads((tmp_path / name).read_text()) for name in (
            show.FORMATS_FILENAME, show.REGIONS_FILENAME,
            show.PLURALS_FILENAME, show.PUNCTUATION_FILENAME,
            show.ALPHABETS_FILENAME,
        )
    }
    for name, data in files.items():
        assert data["aam"] == data["aaa"], name
        assert data["ccc"] != data["aaa"], name
    # The default locales are in the script of the language.
    formats = files[show.FORMATS_FILENAME]["aar"]
    assert formats["date_locale"] == "aa-Arab"
    assert formats["date_formats"] == _dates("aa-Arab")
    assert files[show.PLURALS_FILENAME]["aar"]["plural_locale"] == "aa-Arab"
    assert files[show.ALPHABETS_FILENAME]["aar"]["alphabet_locale"] == "aa-Arab"
    for code in ("aan", "aao"):
        assert files[show.FORMATS_FILENAME][code]["date_formats"] == {}
        assert files[show.REGIONS_FILENAME][code] == {}
        assert files[show.PLURALS_FILENAME][code]["plural_rules"] == {}
        assert files[show.PUNCTUATION_FILENAME][code]["punctuation"] == {}
        assert files[show.ALPHABETS_FILENAME][code]["alphabets"] == {}
    # The name can be that of a group of languages, so it is not used.
    names = json.loads((tmp_path / show.NAMES_FILENAME).read_text())
    assert names["aaa"]["native_name"] == "Alfa"
    assert names["aam"] == {"native_name": "", "name_locale": ""}
    # The source of the data is shown.
    capsys.readouterr()
    cli.main(["show", "aam", "--json"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["date_locale"] == shown["plural_locale"] == "aa"
    assert "cldr_code" not in shown
