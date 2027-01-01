"""Tests for research.py."""

import importlib.util
import tomllib
from pathlib import Path

import pytest

from glfm.errors import OperationalError

ROOT = Path(__file__).resolve().parent.parent


def test_missing_dataset_tells_a_command_that_exists(monkeypatch, tmp_path):
    script = ROOT / "research.py"
    if not script.exists():
        pytest.skip("research.py is not in the source distribution")
    spec = importlib.util.spec_from_file_location("research", script)
    research = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(research)
    monkeypatch.setattr(research, "get_data_dir", lambda: tmp_path)

    with pytest.raises(OperationalError, match="glfm-download --tier consumer"):
        research.load_database("consumer")

    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    assert "glfm-download" in project["project"]["scripts"]
