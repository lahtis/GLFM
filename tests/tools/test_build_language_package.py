"""Tests for glfm.tools.build_language_package. The data is made up."""

import hashlib
import json
import os
import sys
import zipfile

import pytest

from glfm.tools import build_language_package as builder

NAMES = list(builder.PACKAGE_FILES)


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(sys, "argv", ["build_language_package"])
    for name in NAMES:
        (tmp_path / name).write_text(json.dumps({"aaa": name}))
    return tmp_path


def test_package_has_every_file_as_it_is(data_dir, capsys):
    assert builder.main() == 0
    path = data_dir / "language_files.zip"
    with zipfile.ZipFile(path) as archive:
        assert archive.namelist() == NAMES
        for name in NAMES:
            assert archive.read(name) == (data_dir / name).read_bytes()
    assert hashlib.sha256(path.read_bytes()).hexdigest() in capsys.readouterr().out
    assert builder.find_package_errors(data_dir) == []


def test_every_optional_file_of_the_show_command_is_in_the_package():
    from glfm import show

    files = {
        value for name, value in vars(show).items() if name.endswith("_FILENAME")
    }
    assert files <= set(NAMES)


def test_same_files_make_the_same_package(data_dir):
    first = builder.build_language_package(data_dir)
    for name in NAMES:
        os.utime(data_dir / name, (10**9, 10**9))
    assert builder.build_language_package(data_dir) == first


@pytest.mark.parametrize("text", [None, "{", "[]", "{}"])
def test_old_package_is_kept_if_a_file_cannot_be_used(data_dir, caplog, text):
    path = data_dir / "related_languages.json"
    if text is None:
        path.unlink()
    else:
        path.write_text(text)
    package = data_dir / "language_files.zip"
    package.write_bytes(b"old")
    assert builder.main() == 1
    assert package.read_bytes() == b"old"
    assert "related_languages.json" in caplog.text
    if text is None:
        assert "glfm.tools.build_related_languages" in caplog.text


def test_errors_of_the_package(data_dir):
    builder.main()
    (data_dir / NAMES[0]).write_text('{"aaa": "new"}')
    (data_dir / NAMES[1]).unlink()
    errors = builder.find_package_errors(data_dir)
    assert len(errors) == 1
    assert NAMES[0] in errors[0]

    path = data_dir / "language_files.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(NAMES[0], "{}")
    assert "wrong files" in builder.find_package_errors(data_dir)[0]
    path.write_bytes(b"broken")
    assert "Could not read" in builder.find_package_errors(data_dir)[0]
