"""The optional packages in pyproject.toml are the ones that the code uses."""

import ast
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# lang2vec imports pkg_resources, which is a part of setuptools.
NEEDED_BY_LANG2VEC = {"setuptools"}


def _imported_packages() -> set[str]:
    names = set()
    for path in (ROOT / "src").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text("utf-8"))):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and not node.level:
                names.add(node.module)
    packages = {name.partition(".")[0] for name in names}
    return packages - set(sys.stdlib_module_names) - {"glfm"}


def test_data_extra_has_the_imported_packages():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text("utf-8"))["project"]
    extra = {
        re.match(r"[\w-]+", requirement)[0]
        for requirement in project["optional-dependencies"]["data"]
    }
    assert extra - NEEDED_BY_LANG2VEC == _imported_packages()
    assert project["dependencies"] == []
