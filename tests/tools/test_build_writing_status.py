"""Tests for glfm.tools.build_writing_status. The data is made up."""

import gzip
import io
import json
import sys
import zipfile
from email.message import Message

import pytest

from glfm import cli, show
from glfm.errors import OperationalError
from glfm.loaders import load_writing_status as loader
from glfm.tools import build_language_formats as formats
from glfm.tools import build_writing_status as builder


def _tag(code, script="Latn", **fields):
    return {"tag": f"{code}-{script}", "iso639_3": code, "script": script, **fields}


SIL = json.dumps([
    {"tag": "_version", "api": "1"},
    _tag("aaa"),
    _tag("bbb", unwritten=True),
    _tag("ccc", unwritten=True),
    _tag("ddd"),
    # One of the scripts is in use, so the language is written.
    _tag("eee", unwritten=True), _tag("eee", "Arab"),
    # The code of the script tells that the language is not written.
    _tag("fff", "Zxxx"),
]).encode()

LIMIT = 10**6


def _language(code, *scripts):
    """Return a file of LinguaMeta. A script is a code, its source and tags."""
    return {"iso_639_3_code": code, "language_script_locale": [
        {"script": {
            "iso_15924_code": script, "source": source,
            **dict.fromkeys(tags, True),
        }}
        for script, source, *tags in scripts
    ]}


def _package(*languages, name="repo-1/linguameta/data/{}.json"):
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("repo-1/other/data.json", "not read")
        for number, language in enumerate(languages):
            archive.writestr(name.format(number), json.dumps(language))
    return data.getvalue()


GOOGLE = _package(
    _language(
        "aaa", ("cyrl", "X", "is_canonical"), ("latn", "X"), ("latn", "X"),
        ("arab", "X", "is_for_transliteration"), ("grek", "X", "is_historical"),
        ("brai", "X", "is_for_accessibility"),
    ),
    _language("bbb", ("latn", "X", "is_canonical")),
    # Only a guess, or an unknown script
    _language("ccc", ("latn", builder.ASSUMED, "is_canonical")),
    _language("ddd", ("xxxx", "X")),
    # Two files of the same language
    _language("ggg", ("arab", "X", "is_canonical", "is_historical")),
    _language("ggg", ("latn", "X"), ("arab", "X"), ("zxxx", "X")),
    # The main script is not the first one, and not marked in all countries.
    _language("iii", ("arab", "X"), ("latn", "X"), ("latn", "X", "is_canonical")),
    _language("jjj", ("hans", "X", "is_canonical"), ("hant", "X", "is_canonical")),
    # Two scripts without a mark, and only one script
    _language("kkk", ("arab", "X"), ("latn", "X")),
    _language("lll", ("arab", "X")),
    {"bcp_47_code": "no-code", "language_script_locale": []},
)


def _status(status, unwritten, *scripts, main=""):
    return {
        "writing_status": status, "sil_unwritten": unwritten,
        "scripts_in_use": list(scripts), "main_script": main,
    }


EXPECTED = {
    "aaa": _status("written", False, "Cyrl", "Latn", main="Cyrl"),
    # The sources do not agree.
    "bbb": _status("", True, "Latn", main="Latn"),
    "ccc": _status("unwritten", True),
    # A missing mark does not tell that the language is written.
    "ddd": _status("", False),
    "eee": _status("", False),
    "fff": _status("unwritten", True),
    "ggg": _status("written", None, "Arab", "Latn", main="Arab"),
    "hhh": _status("", None),
    "iii": _status("written", None, "Arab", "Latn", main="Latn"),
    "jjj": _status("written", None, "Hans", "Hant", main="Hans"),
    "kkk": _status("written", None, "Arab", "Latn"),
    "lll": _status("written", None, "Arab", main="Arab"),
}


def test_status_needs_sources_that_agree():
    result = builder.build_writing_status(
        dict.fromkeys(EXPECTED, {}),
        builder.read_langtags(SIL), builder.read_linguameta(GOOGLE, LIMIT),
    )
    assert result == EXPECTED


