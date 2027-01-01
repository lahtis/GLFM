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
    (data_dir / "languages_top20.json").write_text(
        json.dumps({"fin": {"iso639_5": "urj"}}), encoding="utf-8"
    )
    (data_dir / "validation").mkdir()
    (data_dir / "validation" / "validation_report.md").write_text("old")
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

    runs = []

    def fake_validation(script, options=(), timeout=120):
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
        runs.append((script.name, *(Path(x).name for x in options[1::2])))
        # Only the consumer dataset has this error.
        if script.name == "validate_iso_consistency.py" and "top20" in options[1]:
            return "ISO validation FAILED\n  fin: wrong code", "", 1
        return success[script.name], "", 0

    monkeypatch.setattr(report, "run_validation", fake_validation)
    report.generate_report()

    validation_dir = data_dir / "validation"
    markdown = (
        validation_dir / "unified_languages_validation_report.md"
    ).read_text(encoding="utf-8")
    html = (
        validation_dir / "unified_languages_validation_report.html"
    ).read_text(encoding="utf-8")
    both = json.loads(
        (validation_dir / "validation_errors.json").read_text(encoding="utf-8")
    )
    errors = both["research"]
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
    for name in ("POS statistics", "Glottolog", "Datasets (both)"):
        assert f"- {name} validation: OK" in markdown
        assert f"{name} validation: <span class=\"ok\">OK" in html
    assert "- Language files (shared) validation: Errors found" in markdown
    assert "aaa: &lt;made up&gt;" in html
    assert errors["datasets"] == errors["pos_stats"] == []
    assert "  aaa: <made up>" in errors["language_files"]
    assert errors["returncodes"]["language_files"] == 1
    # The sums tell which files were checked. Here they do not exist.
    assert both["datasets_sha256"] == {
        "languages_top20.json.gz": None, "unified_languages.json.gz": None,
    }

    # The consumer dataset has a report of its own, with its own figures.
    consumer = (
        validation_dir / "languages_top20_validation_report.md"
    ).read_text(encoding="utf-8")
    assert markdown.startswith("# GLFM Research Dataset – Validation Report\n")
    assert consumer.startswith("# GLFM Consumer Dataset – Validation Report\n")
    assert "<h1>GLFM Research Dataset – Validation Report</h1>" in html
    assert "**Dataset:** languages_top20.json\n" in consumer
    assert "- Total languages: **1**" in consumer
    assert "ISO 639-5 assignment: **1/1** (100.0%)" in consumer
    assert "- ISO validation: OK" in markdown
    assert "- ISO validation: Errors found" in consumer
    assert "  fin: wrong code" in both["consumer"]["iso"]
    assert errors["iso"] == []
    # The common report of the earlier versions is not left there.
    assert not (validation_dir / "validation_report.md").exists()
    # The lists of errors do not replace each other.
    assert sorted(runs) == sorted([
        ("validate_datasets.py",),
        *(
            (f"validate_{name}.py", dataset, *([prefix + errors] if errors else []))
            for dataset, prefix in (
                ("unified_languages.json", ""),
                ("languages_top20.json", "consumer_"),
            )
            for name, errors in (
                ("bcp47", ""), ("fallbacks", "fallback_errors.json"),
                ("iso_consistency", "iso_errors.json"),
                ("pos_stats", "pos_stats_errors.json"),
                ("glottolog", "glottolog_errors.json"),
            )
        ),
    ])


def test_validators_get_their_options(tmp_path, monkeypatch) -> None:
    """The real validators check the file that the report tells them to."""
    monkeypatch.setenv("PYTHONPATH", str(report.TOOLS.parent.parent))
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    (tmp_path / "validation").mkdir()
    (tmp_path / "languages_top20.json").write_text(
        json.dumps({"aaa": {"bcp47": "wrong_tag", "fallback": "zzz"}})
    )
    for key, text in (("bcp47", "wrong_tag"), ("fallbacks", "'zzz'")):
        result = report._run_validator(key, tmp_path, "consumer")
        assert result["returncode"] == 1
        assert text in result["stdout"]
    assert (tmp_path / "validation" / "consumer_fallback_errors.json").exists()
    result = report._run_validator("pos_stats", tmp_path, "consumer")
    assert result["returncode"] == 0


def test_report_tells_that_a_file_was_not_checked(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(report, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(report, "load_iso_639_5", dict)

    def fake_validation(script, options=(), timeout=120):
        if script.name != "validate_language_files.py":
            return "", "", 0
        return (
            f"{NOT_CHECKED} alphabets.json does not exist\n"
            "Language files validation OK"
        ), "", 0

    monkeypatch.setattr(report, "run_validation", fake_validation)
    report.generate_report()
    text = (
        tmp_path / "validation" / "languages_top20_validation_report.md"
    ).read_text("utf-8")
    line = "- Language files (shared) validation: OK, but files not checked: 1\n"
    assert line in text
    assert "- Datasets (both) validation: OK\n" in text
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


def test_consumer_report_tells_what_was_left_out(tmp_path, monkeypatch) -> None:
    def entry(ltype="L", lineage=(), **fields):
        names = [f"Name of {code}" for code in lineage]
        tree = {"lineage": list(lineage), "lineage_names": names}
        return {"language_type": ltype, "glottolog": tree, **fields}

    relatives = [{"lang": "ext"}, {"lang": "two"}]
    research = {
        "one": entry(related_languages=relatives, nearest_languages=[]),
        "two": entry(related_languages=[]),
        "ext": entry("E", ["sign1238"]),
        "con": entry("C"),
        "new": entry("X"),
        "sig": entry(lineage=["aaaa1111", "sign1238"]),
        "unw": entry(),
        "unk": entry(),
    }
    consumer = {
        "one": entry(related_languages=relatives[1:]),
        "two": entry(related_languages=[]),
    }
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setattr(report, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(report, "load_iso_639_5", dict)
    monkeypatch.setattr(report, "run_validation", lambda *_args: ("", "", 0))
    for name, data in (
        ("unified_languages", research), ("languages_top20", consumer),
        ("writing_status", {
            "unw": {"writing_status": "unwritten"}, "unk": {"writing_status": ""},
        }),
    ):
        (tmp_path / f"{name}.json").write_text(json.dumps(data))
    report.generate_report()

    validation_dir = tmp_path / "validation"
    both = json.loads((validation_dir / "validation_errors.json").read_text())
    assert both["consumer"]["left_out"] == {
        "research_languages": 8,
        "languages": 6,
        "reasons": {
            "Type: extinct": 1, "Type: constructed": 1, "Type: X": 1,
            "Group: Name of sign1238": 1, "Unwritten": 1,
            "Not known to be written": 1,
        },
        "fields": ["nearest_languages"],
        "languages_with_fewer_relatives": 1,
    }
    assert "left_out" not in both["research"]
    for ending, line in (
        (".md", "- {}\n"), (".html", "<li>{}</li>"),
    ):
        texts = [
            (validation_dir / f"{name}_validation_report{ending}")
            .read_text("utf-8") for name in ("languages_top20", "unified_languages")
        ]
        for fact in (
            "Type: extinct: 1", "Unwritten: 1", "Fields left out: nearest_languages",
            "Languages whose related languages were partly left out, because they "
            "are not in the dataset: 1",
        ):
            assert line.format(fact) in texts[0]
        assert report.LEFT_OUT_TITLE in texts[0]
        assert report.LEFT_OUT_TITLE not in texts[1]
