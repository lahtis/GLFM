"""The POST helpers of both HTTP modules work. Nothing is sent to the network."""

import io
import json
from email.message import Message

import pytest

from glfm.utils import safe_http, safe_local_http
from glfm.utils.safe_http_common import GLFM_USER_AGENT, SafeHTTPError


class FakeResponse(io.BytesIO):
    def __init__(self, body: bytes, content_type: str) -> None:
        super().__init__(body)
        self.status = 200
        self.headers = Message()
        self.headers["Content-Type"] = content_type


class FakeOpener:
    def __init__(self, body: bytes, content_type: str = "application/json") -> None:
        self.answer = (body, content_type)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        return FakeResponse(*self.answer)


@pytest.fixture(params=["public", "local"])
def post(request, monkeypatch):
    """Return the module and a function that posts to an allowed address."""
    if request.param == "public":
        # The check of the address resolves the host name.
        monkeypatch.setattr(safe_http, "is_safe_url", lambda _url: True)
        return safe_http, lambda data: safe_http.safe_http_post(
            "https://example.com/api", data
        )
    return safe_local_http, lambda data: safe_local_http.safe_local_http_post(
        "http://127.0.0.1:8080/api", data
    )


def test_post_sends_json_and_returns_the_answer(post, monkeypatch):
    module, send = post
    opener = FakeOpener(b'{"answer": 1}')
    monkeypatch.setattr(module, "_opener", opener)

    assert send({"name": "V\u00f5ro"}) == {"answer": 1}
    (request,) = opener.requests
    assert request.get_method() == "POST"
    assert json.loads(request.data) == {"name": "V\u00f5ro"}
    assert request.get_header("User-agent") == GLFM_USER_AGENT
    assert GLFM_USER_AGENT.startswith("GLFM/")


def test_post_refuses_an_answer_that_is_not_json(post, monkeypatch):
    module, send = post
    monkeypatch.setattr(module, "_opener", FakeOpener(b"<html>", "text/html"))
    with pytest.raises(SafeHTTPError) as error:
        send({})
    assert error.value.kind == "invalid_content_type"


def test_local_post_refuses_other_hosts(monkeypatch):
    opener = FakeOpener(b"{}")
    monkeypatch.setattr(safe_local_http, "_opener", opener)
    with pytest.raises(SafeHTTPError) as error:
        safe_local_http.safe_local_http_post("http://example.com/api", {})
    assert error.value.kind == "security"
    assert opener.requests == []
