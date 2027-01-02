"""The Debian packaging. Nothing is built, signed or uploaded."""

import ast
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from glfm._version import __version__

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("bash", "git", "dch", "dpkg-buildpackage", "dpkg-parsechangelog")

pytestmark = pytest.mark.skipif(
    not (ROOT / "debian").exists(), reason="the packaging is not in this copy"
)


def _changelog_of_the_release() -> str:
    """Return debian/changelog with the version as it is in the repository.

    Launchpad runs the tests in the package of a PPA, where the version has an
    ending, such as 1.2.3ppa1~noble1.
    """
    text = (ROOT / "debian" / "changelog").read_text("utf-8")
    return re.sub(r"\A(glfm \([\d.]+)ppa\d+~[a-z]+\d+\)", r"\1)", text)


def test_debian_package_has_the_version_of_the_program():
    first = _changelog_of_the_release().split("\n")[0]
    assert re.match(r"glfm \((.+?)\) ", first)[1] == __version__


def test_version_is_checked_also_in_a_ppa_package(monkeypatch, tmp_path):
    (tmp_path / "debian").mkdir()
    changelog = tmp_path / "debian" / "changelog"
    monkeypatch.setitem(globals(), "ROOT", tmp_path)
    changelog.write_text(f"glfm ({__version__}ppa1~noble1) noble; urgency=low\n")
    test_debian_package_has_the_version_of_the_program()
    changelog.write_text("glfm (0.0.1ppa1~noble1) noble; urgency=low\n")
    with pytest.raises(AssertionError):
        test_debian_package_has_the_version_of_the_program()


@pytest.fixture
def publish(tmp_path):
    """Return a function that shows what the script would build."""
    missing = [tool for tool in TOOLS if not shutil.which(tool)]
    if missing:
        pytest.skip(f"not installed: {', '.join(missing)}")
    repo = tmp_path / "repo"
    for name in ("scripts/publish-ppa.sh", "debian/control",
                 "src/glfm/_version.py"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, repo / name)
    (repo / "debian" / "changelog").write_text(
        _changelog_of_the_release(), encoding="utf-8"
    )
    env = {
        **os.environ, "HOME": str(tmp_path), "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com",
    }

    def run(*args, tag=None, settings=None):
        if settings:
            (repo / "scripts" / "ppa.conf").write_text(settings)
        commands = [["git", "init", "-q"], ["git", "add", "-A"],
                    ["git", "commit", "-qm", "test", "--allow-empty"]]
        if tag:
            commands.append(["git", "tag", tag])
        for command in commands:
            subprocess.run(command, cwd=repo, env=env, check=True)
        command = ["bash", "scripts/publish-ppa.sh", "--dry-run", *args]
        return subprocess.run(
            command, cwd=repo, env=env, capture_output=True, text=True,
        )

    return run


@pytest.mark.parametrize("prefix", ["v.", "v", ""])
def test_script_finds_the_tag_and_the_version(publish, prefix):
    result = publish(tag=prefix + __version__, settings='series="aaa bbb"\n')
    assert result.returncode == 0, result.stderr
    assert result.stdout.splitlines() == [
        f"{name}: dist/PPA/{__version__}ppa1~{name}1/" for name in ("aaa", "bbb")
    ]


def test_script_works_without_the_settings(publish):
    # ppa.conf is not in git, so a new clone does not have it.
    result = publish("--series", "aaa", tag=f"v.{__version__}")
    assert result.returncode == 0, result.stderr


def test_script_tells_what_is_missing(publish):
    assert "--series" in publish().stderr
    assert "There is no tag" in publish("--series", "aaa").stderr


def test_debian_build_has_the_packages_that_the_tests_import():
    """Launchpad installs only the packages in Build-Depends."""
    imported = set()
    for path in (ROOT / "tests").glob("**/*.py"):
        for node in ast.parse(path.read_text(encoding="utf-8")).body:
            if isinstance(node, ast.Import):
                imported |= {name.name.split(".")[0] for name in node.names}
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
    needed = imported - sys.stdlib_module_names - {"glfm", "tests"}
    control = (ROOT / "debian" / "control").read_text(encoding="utf-8")
    build_depends = control.split("Build-Depends:")[1].split("\nStandards")[0]
    packages = set(re.findall(r"python3-([\w-]+)", build_depends))
    assert "pytest" in needed
    assert needed <= packages
