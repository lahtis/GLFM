"""The fallback address of ISO 639-3 comes from the settings."""

import io
import json
import sys
from email.message import Message

import pytest

from glfm.tools import build_iso_data
from glfm.utils.safe_http_common import SafeHTTPError

TABLE = (
    b"Id\tPart2B\tPart2T\tPart1\tScope\tLanguage_Type\tRef_Name\tComment\n"
    b"aaa\taab\taaa\taa\tI\tL\tAlpha\t\n"
)


@pytest.mark.parametrize("fallback", ["https://example.com/other", ""])
def test_fallback_address_is_a_setting(monkeypatch, tmp_path, fallback):
    config = tmp_path / "config.toml"
    config.write_text(
        "config_version = 13\n[sources.iso_639_3]\n"
        'url = "https://example.com/first"\n'
        f'fallback_url = "{fallback}"\n'
    )
    monkeypatch.setenv("GLFM_CONFIG", str(config))
    monkeypatch.delenv("GLFM_ISO_639_3_URL", raising=False)
    monkeypatch.delenv("GLFM_ISO_639_3_FALLBACK_URL", raising=False)
    monkeypatch.setattr(build_iso_data, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(
        sys, "argv", ["build_iso_data", "--skip-iso2", "--skip-iso1"]
    )
    urls = []

    def fake_urlopen(request, timeout):
        urls.append(request.full_url)
        if len(urls) == 1:
            raise SafeHTTPError("blocked", kind="http_status", status_code=403)
        response = io.BytesIO(TABLE)
        response.headers = Message()
        return response

    monkeypatch.setattr(build_iso_data, "safe_urlopen", fake_urlopen)
    result = build_iso_data.main()
    output = tmp_path / "iso_639_3.json"
    if fallback:
        assert result == 0
        assert urls == ["https://example.com/first", fallback]
        assert json.loads(output.read_text())["aaa"]["name"] == "Alpha"
    else:
        assert result == 1
        assert urls == ["https://example.com/first"]
        assert not output.exists()
