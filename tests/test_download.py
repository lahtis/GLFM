# tests/test_download.py
"""Tests for glfm.download."""

import io

import pytest

from glfm.utils.safe_http_common import SafeHTTPError
from glfm.errors import OperationalError


def test_download_rejects_unknown_tier():
    from glfm.download import download_data
    with pytest.raises(ValueError):
        download_data(tier="unknown")


def test_download_uses_safe_urlopen(monkeypatch, tmp_path):
    """Verify that safe_urlopen is used (not urllib directly)."""
    called = {}

    def fake_safe_urlopen(url, timeout):
        called["url"] = url
        called["timeout"] = timeout
        raise SafeHTTPError("stop", kind="transport")

    monkeypatch.setattr(
        "glfm.download.safe_urlopen", fake_safe_urlopen
    )
    # Isolate the test from an already-downloaded user cache.
    monkeypatch.setattr("glfm.paths.get_data_dir", lambda: tmp_path)
    with pytest.raises(OperationalError):
        from glfm.download import download_data
        download_data(tier="consumer")
    assert "url" in called


def test_download_warns_when_sha256_missing(monkeypatch, caplog):
    """If sha256 is missing, a warning is logged."""
    # ... (existing test)


def test_download_verifies_sha256(monkeypatch):
    """If sha256 is set and wrong, RuntimeError."""
    # ... (existing test)


def test_marker_requires_file(monkeypatch, tmp_path):
    """If marker exists but file is missing, re-download."""
    # ... (existing test)


def test_download_goes_to_the_configured_data_dir(monkeypatch, tmp_path):
    """The file is saved where the other programs read it."""
    from glfm import paths
    from glfm.download import download_data

    data_dir = tmp_path / "my-data"
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setenv("GLFM_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GLFM_DATA_DIR", str(data_dir))
    monkeypatch.delenv("GLFM_CONSUMER_SHA256", raising=False)
    monkeypatch.setattr(
        "glfm.download.safe_urlopen",
        lambda _url, timeout: io.BytesIO(b"made-up data"),
    )
    paths._get_cache_dir_cached.cache_clear()
    paths._get_data_dir_cached.cache_clear()
    try:
        assert download_data(tier="consumer") == data_dir
    finally:
        paths._get_cache_dir_cached.cache_clear()
        paths._get_data_dir_cached.cache_clear()

    saved = data_dir / "languages_top20.json.gz"
    assert saved.read_bytes() == b"made-up data"
    assert not (tmp_path / "cache").exists()


def test_help_tells_the_sizes_in_the_settings(monkeypatch, tmp_path, capsys):
    from glfm import download

    config = tmp_path / "config.toml"
    config.write_text(
        "[download.consumer]\nsize_kt = 12.5\n"
        "[download.research]\nsize_mb = 67.5\n"
    )
    monkeypatch.setenv("GLFM_CONFIG", str(config))
    monkeypatch.setattr("sys.argv", ["glfm-download", "--help"])
    with pytest.raises(SystemExit):
        download.main()
    text = " ".join(capsys.readouterr().out.split())
    assert "consumer (12.5 kB) or research (67.5 MB)" in text
