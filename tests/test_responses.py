"""Interrupted downloads are noticed. Nothing is sent to the network."""

import gzip
import http.client
import io
from email.message import Message

import pytest

from glfm.errors import OperationalError
from glfm.responses import read_complete_response
from glfm.tools import download_wiktextract as wiktextract
from glfm.utils.safe_http_common import SafeHTTPError

DUMP = gzip.compress(b'{"made": "up"}\n')


class FakeSocket:
    """A connection that closes after the given bytes."""

    def __init__(self, data: bytes) -> None:
        self.data = data

    def makefile(self, _mode):
        return io.BytesIO(self.data)


def _response(body: bytes, header: str) -> http.client.HTTPResponse:
    head = f"HTTP/1.1 200 OK\r\n{header}\r\n\r\n".encode()
    response = http.client.HTTPResponse(FakeSocket(head + body))
    response.begin()
    return response


@pytest.mark.parametrize(
    ("body", "header"),
    [
        (b"x" * 400, "Content-Length: 1000"),
        (b"190\r\n" + b"x" * 100, "Transfer-Encoding: chunked"),
    ],
)
def test_interrupted_response_is_an_error(body, header):
    with pytest.raises(SafeHTTPError) as error:
        read_complete_response(_response(body, header), 10_000)
    assert error.value.kind == "transport"


@pytest.mark.parametrize(
    ("body", "header"),
    [
        (b"x" * 400, "Content-Length: 400"),
        (b"190\r\n" + b"x" * 400 + b"\r\n0\r\n\r\n", "Transfer-Encoding: chunked"),
        (b"x" * 400, "Connection: close"),
    ],
)
def test_complete_response_is_read(body, header):
    assert read_complete_response(_response(body, header), 10_000) == b"x" * 400


def _download(monkeypatch, dest, body, length):
    response = io.BytesIO(body)
    response.headers = Message()
    response.headers["Content-Length"] = str(length)
    monkeypatch.setattr(
        wiktextract, "safe_urlopen", lambda _request, timeout: response
    )
    return wiktextract.download_wiktextract(
        "https://example.com/dump.gz", dest, user_agent="test", force=True
    )


@pytest.mark.parametrize(
    ("body", "length", "retryable"),
    [
        (DUMP[:10], len(DUMP), True),
        (b"<html>", 6, False),
        (b"", 0, False),
    ],
)
def test_broken_dump_does_not_replace_the_old_one(
    monkeypatch, tmp_path, body, length, retryable
):
    dest = tmp_path / "dump.jsonl.gz"
    dest.write_bytes(DUMP)
    with pytest.raises(OperationalError) as error:
        _download(monkeypatch, dest, body, length)
    assert error.value.retryable is retryable
    assert dest.read_bytes() == DUMP
    assert list(tmp_path.iterdir()) == [dest]


def test_complete_dump_is_saved(monkeypatch, tmp_path):
    dest = tmp_path / "dump.jsonl.gz"
    _download(monkeypatch, dest, DUMP, len(DUMP))
    assert dest.read_bytes() == DUMP
