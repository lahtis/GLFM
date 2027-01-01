"""The tools find the datasets where the pipeline writes them."""

import json
import sys

import pytest

from glfm.tools import all_language_tests, compress_stdlib, convert_to_msgpack


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setattr(sys, "argv", ["tool"])
    for tool in (all_language_tests, compress_stdlib, convert_to_msgpack):
        monkeypatch.setattr(tool, "get_data_dir", lambda: tmp_path)
    text = json.dumps({"aaa": {"bcp47": "aaa"}})
    (tmp_path / "unified_languages.json").write_text(text)
    (tmp_path / "languages_top20.json").write_text(text)
    return tmp_path


def test_all_language_tests(data_dir):
    assert all_language_tests.main() == 0
    validation = data_dir / "validation"
    assert json.loads((validation / "all_languages_errors.json").read_text()) == []
    assert (validation / "all_languages_list.json").exists()
    # This is the file of generate_report.
    assert not (validation / "validation_errors.json").exists()


def test_compress_stdlib_does_not_replace_the_dataset(data_dir):
    dataset = data_dir / "languages_top20.json.gz"
    dataset.write_bytes(b"dataset")
    assert compress_stdlib.main() == 0
    assert dataset.read_bytes() == b"dataset"
    assert (data_dir / "compression" / "languages_top20.pkl.gz").exists()


def test_convert_to_msgpack(data_dir, monkeypatch):
    class FakeMsgpack:
        @staticmethod
        def packb(data, use_bin_type):
            return json.dumps(data).encode()

    monkeypatch.setattr(convert_to_msgpack, "_require_msgpack", lambda: FakeMsgpack)
    assert convert_to_msgpack.main() == 0
    assert (data_dir / "languages_top20.msgpack").exists()
