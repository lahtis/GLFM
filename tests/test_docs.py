"""Check the links and the tables of contents of the documentation."""

import re
from pathlib import Path

import pytest

from glfm.cli import COMMANDS
from glfm.config import ENV_MAP
from glfm.run_full_pipeline import POS_STEP, STEPS

ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs" / "en"
PAGES = sorted(DOCS.glob("**/*.md"))
LINK = re.compile(r"\]\(([^)\s]+)\)")
FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)


def _text(path: Path) -> str:
    """Return the text of a Markdown file without its code blocks."""
    return FENCE.sub("", path.read_text(encoding="utf-8"))


def _local_links(path: Path) -> list[tuple[Path, str]]:
    """Return the target file and the anchor of every local link."""
    links = []
    for link in LINK.findall(_text(path)):
        if "://" in link:
            continue
        target, _, anchor = link.partition("#")
        links.append(((path.parent / target).resolve() if target else path, anchor))
    return links


def _anchors(path: Path) -> set[str]:
    """Return the anchors that the headings of a Markdown file produce."""
    headings = re.findall(r"^#+ (.+)$", _text(path), re.MULTILINE)
    return {
        re.sub(r"[^\w\- ]", "", heading.strip().lower()).replace(" ", "-")
        for heading in headings
    }


@pytest.mark.parametrize("path", [ROOT / "README.md", *PAGES], ids=str)
def test_local_links_resolve(path):
    for target, anchor in _local_links(path):
        assert target.is_file(), f"{path}: {target} does not exist"
        if anchor:
            assert anchor in _anchors(target), f"{path}: no #{anchor} in {target}"


@pytest.mark.parametrize("index", [ROOT / "README.md", DOCS / "README.md"], ids=str)
def test_table_of_contents_lists_every_page(index):
    linked = {target for target, _ in _local_links(index)}
    assert PAGES
    assert [page for page in PAGES if page not in linked and page != index] == []


def test_every_environment_variable_is_documented():
    text = (DOCS / "configuration.md").read_text(encoding="utf-8")
    for variable, setting in ENV_MAP.items():
        assert f"| `{variable}` | `{'.'.join(setting)}` |" in text


def test_every_pipeline_step_is_documented():
    text = (DOCS / "pipeline.md").read_text(encoding="utf-8")
    for key, _title, module, _kind in [*STEPS, POS_STEP]:
        assert f"| {key} | `{module}` |" in text


def test_every_command_is_documented():
    for page in (ROOT / "README.md", DOCS / "cli.md"):
        text = page.read_text(encoding="utf-8")
        for command in COMMANDS:
            assert f"| `glfm {command}" in text
