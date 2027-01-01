"""The Debian packaging. Nothing is built, signed or uploaded."""

import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from glfm._version import __version__

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ("bash", "git", "dch", "dpkg-buildpackage", "dpkg-parsechangelog")

pytestmark = pytest.mark.skipif(
    not (ROOT / "debian").exists(), reason="the packaging is not in this copy"
)


def test_debian_package_has_the_version_of_the_program():
    first = (ROOT / "debian" / "changelog").read_text("utf-8").split("\n")[0]
    assert re.match(r"glfm \((.+?)\) ", first)[1] == __version__


@pytest.fixture
def publish(tmp_path):
    """Return a function that shows what the script would build."""
    missing = [tool for tool in TOOLS if not shutil.which(tool)]
    if missing:
        pytest.skip(f"not installed: {', '.join(missing)}")
    repo = tmp_path / "repo"
    for name in ("scripts/publish-ppa.sh", "debian/changelog", "debian/control",
                 "src/glfm/_version.py"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, repo / name)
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
