"""Tests for glfm.packages."""

import gzip
import io

import pytest

from glfm import packages
from glfm.errors import DataError

REPORTS = {".md": "# Hyvä".encode(), ".html": b"<p>good</p>"}
DATA = b'{"aaa": {"name": "Alpha"}}'


def test_reports_do_not_change_the_data():
    # A header that has the name of the file
    file = io.BytesIO()
    with gzip.GzipFile("name.json", "wb", fileobj=file) as f:
        f.write(DATA)
    package = packages.add_reports(file.getvalue(), REPORTS)
    assert packages.read_reports(package) == REPORTS
    assert gzip.decompress(package) == DATA
    with gzip.open(io.BytesIO(package), "rt") as f:
        assert f.read() == DATA.decode()
    # The reports are replaced, not repeated.
    new = {".md": b"new", ".html": b""}
    assert packages.read_reports(packages.add_reports(package, new)) == new


@pytest.mark.parametrize("package", [
    b"", b"not gzip at all", gzip.compress(DATA),
    gzip.compress(DATA)[:3] + b"\x04" + gzip.compress(DATA)[4:10] + b"\xff\xff",
])
def test_package_without_reports(package):
    assert packages.read_reports(package) == {}


def test_too_long_reports_are_an_error():
    half = b"x" * 40_000
    for reports in (
        {".md": b"x" * 70_000, ".html": b""}, {".md": half, ".html": half},
    ):
        with pytest.raises(DataError, match="too long"):
            packages.add_reports(gzip.compress(DATA), reports)
