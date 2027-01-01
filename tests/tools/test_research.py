"""Tests for glfm.tools.research."""

import tomllib
from pathlib import Path

import pytest

from glfm.errors import OperationalError
from glfm.tools import research

ROOT = Path(__file__).resolve().parent.parent.parent


def test_missing_dataset_tells_a_command_that_exists(monkeypatch, tmp_path):
    monkeypatch.setattr(research, "get_output_dir", lambda: tmp_path)

    with pytest.raises(OperationalError, match="glfm-download --tier consumer"):
        research.load_database("consumer")

    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    assert "glfm-download" in project["project"]["scripts"]


def test_research_is_only_in_the_package():
    assert not (ROOT / "research.py").exists()
