"""Tests for Glottolog source provenance. Wikidata is never used without asking."""

import pytest

from glfm.errors import DataError, OperationalError
from glfm.tools import build_glottolog_json as builder


def test_records_official_glottolog_as_source(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(
        builder,
        "fetch_from_glottolog",
        lambda _config: {
            "fin": {"glottocode": "finn1318", "lineage": ["ural1272"]}
        },
    )

    data, provenance = builder.build_glottolog({}, with_source=True)

    assert "fin" in data
    assert provenance["source"] == "glottolog_official"
    assert provenance["record_count"] == 1
    assert provenance["lineage_count"] == 1


@pytest.fixture
def broken_glottolog(tmp_path, monkeypatch, request):
    """Glottolog fails, and a query to Wikidata fails the test."""
    def fail(_config):
        raise request.param

    def no_queries(_config):
        pytest.fail("Wikidata was queried")

    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(builder, "load_config", lambda: {})
    monkeypatch.setattr(builder, "fetch_from_glottolog", fail)
    monkeypatch.setattr(builder, "fetch_from_wikidata", no_queries)
    monkeypatch.setattr("sys.argv", ["build_glottolog_json"])
    return tmp_path


ERRORS = [
    OperationalError("unavailable", source="glottolog", retryable=True),
    DataError("broken", source="glottolog"),
]


@pytest.mark.parametrize("broken_glottolog", ERRORS, indirect=True)
def test_failure_keeps_the_old_file_and_does_not_query_wikidata(
    broken_glottolog, caplog
) -> None:
    old = broken_glottolog / "glottolog.json"
    old.write_text('{"fin": {}}')
    assert builder.main() == 1
    assert old.read_text() == '{"fin": {}}'
    assert not (broken_glottolog / "glottolog_source.json").exists()
    assert "--skip glottolog" in caplog.text


@pytest.mark.parametrize("broken_glottolog", ERRORS, indirect=True)
def test_failure_without_an_old_file(broken_glottolog, caplog) -> None:
    assert builder.main() == 1
    assert list(broken_glottolog.iterdir()) == []
    assert "--skip glottolog" not in caplog.text


def test_force_wikidata_bypasses_official_source(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(
        builder,
        "fetch_from_wikidata",
        lambda _config: {"fin": {"glottocode": "finn1318", "lineage": []}},
    )
    monkeypatch.setattr(
        builder,
        "fetch_from_glottolog",
        lambda _config: (_ for _ in ()).throw(AssertionError("must not run")),
    )

    _data, provenance = builder.build_glottolog(
        {}, force_wikidata=True, with_source=True
    )

    assert provenance["source"] == "wikidata_forced"
