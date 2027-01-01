"""Tests for glfm.logs."""

import logging
from pathlib import Path

import pytest

from glfm.logs import configure_logging

ROOT = Path(__file__).resolve().parent.parent


@pytest.fixture
def configure(monkeypatch, tmp_path):
    """Return a function that configures logging and returns the level."""
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "config.toml"))
    monkeypatch.delenv("GLFM_LOG_LEVEL", raising=False)
    root = logging.getLogger()

    def run() -> int:
        # basicConfig() does nothing if there are handlers, such as the
        # ones that pytest adds.
        handlers, level = root.handlers[:], root.level
        root.handlers = []
        try:
            configure_logging(format="%(message)s")
            return root.level
        finally:
            root.handlers = handlers
            root.setLevel(level)

    return run


def test_level_is_info_by_default(configure):
    assert configure() == logging.INFO


def test_level_comes_from_the_settings(configure, tmp_path):
    (tmp_path / "config.toml").write_text('[logging]\nlevel = "error"\n')
    assert configure() == logging.ERROR


def test_level_comes_from_the_environment(configure, monkeypatch):
    monkeypatch.setenv("GLFM_LOG_LEVEL", "DEBUG")
    assert configure() == logging.DEBUG


def test_unknown_level_is_info(configure, monkeypatch, capsys):
    monkeypatch.setenv("GLFM_LOG_LEVEL", "LOUD")
    assert configure() == logging.INFO
    assert "LOUD" in capsys.readouterr().err


def test_every_program_uses_the_setting():
    programs = [*(ROOT / "src").rglob("*.py"), ROOT / "research.py"]
    direct = [
        path.name for path in programs
        if path.exists() and "logging.basicConfig(" in path.read_text("utf-8")
    ]
    assert direct == ["logs.py"]
