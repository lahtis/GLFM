"""Tests for reading JSON in glfm.error_lists. The data is made up."""

import gzip
import json
import tracemalloc

import pytest

from glfm import error_lists
from glfm.errors import DataError, OperationalError

OBJECTS = [
    {},
    {"aaa": {}},
    {"aaa": {"name": "Ä\n\"}{,:", "list": [1, {"b": None}]}, "bbb": [], "\U0001e900": ""},
    {"a": 12345, "b": -1.5e10, "c": True, "d": "x" * 50, "e": 678},
]


@pytest.mark.parametrize("size", [1, 2, 7, 1000])
@pytest.mark.parametrize("indent", [None, 2])
@pytest.mark.parametrize("data", OBJECTS)
def test_chunks_do_not_change_the_data(monkeypatch, tmp_path, size, indent, data):
    monkeypatch.setattr(error_lists, "CHUNK_SIZE", size)
    text = json.dumps(data, ensure_ascii=False, indent=indent).encode()
    plain, packed = tmp_path / "a.json", tmp_path / "a.json.gz"
    plain.write_bytes(b" " + text + b"\n")
    packed.write_bytes(gzip.compress(text))
    for path in (plain, packed):
        assert list(error_lists.iter_json_object(path)) == list(data.items())
        assert error_lists.read_json_object(path) == data


@pytest.mark.parametrize("size", [1, 1000])
@pytest.mark.parametrize("text", [
    "", " ", "{", "broken", '{"a"', '{"a":', '{"a": 1', '{"a": 1,', '{"a": 1,}',
    '{"a" 1}', '{"a": 1 "b": 2}', "{1: 2}", '{"a": {"b": }}', '{"a": 1} x',
    '{"a": "x', "{,}", "[1", "[] x",
])
def test_broken_json_is_told(monkeypatch, tmp_path, size, text):
    monkeypatch.setattr(error_lists, "CHUNK_SIZE", size)
    path = tmp_path / "a.json"
    path.write_text(text)
    with pytest.raises(ValueError):
        json.loads(text)
    with pytest.raises(DataError, match="Invalid JSON"):
        error_lists.read_json_object(path)


@pytest.mark.parametrize("text", ["[]", "1", "null", ' "text" '])
def test_other_json_than_an_object_is_told(tmp_path, text):
    path = tmp_path / "a.json"
    path.write_text(text)
    with pytest.raises(DataError, match="Expected a JSON object"):
        error_lists.read_json_object(path)


def test_files_that_cannot_be_read(tmp_path):
    path = tmp_path / "a.json.gz"
    with pytest.raises(OperationalError, match="Could not read"):
        error_lists.read_json_object(path)
    path.write_bytes(gzip.compress(b'{"a": 1}' * 100)[:-12])
    with pytest.raises((OperationalError, DataError)):
        error_lists.read_json_object(path)
    plain = tmp_path / "a.json"
    plain.write_bytes(b'{"a": "\xff"}')
    with pytest.raises(DataError, match="Invalid JSON"):
        error_lists.read_json_object(plain)


def test_languages_are_not_in_memory_at_the_same_time(monkeypatch, tmp_path):
    monkeypatch.setattr(error_lists, "CHUNK_SIZE", 10_000)
    path = tmp_path / "a.json"
    path.write_text(json.dumps({
        str(number): {"name": "x" * 1000} for number in range(3000)
    }))
    tracemalloc.start()
    try:
        assert sum(1 for _item in error_lists.iter_json_object(path)) == 3000
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert peak < path.stat().st_size / 10
