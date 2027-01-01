"""Tests for glfm.tools.build_language_package. The data is made up."""

import gzip
import hashlib
import json
import os
import sys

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


def _read(path):
    return json.loads(gzip.decompress(path.read_bytes()))


def test_one_file_has_the_data_of_every_file(data_dir, capsys):
    assert builder.main() == 0
    path = data_dir / "language_data.json.gz"
    parts = _read(path)
    assert parts["alphabets"] == {"aaa": "alphabets.json"}
    assert parts == {
        name.removesuffix(".json"): json.loads((data_dir / name).read_text())
        for name in NAMES
    }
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
    package = data_dir / "language_data.json.gz"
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

    path = data_dir / "language_data.json.gz"
    path.write_bytes(gzip.compress(b'{"alphabets": {}}'))
    assert "wrong parts" in builder.find_package_errors(data_dir)[0]
    path.write_bytes(b"broken")
    assert "Could not read" in builder.find_package_errors(data_dir)[0]
