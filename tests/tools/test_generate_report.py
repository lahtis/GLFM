"""Tests that Markdown and HTML reports include the new audit summary."""

import json
from pathlib import Path

import pytest

from glfm.run_full_pipeline import STEPS
from glfm.tools import generate_report as report
from glfm.tools.validate_language_files import NOT_CHECKED


def test_reports_include_iso639_5_and_glottolog_audits(
    tmp_path, monkeypatch
) -> None:
    data_dir = tmp_path / "data"
    data_dir.mkdir()
    (data_dir / "unified_languages.json").write_text(
        json.dumps({
            "fin": {
                "iso639_5": "urj",
                "glottocode": "finn1318",
                "glottolog": {"lineage": ["ural1272"]},
            },
            "eng": {
                "iso639_5": "",
                "glottocode": "stan1293",
                "glottolog": {"lineage": []},
            },
        }),
        encoding="utf-8",
    )
    (data_dir / "glottolog_source.json").write_text(
        json.dumps({
            "source": "wikidata_fallback",
            "record_count": 1,
            "lineage_count": 0,
        }),
        encoding="utf-8",
    )
    bundled_dir = tmp_path / "bundled"
    bundled_dir.mkdir()
    (bundled_dir / "uralic_languages.json").write_text("{}", encoding="utf-8")

    monkeypatch.setattr(report, "get_data_dir", lambda: data_dir)
    monkeypatch.setattr(report, "get_bundled_data_dir", lambda: bundled_dir)
    monkeypatch.setattr(report, "load_iso_639_5", lambda: {"urj": {}})

    def fake_validation(script, timeout=120):
        success = {
            "validate_bcp47.py": "BCP-47 validation OK",
            "validate_fallbacks.py": "All fallback chains are valid.",
            "validate_iso_consistency.py": "All ISO codes are valid.",
            "validate_glottolog.py": "Glottolog validation OK",
            "validate_pos_stats.py": "POS stats validation OK",
            "validate_datasets.py": "Datasets validation OK",
        }
        if script.name == "validate_language_files.py":
            return "Language files validation FAILED\n  aaa: <made up>", "", 1
        return success[script.name], "", 0

    monkeypatch.setattr(report, "run_validation", fake_validation)
    report.generate_report()

    validation_dir = data_dir / "validation"
    markdown = (validation_dir / "validation_report.md").read_text(encoding="utf-8")
    html = (validation_dir / "validation_report.html").read_text(encoding="utf-8")
    errors = json.loads(
        (validation_dir / "validation_errors.json").read_text(encoding="utf-8")
    )
    assert "ISO 639-5 assignment: **1/2** (50.0%)" in markdown
    assert "ISO 639-5 registry check: OK" in markdown
    assert "Glottolog validation: OK" in markdown
    assert "Glottolog source: **wikidata_fallback**" in markdown
    assert "ISO 639-5 assignment: <strong>1/2</strong> (50.0%)" in html
    assert "ISO 639-5 registry check:" in html
    assert "wikidata_fallback" in html
    assert errors["audit_summary"]["iso639_5_registry_codes"] == 1
    assert errors["audit_summary"]["lineage_records"] == 1
    assert errors["audit_summary"]["glottolog_source"]["source"] == "wikidata_fallback"
    # Every validator is in the report.
    for name in ("POS statistics", "Glottolog", "Datasets"):
        assert f"- {name} validation: OK" in markdown
        assert f"{name} validation: <span class=\"ok\">OK" in html
    assert "- Language files validation: Errors found" in markdown
    assert "aaa: &lt;made up&gt;" in html
    assert errors["datasets"] == errors["pos_stats"] == []
    assert "  aaa: <made up>" in errors["language_files"]
    assert errors["returncodes"]["language_files"] == 1
    # The sums tell which files were checked. Here they do not exist.
    assert errors["datasets_sha256"] == {
        "languages_top20.json.gz": None, "unified_languages.json.gz": None,
    }


def test_report_tells_that_a_file_was_not_checked(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(report, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(report, "load_iso_639_5", dict)

    def fake_validation(script, timeout=120):
        if script.name != "validate_language_files.py":
            return "", "", 0
        return (
            f"{NOT_CHECKED} alphabets.json does not exist\n"
            "Language files validation OK"
        ), "", 0

    monkeypatch.setattr(report, "run_validation", fake_validation)
    report.generate_report()
    text = (tmp_path / "validation" / "validation_report.md").read_text("utf-8")
    assert "- Language files validation: OK, but files not checked: 1\n" in text
    assert "- Datasets validation: OK\n" in text
    assert "alphabets.json does not exist" in text


def test_every_validator_of_the_pipeline_is_in_the_report() -> None:
    modules = {
        module.rpartition(".")[2] for _, _, module, kind in STEPS
        if kind == "validator"
    }
    assert {path.stem for path in report.VALIDATORS.values()} == (
        modules - {"generate_report"}
    )
    assert report.TITLES.keys() == report.VALIDATORS.keys()


@pytest.mark.parametrize(("text", "expected"), [
    ("Reading: /media/made-up/my data/a.json", "Reading: a.json"),
    ("in /media/made-up/my data", "in ."),
    ("/home/made-up/.config/glfm/config.toml: bad", "config.toml: bad"),
    ("File \"/opt/made-up/lib/x.py\", line 1", "File \"x.py\", line 1"),
    ("~/made-up/x.json", "x.json"),
    ("glfm/__init__.py", "glfm/__init__.py"),
    ("https://example.com/a/b and krl/fin", "https://example.com/a/b and krl/fin"),
])
def test_reports_do_not_tell_the_directories(monkeypatch, text, expected) -> None:
    monkeypatch.setenv("HOME", "/home/made-up")
    assert report.hide_paths(text, Path("/media/made-up/my data")) == expected
