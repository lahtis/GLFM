"""The fallback address of ISO 639-3 comes from the settings."""

import io
import json
import sys
from email.message import Message

import pytest

from glfm.models import iso_639_2, iso_639_3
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
    output = tmp_path / "iso_639_3_downloaded.json"
    if fallback:
        assert result == 0
        assert urls == ["https://example.com/first", fallback]
        assert json.loads(output.read_text())["aaa"]["name"] == "Alpha"
    else:
        assert result == 1
        assert urls == ["https://example.com/first"]
        assert not output.exists()


def test_iso_tools_do_not_replace_files_of_each_other(monkeypatch, tmp_path):
    answers = [TABLE, b"aab|aaa|aa|Alpha|Alpha\n", b"alpha2,English\naa,Alpha\n"]

    def fake_urlopen(_request, timeout):
        response = io.BytesIO(answers.pop(0))
        response.headers = Message()
        return response

    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setattr(build_iso_data, "safe_urlopen", fake_urlopen)
    (tmp_path / "iso_639_3.tab").write_bytes(TABLE)
    # build_iso_data also downloads the source of iso_639_2.
    written = []
    for tool in (build_iso_data, iso_639_2, iso_639_3):
        monkeypatch.setattr(tool, "get_data_dir", lambda: tmp_path)
        monkeypatch.setattr(sys, "argv", ["tool"])
        for path in tmp_path.glob("*.json"):
            path.unlink()
        assert tool.main() == 0
        written += [path.name for path in tmp_path.glob("*.json")]
    assert len(written) == len(set(written)) == 3 + 1 + 3
    # These are easy to mix up with the .py files of the pipeline.
    assert not {f"iso_639_{part}.json" for part in (1, 2, 3)} & set(written)
