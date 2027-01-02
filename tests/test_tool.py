"""Tests for glfm tool. No step is run."""

import argparse
import re
from pathlib import Path

import pytest

from glfm import cli, tool
from glfm.run_full_pipeline import available_steps

ROOT = Path(__file__).resolve().parent.parent
# These are not programs for users.
INTERNAL = {"cli", "show", "download", "run_full_pipeline", "tool", "__main__"}


@pytest.mark.parametrize("name", tool.TOOLS)
def test_help_runs_nothing(name, monkeypatch, capsys):
    """Every program shows its own options, and its name as it is given.

    The name is given to the parser, because the versions of Python make
    the missing name in different ways.
    """
    names = []
    init = argparse.ArgumentParser.__init__

    def keep(parser, *args, **kwargs):
        names.append(kwargs.get("prog"))
        init(parser, *args, **kwargs)

    monkeypatch.setattr(argparse.ArgumentParser, "__init__", keep)
    with pytest.raises(SystemExit) as error:
        cli.main(["tool", name, "--help"])
    assert error.value.code == 0
    usage = " ".join(capsys.readouterr().out.split())
    assert usage.startswith(f"usage: glfm tool {name} ")
    assert names == [f"glfm tool {name}"]


@pytest.mark.parametrize("arguments", [
    *([name] for name in cli.COMMANDS), *(["tool", name] for name in tool.TOOLS),
    ["--research"],
], ids=" ".join)
def test_every_option_is_explained(arguments, monkeypatch):
    parsers = []
    parse_args = argparse.ArgumentParser.parse_args

    def keep(parser, *args, **kwargs):
        parsers.append(parser)
        return parse_args(parser, *args, **kwargs)

    monkeypatch.setattr(argparse.ArgumentParser, "parse_args", keep)
    with pytest.raises(SystemExit):
        cli.main([*arguments, "--help"])
    assert parsers
    for parser in parsers:
        assert parser.description
        for action in parser._actions:
            assert action.help, action.option_strings or action.dest


def test_every_program_has_a_command():
    found = set()
    for path in (ROOT / "src" / "glfm").rglob("*.py"):
        if "\nif __name__ ==" in path.read_text("utf-8"):
            parts = path.relative_to(ROOT / "src").with_suffix("").parts
            if parts[-1] not in INTERNAL:
                found.add(".".join(parts))
    assert found == {module for module, _text in tool.TOOLS.values()}


def test_helpers_do_not_hide_steps():
    steps = {step[0] for step in available_steps(with_pos=True)}
    assert steps.isdisjoint(tool.HELPERS)


@pytest.mark.parametrize("arguments", [[], ["--help"]])
def test_programs_are_listed(arguments, capsys):
    try:
        assert cli.main(["tool", *arguments]) == 0
    except SystemExit as error:
        assert error.code == 0
    text = capsys.readouterr().out
    for name, (_module, description) in tool.TOOLS.items():
        assert re.search(rf"^  {name} +{re.escape(description)}$", text, re.M)


def test_unknown_program_is_an_error(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["tool", "unknown"])
    assert error.value.code == 2
    assert "unknown" in capsys.readouterr().err


def test_options_and_the_result_are_passed_on(tmp_path, monkeypatch, capsys):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setenv("GLFM_DATA_DIR", str(tmp_path))
    path = tmp_path / "made-up.json"
    path.write_text('{"aaa": {"bcp47": "aaa-Latn"}}')
    assert cli.main(["tool", "bcp47", "--input", str(path)]) == 0
    path.write_text('{"aaa": {"bcp47": "wrong tag"}}')
    assert cli.main(["tool", "bcp47", "--input", str(path)]) == 1
    assert "invalid bcp47" in capsys.readouterr().out


@pytest.mark.parametrize("language", ["en", "fi"])
def test_helpers_are_documented(language):
    text = (ROOT / "docs" / language / "tools.md").read_text("utf-8")
    for name in tool.HELPERS:
        assert f"glfm tool {name}" in text


def test_documentation_has_only_the_glfm_command():
    for path in (ROOT / "README.md", *(ROOT / "docs").rglob("*.md")):
        assert "-m glfm" not in path.read_text("utf-8"), path
