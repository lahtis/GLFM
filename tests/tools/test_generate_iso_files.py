"""Broken ISO sources do not replace the old files. The sources are made up."""

import io
import json
from email.message import Message

import pytest

from glfm.errors import DataError, OperationalError
from glfm.iso_files import ISO_FILENAMES
from glfm.loaders import load_iso_639 as loader
from glfm.loaders import load_pos_stats
from glfm.tools import generate_iso_files

PADDING = "\n" * 600
SOURCES = {
    "iso_639_3": (
        "Id\tPart2B\tPart2T\tPart1\tScope\tLanguage_Type\tRef_Name\tComment\n"
        "aaa\taab\taaa\taa\tI\tL\tAlpha\t\n"
    ),
    "iso_639_3_names": "Id\tPrint_Name\tInverted_Name\naaa\tAlpha\tAlpha\n",
    "iso_639_3_macrolanguages": "M_Id\tI_Id\tI_Status\naaa\tbbb\tA\n",
    "iso_639_5": "Code\tLabel (English)\nxxx\tMade-up languages\n",
}
ERROR_PAGE = b"<html><body>Service unavailable</body></html>" * 20


@pytest.fixture
def sources(monkeypatch, tmp_path):
    """Answers of the sources, which the tests can change."""
    answers = {
        key: (text + PADDING).encode() for key, text in SOURCES.items()
    }

    def fake_urlopen(request, timeout):
        body = answers[request.full_url.rsplit("/", 1)[-1]]
        response = io.BytesIO(body)
        response.headers = Message()
        response.headers["Content-Length"] = str(len(body))
        return response

    config = {
        "sources": {
            key: {"url": f"https://example.com/{key}"} for key in SOURCES
        },
        "http": {"user_agent": "test", "timeout": 1},
    }
    monkeypatch.setattr(generate_iso_files, "safe_urlopen", fake_urlopen)
    monkeypatch.setattr(generate_iso_files, "load_config", lambda: config)
    monkeypatch.setattr(generate_iso_files, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(loader, "get_data_dir", lambda: tmp_path)
    return answers


def _files(directory):
    return {
        path.name: path.read_bytes()
        for path in directory.iterdir() if path.is_file()
    }


def test_good_sources_are_saved(sources, tmp_path):
    generate_iso_files.generate_iso_files()
    assert loader.load_iso_639()["aaa"]["language_type"] == "L"
    assert (tmp_path / "iso_639_5.tsv").read_bytes() == sources["iso_639_5"]
    # The temporary directory is removed.
    assert not list(tmp_path.glob(".iso-*"))


@pytest.mark.parametrize("key", SOURCES)
@pytest.mark.parametrize("answer", [ERROR_PAGE, b"\xff" * 600, b"short"])
def test_broken_source_changes_nothing(sources, tmp_path, key, answer):
    generate_iso_files.generate_iso_files()
    old = _files(tmp_path)
    sources[key] = answer
    with pytest.raises((DataError, OperationalError)):
        generate_iso_files.generate_iso_files()
    assert _files(tmp_path) == old
    assert not list(tmp_path.glob(".iso-*"))


def test_program_reports_a_broken_source(sources, monkeypatch, caplog):
    sources["iso_639_3"] = ERROR_PAGE
    monkeypatch.setattr("sys.argv", ["generate_iso_files"])
    assert generate_iso_files.main() == 1
    assert "No records in the ISO sources" in caplog.text


def test_build_does_not_accept_an_empty_list_of_languages(sources, tmp_path):
    (tmp_path / ISO_FILENAMES["iso_639_3"]).write_text("{}")
    with pytest.raises(DataError, match="has no languages"):
        loader.load_iso_639()


def test_files_are_json_and_have_all_data(sources, tmp_path):
    sources["iso_639_3"] = sources["iso_639_3"].replace(
        b"Alpha", "Alph\u00e4 \"'\\".encode()
    )
    generate_iso_files.generate_iso_files()
    assert not list(tmp_path.glob("*.py"))
    data = {
        name: json.loads((tmp_path / filename).read_text(encoding="utf-8"))
        for name, filename in ISO_FILENAMES.items()
    }
    assert data["iso_639_1"] == {"aa": "aaa"}
    assert data["iso_639_2"] == {"aaa": {"iso639_2B": "aab", "iso639_2T": "aaa"}}
    assert data["iso_639_3"]["aaa"]["name"] == "Alph\u00e4 \"'\\"
    assert data["iso_639_3"]["aaa"]["scope"] == "I"

    language = loader.load_iso_639()["aaa"]
    assert language["name"] == "Alph\u00e4 \"'\\"
    assert language["iso639_1"] == "aa"
    assert language["iso639_2B"] == "aab"
    assert language["aliases"] == ["Alpha"]
    assert language["macrolanguages"] == ["bbb"]
    assert loader.load_iso_639_5()["xxx"]["name"] == "Made-up languages"


def test_old_python_files_are_not_run(sources, tmp_path):
    marker = tmp_path / "was-run"
    for name in ISO_FILENAMES:
        (tmp_path / f"{name}.py").write_text(f"open({str(marker)!r}, 'w')\n")
    with pytest.raises(OperationalError, match="glfm pipeline --only generate"):
        loader.load_iso_639()
    assert loader.load_iso_639_5() == {}
    assert not marker.exists()


@pytest.mark.parametrize("name", ISO_FILENAMES)
@pytest.mark.parametrize("content", [b"{", b"[]", b"\xff"])
def test_broken_iso_file_is_an_error(sources, tmp_path, name, content):
    generate_iso_files.generate_iso_files()
    (tmp_path / ISO_FILENAMES[name]).write_bytes(content)
    load = loader.load_iso_639_5 if name == "iso_639_5" else loader.load_iso_639
    with pytest.raises(DataError, match=ISO_FILENAMES[name]):
        load()


def test_pos_statistics_use_the_iso_file(sources, tmp_path, monkeypatch, caplog):
    monkeypatch.setattr(load_pos_stats, "get_data_dir", lambda: tmp_path)
    (tmp_path / "pos_stats.json").write_text('{"aa": {"noun": 2}}')
    # Without the file, the codes stay as they are.
    assert load_pos_stats.load_pos_stats() == {"aa": {"noun": 2}}
    generate_iso_files.generate_iso_files()
    assert load_pos_stats.load_pos_stats() == {"aaa": {"noun": 2}}
    (tmp_path / ISO_FILENAMES["iso_639_1"]).write_text("{")
    assert load_pos_stats.load_pos_stats() == {"aa": {"noun": 2}}
    assert "Could not read" in caplog.text
