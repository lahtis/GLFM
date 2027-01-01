"""The CLDR file follows the settings. The data is made up."""

import gzip
import io
import json
from email.message import Message

import pytest

from glfm.errors import OperationalError
from glfm.loaders import load_cldr_likely_subtags as loader


def _cldr(tag: str) -> bytes:
    return json.dumps(
        {"supplemental": {"likelySubtags": {"aa": tag}}}
    ).encode()


def _config(version: str = "1", url: str = "https://example.com/1") -> dict:
    return {
        "sources": {"cldr": {"version": version, "url": url}},
        "http": {"user_agent": "test", "timeout": 1},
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

    monkeypatch.setattr(loader, "safe_urlopen", fake_urlopen)
    monkeypatch.setattr(loader, "get_data_dir", lambda: tmp_path)
    return queue


NEW_SETTINGS = [
    _config(version="2"),
    _config(url="https://example.com/2"),
]


@pytest.mark.parametrize("new", NEW_SETTINGS, ids=["version", "url"])
def test_new_settings_download_the_file(answers, new):
    answers.append(_cldr("old"))
    assert loader.load_cldr_likely_subtags(_config()) == {"aa": "old"}
    # The same settings do not use the network.
    assert loader.load_cldr_likely_subtags(_config()) == {"aa": "old"}

    answers.append(_cldr("new"))
    assert loader.load_cldr_likely_subtags(new) == {"aa": "new"}
    assert loader.load_cldr_likely_subtags(new) == {"aa": "new"}


def test_file_of_an_unknown_version_is_downloaded_once(answers, tmp_path):
    file = tmp_path / "cldr" / "likelySubtags.json.gz"
    file.parent.mkdir()
    file.write_bytes(gzip.compress(_cldr("old")))
    answers.append(_cldr("new"))
    assert loader.load_cldr_likely_subtags(_config()) == {"aa": "new"}
    assert loader.load_cldr_likely_subtags(_config()) == {"aa": "new"}


@pytest.mark.parametrize(
    "broken",
    [b"<html>", b"[]", b"{}", b'{"supplemental": {"likelySubtags": {}}}'],
)
def test_broken_download_keeps_the_old_file(answers, broken):
    answers.append(_cldr("old"))
    loader.load_cldr_likely_subtags(_config())
    answers.append(broken)
    with pytest.raises(OperationalError):
        loader.load_cldr_likely_subtags(_config(version="2"))
    # The old settings still work without the network.
    assert loader.load_cldr_likely_subtags(_config()) == {"aa": "old"}


def test_force_downloads_the_file_again(answers):
    answers += [_cldr("old"), _cldr("new")]
    loader.fetch_cldr_likely_subtags(_config())
    loader.fetch_cldr_likely_subtags(_config(), force=True)
    assert loader.load_cldr_likely_subtags(_config()) == {"aa": "new"}