@pytest.fixture
def answers(monkeypatch, tmp_path):
    """Answers of the servers. A download without an answer fails the test."""
    queue = []

    def fake_urlopen(_request, timeout):
        assert queue, "an unexpected download"
        body = queue.pop(0)
        response = io.BytesIO(body)
        response.headers = Message()
        response.headers["Content-Length"] = str(len(body))
        return response

    languages = {code: {"name": code, "written": True} for code in EXPECTED}
    (tmp_path / "languages_top20.json.gz").write_bytes(
        gzip.compress(json.dumps(languages).encode())
    )
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setattr(formats, "safe_urlopen", fake_urlopen)
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(builder, "load_iso_639", lambda: languages)
    monkeypatch.setattr(show, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(show, "get_output_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["build_writing_status"])
    return queue


def test_file_is_written_and_shown(answers, tmp_path, capsys):
    answers += [SIL, GOOGLE]
    assert builder.main() == 0
    text = capsys.readouterr().out
    for line in ("Languages: 12", "Written: 6", "Unwritten: 2",
                 "The sources disagree: 1", "Not known: 3"):
        assert line in text.splitlines()
    saved = json.loads((tmp_path / "writing_status.json").read_text())
    assert saved == EXPECTED

    cli.main(["show", "ccc"])
    assert "Writing:    unwritten\n" in capsys.readouterr().out
    cli.main(["show", "bbb"])
    assert "Writing" not in capsys.readouterr().out
    cli.main(["show", "bbb", "--json"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["scripts_in_use"] == ["Latn"]
    # The field of the database keeps its value.
    assert shown["written"] is True


@pytest.mark.parametrize("sil", [
    b"<html>", SIL[:-20], b"{}", b"[]", json.dumps([_tag("aaa")]).encode(),
])
def test_broken_langtags_is_not_used(sil):
    with pytest.raises(OperationalError):
        builder.read_langtags(sil)


@pytest.mark.parametrize("google", [
    b"", b"<html>", GOOGLE[:-30], _package(),
    _package(_language("aaa", ("latn", builder.ASSUMED))),
    _package(_language("aaa", ("latn", "X")), name="moved/{}.json"),
    _package([]), _package({"iso_639_3_code": "aaa",
                            "language_script_locale": [1]}),
])
def test_broken_linguameta_is_not_used(google):
    with pytest.raises(OperationalError):
        builder.read_linguameta(google, LIMIT)


def test_too_large_package_is_not_read():
    with pytest.raises(OperationalError, match="larger"):
        builder.read_linguameta(GOOGLE, 100)


@pytest.mark.parametrize("broken", [[b"<html>", GOOGLE], [SIL, b"<html>"]])
def test_old_file_is_kept_if_a_source_is_broken(answers, tmp_path, broken):
    path = tmp_path / "writing_status.json"
    path.write_text("{}")
    answers += broken
    assert builder.main() == 1
    assert path.read_text() == "{}"


def test_loader_has_written_languages_with_the_main_script_first(
    monkeypatch, tmp_path, caplog
):
    monkeypatch.setattr(loader, "get_data_dir", lambda: tmp_path)
    (tmp_path / "writing_status.json").write_text(json.dumps(EXPECTED))
    assert loader.load_writing_status() == {
        "aaa": ["Cyrl", "Latn"], "ggg": ["Arab", "Latn"],
        "iii": ["Latn", "Arab"], "jjj": ["Hans", "Hant"], "lll": ["Arab"],
    }
    assert caplog.text == ""


@pytest.mark.parametrize("text", [
    None, "{", "[1]", '{"aaa": 1}',
    # A file without the main scripts, from an older version
    '{"aaa": {"writing_status": "written", "scripts_in_use": ["Latn"]}}',
])
def test_loader_warns_if_the_file_cannot_be_used(
    monkeypatch, tmp_path, caplog, text
):
    monkeypatch.setattr(loader, "get_data_dir", lambda: tmp_path)
    if text is not None:
        (tmp_path / "writing_status.json").write_text(text)
    assert loader.load_writing_status() == {}
    assert "glfm.tools.build_writing_status" in caplog.text
