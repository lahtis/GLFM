"""Tests for the manual pages, which are in docs/en/glfm.1 and docs/fi/glfm.1."""

import re
import shutil
import subprocess
import tomllib
from pathlib import Path

import pytest

from glfm import cli

ROOT = Path(__file__).resolve().parent.parent
PAGES = [ROOT / "docs" / language / "glfm.1" for language in ("en", "fi")]


def _text(path):
    """Return the text of the page without the marks for the hyphens."""
    return path.read_text("utf-8").replace("\\-", "-")


def _options(capsys, command):
    with pytest.raises(SystemExit):
        cli.main([*command, "--help"])
    usage = capsys.readouterr().out
    return set(re.findall(r"(?<![\w-])--[a-z][a-z-]*", usage.split("\n\n")[0]))


@pytest.mark.parametrize("path", PAGES, ids=str)
def test_every_command_and_option_is_in_the_manual(path, capsys):
    text = _text(path)
    parts = {
        part.split()[1]: part for part in re.split(r"\n\.S[SH] ", text)
        if part.startswith("glfm ")
    }
    assert list(parts) == list(cli.COMMANDS)
    for name, part in parts.items():
        # The options of a tool are in the help of the tool.
        for option in _options(capsys, [name]):
            assert option in part, f"glfm {name} {option}"
    for option in ("--help", *_options(capsys, [])):
        assert option in text


def test_pages_have_the_same_structure():
    english, finnish = (
        re.findall(r"^\.(SH|SS|TP|PP)\b", _text(path), re.M) for path in PAGES
    )
    assert english == finnish


@pytest.mark.skipif(not shutil.which("groff"), reason="groff is not installed")
@pytest.mark.parametrize("path", PAGES, ids=str)
def test_pages_have_no_errors(path):
    result = subprocess.run(
        ["groff", "-man", "-Kutf8", "-Tutf8", "-ww", str(path)],
        capture_output=True, text=True, encoding="utf-8",
    )
    assert result.returncode == 0
    assert result.stderr == ""


def test_pages_are_installed():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))
    files = project["tool"]["setuptools"]["data-files"]
    assert sorted(sum(files.values(), [])) == [
        str(path.relative_to(ROOT)) for path in PAGES
    ]
