"""Tests for the glfm command and glfm show."""

import gzip
import json

import pytest

from glfm import cli, show
from glfm._version import __version__

LANGUAGES = {
    "aaa": {
        "name": "Alpha", "iso639_1": "aa", "iso639_2B": "alp",
        "iso639_3": "aaa", "bcp47": "aa-Latn-XA", "glottocode": "alph1234",
        "language_type": "L", "family": "Made-up", "iso639_5": "", "fallback": "bbb",
        "related_languages": [
            {"lang": "bbb"}, {"lang": "ccc"},
        ],
        "lineage_of": "aaa", "region_language": "",
    },
    "bbb": {"name": "Beta Two", "iso639_3": "bbb", "fallback": "bbb"},
    "ccc": {"name": "Same", "iso639_3": "ccc"},
    "ddd": {"name": "Same", "iso639_3": "ddd"},
    # The name is the code of another language.
    "eee": {"name": "aaa", "iso639_3": "eee"},
}

# The language aaa with --json: the relatives have their codes of two letters.
SHOWN = {
    **LANGUAGES["aaa"],
    "related_languages": [
        {"lang": "bbb", "iso639_1": ""}, {"lang": "ccc", "iso639_1": ""},
    ],
}


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "config.toml"))
    monkeypatch.delenv("GLFM_SHOW_NEIGHBORS", raising=False)
    monkeypatch.setattr(show, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(show, "get_output_dir", lambda: tmp_path)
    return tmp_path


def _write(path, languages):
    path.write_bytes(gzip.compress(json.dumps(languages).encode()))


@pytest.fixture
def dataset(data_dir):
    _write(data_dir / "unified_languages.json.gz", LANGUAGES)
    return data_dir


def test_without_a_command_only_the_help_is_shown(monkeypatch, capsys):
    def no_import(_name):
        raise AssertionError("a command was run")

    monkeypatch.setattr(cli.importlib, "import_module", no_import)
    assert cli.main([]) == 0
    text = capsys.readouterr().out
    for command in cli.COMMANDS:
        assert command in text


@pytest.mark.parametrize("arguments", [["--with-pos"], ["unknown"]])
def test_unknown_command_is_an_error(arguments, capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(arguments)
    assert error.value.code == 2
    assert "pipeline" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["--version"])
    assert error.value.code == 0
    assert capsys.readouterr().out.strip() == f"glfm {__version__}"


@pytest.mark.parametrize("command", cli.COMMANDS)
def test_every_command_has_its_own_help(command, capsys):
    with pytest.raises(SystemExit) as error:
        cli.main([command, "--help"])
    assert error.value.code == 0
    assert f"usage: glfm {command} " in capsys.readouterr().out


@pytest.mark.parametrize("arguments, usage", [
    (["help"], "usage: glfm [-h]"),
    (["help", "pipeline"], "usage: glfm pipeline "),
    (["help", "show"], "usage: glfm show "),
    (["--help"], "usage: glfm [-h]"),
    (["--help", "pipeline"], "usage: glfm pipeline "),
    (["-h", "download"], "usage: glfm download "),
    (["pipeline", "help"], "usage: glfm pipeline "),
    (["download", "help"], "usage: glfm download "),
])
def test_help_works_as_a_word(arguments, usage, capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(arguments)
    assert error.value.code == 0
    assert usage in capsys.readouterr().out


def test_help_can_be_the_name_of_a_language(dataset, capsys):
    _write(dataset / "unified_languages.json.gz", {
        "hhh": {"name": "Help", "iso639_3": "hhh"},
    })
    assert cli.main(["show", "help"]) == 0
    assert "Help (hhh)" in capsys.readouterr().out


def test_help_of_an_unknown_command_is_an_error(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["help", "unknown"])
    assert error.value.code == 2
    assert "pipeline" in capsys.readouterr().err


def test_commands_get_their_arguments(monkeypatch, tmp_path, capsys):
    from glfm import download

    calls = []
    saved = tmp_path / "data.json.gz"
    saved.write_bytes(b"data")
    monkeypatch.setattr(
        download, "download_here",
        lambda force, tier: calls.append((force, tier)) or saved,
    )
    assert cli.main(["download", "--tier", "research", "--force"]) == 0
    assert calls == [(True, "research")]

    monkeypatch.setattr(
        download, "download_data",
        lambda force, tier: calls.append((force, tier)) or tmp_path,
    )
    (tmp_path / "languages_top20.json.gz").write_bytes(b"data")
    assert cli.main(["download", "--install"]) == 0
    assert calls[1:] == [(False, "consumer")]

    assert cli.main(["pipeline", "--list"]) == 0
    assert "generate" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("aaa", ["aaa"]), (" AAA ", ["aaa"]), ("aa", ["aaa"]),
        ("alp", ["aaa"]), ("ALPHA", ["aaa"]), ("beta two", ["bbb"]),
        ("same", ["ccc", "ddd"]), ("Alph", []), ("", []),
        ("aa-Latn-XA", ["aaa"]), ("aa-XA", ["aaa"]), ("AA_xa", ["aaa"]),
        ("aaa-Latn", ["aaa"]), ("aa-Cyrl-001", ["aaa"]), ("alph1234", ["aaa"]),
        ("zz-Latn-XA", []), ("aa-", []), ("aa-nonsense", []),
    ],
)
def test_find_languages(query, expected):
    assert show.find_languages(LANGUAGES, query) == expected


def test_show_prints_a_summary(dataset, capsys):
    assert cli.main(["show", "aa"]) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0] == "Alpha (aaa)"
    text = "\n".join(lines)
    assert "aa, alp, aaa" in text
    assert "living" in text
    assert "  Related languages:\n    Beta Two (bbb)" in text
    # Unknown facts are left out.
    assert "Region" not in text


def test_show_leaves_out_a_fallback_to_the_language_itself(dataset, capsys):
    assert cli.main(["show", "Beta", "Two"]) == 0
    assert "Fallback" not in capsys.readouterr().out


def test_number_of_neighbors(dataset, monkeypatch, capsys):
    monkeypatch.setenv("GLFM_SHOW_NEIGHBORS", "1")
    cli.main(["show", "aaa"])
    assert "(ccc)" not in capsys.readouterr().out
    cli.main(["show", "aaa", "--neighbors", "2"])
    assert "(ccc)" in capsys.readouterr().out


def test_show_json(dataset, capsys):
    assert cli.main(["show", "aaa", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == SHOWN
    cli.main(["show", "aaa", "--json", "-n", "1"])
    assert len(json.loads(capsys.readouterr().out)["related_languages"]) == 1


@pytest.mark.parametrize("command", [["show", "--json"], ["--research"]])
def test_json_has_the_short_codes_of_the_relatives(data_dir, capsys, command):
    related = [{"lang": "aaa", "distance_km": 5}, {"lang": "ccc"}, {"lang": "zzz"}]
    languages = {**LANGUAGES, "bbb": {"name": "Beta", "related_languages": related}}
    _write(data_dir / "unified_languages.json.gz", languages)
    assert cli.main([*command, "bbb"]) == 0
    # It is empty for ccc, which has no code, and zzz, which is not in the dataset.
    assert json.loads(capsys.readouterr().out)["related_languages"] == [
        {"lang": "aaa", "iso639_1": "aa", "distance_km": 5},
        {"lang": "ccc", "iso639_1": ""},
        {"lang": "zzz", "iso639_1": ""},
    ]


def test_show_uses_the_merged_data_of_the_dataset(data_dir, capsys):
    merged = {
        "native_name": "Alfa", "name_locale": "aa",
        "alphabet_locale": "aa",
        "alphabets": {"aa": {"letters": "a b"}, "aa-XA": {"letters": "c"}},
        "region_formats": {"aa": {}, "aa-XA": {}},
    }
    _write(
        data_dir / "unified_languages.json.gz",
        {"aaa": {**LANGUAGES["aaa"], **merged}},
    )
    # An old file does not replace the data of the dataset.
    (data_dir / "language_names.json").write_text(
        '{"aaa": {"native_name": "old", "name_locale": "aa"}}'
    )
    cli.main(["show", "aaa", "--json"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["native_name"] == "Alfa"
    assert shown["letters"] == "a b"
    assert shown["format_locales"] == ["aa", "aa-XA"]
    # The data of every locale is only in the dataset.
    assert not {"alphabets", "region_formats"} & shown.keys()
    cli.main(["show", "aaa"])
    assert "Alfa" in capsys.readouterr().out


def test_show_has_the_relatives_if_the_file_exists(dataset, capsys):
    # The data of the related step has not been merged into this dataset.
    entry = {
        field: value for field, value in LANGUAGES["aaa"].items()
        if field not in show.FILE_FIELDS[show.RELATED_FILENAME]
    }
    _write(dataset / "unified_languages.json.gz", {**LANGUAGES, "aaa": entry})
    related = [{"lang": "bbb", "group": "g"}, {"lang": "ccc", "group": "g"}]
    (dataset / "related_languages.json").write_text(json.dumps(
        {"aaa": {
            "lineage_of": "aaa", "related_languages": related,
            "region_language": "ddd",
        }}
    ))
    cli.main(["show", "aaa"])
    text = capsys.readouterr().out
    assert text.endswith(
        "  Related languages:\n    Beta Two (bbb)\n    Same (ccc)\n"
        "  Region language: Same (ddd)\n"
    )
    cli.main(["show", "aaa", "--json", "-n", "1"])
    shown = json.loads(capsys.readouterr().out)
    assert shown["related_languages"] == [{**related[0], "iso639_1": ""}]
    # A language that is not in the file
    cli.main(["show", "bbb", "--json", "-n", "1"])
    assert "related_languages" not in json.loads(capsys.readouterr().out)


@pytest.mark.parametrize(
    ("query", "message"), [("same", "Same (ddd)"), ("zzz", "not found: zzz")]
)
def test_show_fails_without_exactly_one_language(dataset, capsys, query, message):
    assert cli.main(["show", query]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert message in output.err


def test_show_uses_the_dataset_that_exists(data_dir, capsys):
    _write(data_dir / "languages_top20.json.gz", {"bbb": LANGUAGES["bbb"]})
    assert cli.main(["show", "bbb"]) == 0
    assert cli.main(["show", "bbb", "--tier", "research"]) == 1


def test_show_reads_only_the_output_directory(monkeypatch, tmp_path, capsys):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "config.toml"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    monkeypatch.setattr(show, "get_data_dir", lambda: tmp_path)
    # A dataset of the pipeline that has not been validated, and the work folder
    _write(tmp_path / "unified_languages.json.gz", LANGUAGES)
    monkeypatch.chdir(tmp_path)
    assert cli.main(["show", "aaa"]) == 1
    output = tmp_path / "share" / "glfm"
    output.mkdir(parents=True)
    _write(output / "unified_languages.json.gz", LANGUAGES)
    assert cli.main(["show", "aaa"]) == 0
    assert "Alpha (aaa)" in capsys.readouterr().out


def test_missing_dataset_tells_what_to_do(data_dir, caplog):
    assert cli.main(["show", "aaa"]) == 1
    assert "glfm download" in caplog.text


def test_broken_dataset_is_reported(data_dir, caplog):
    (data_dir / "languages_top20.json.gz").write_bytes(b"not gzip")
    assert cli.main(["show", "aaa"]) == 1
    assert "Could not read" in caplog.text


@pytest.fixture
def paths(monkeypatch, tmp_path):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "config.toml"))
    monkeypatch.setattr("glfm.paths.get_data_dir", lambda: tmp_path / "data")
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "share"))
    return tmp_path


# Old versions of setuptools write the license to the field License.
@pytest.mark.parametrize("license_field", ["License-Expression", "License"])
def test_about_tells_the_facts_of_the_package(
    paths, monkeypatch, capsys, license_field
):
    from email.message import Message

    package = Message()
    package["Summary"] = "Made-up summary"
    package["Author"] = "Made-up author"
    package[license_field] = "MIT"
    package["Project-URL"] = "Homepage, https://example.com/a, b"
    monkeypatch.setattr(cli.metadata, "metadata", lambda _name: package)

    assert cli.main(["--about"]) == 0
    text = capsys.readouterr().out
    for fact in (
        __version__, "Made-up summary", "Made-up author", "MIT",
        "https://example.com/a, b", str(paths / "data"),
        str(paths / "share" / "glfm"),
        f"{paths / 'config.toml'} (not created",
    ):
        assert fact in text


def test_about_works_without_an_installation(paths, monkeypatch, capsys):
    def not_installed(name):
        raise cli.metadata.PackageNotFoundError(name)

    monkeypatch.setattr(cli.metadata, "metadata", not_installed)
    (paths / "config.toml").write_text("")
    assert cli.main(["--about"]) == 0
    text = capsys.readouterr().out
    assert __version__ in text
    assert "Author" not in text
    assert "not created" not in text


def test_help_mentions_about(capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["--help"])
    assert error.value.code == 0
    assert "--about" in capsys.readouterr().out


def test_research_shows_all_data_of_the_research_dataset(dataset, capsys):
    consumer = {"aaa": {"name": "From the consumer dataset"}}
    _write(dataset / "languages_top20.json.gz", consumer)
    for query in ("aaa", "aa", "Alpha"):
        assert cli.main(["--research", query]) == 0
        assert json.loads(capsys.readouterr().out) == SHOWN

    assert cli.main(["--research", "aaa", "--neighbors", "1"]) == 0
    assert len(json.loads(capsys.readouterr().out)["related_languages"]) == 1


def test_research_needs_the_research_dataset(data_dir, caplog):
    _write(data_dir / "languages_top20.json.gz", LANGUAGES)
    assert cli.main(["--research", "aaa"]) == 1
    assert "glfm download --tier research" in caplog.text


def test_research_needs_a_language(data_dir, capsys):
    with pytest.raises(SystemExit) as error:
        cli.main(["--research"])
    assert error.value.code == 2
    assert "usage: glfm --research " in capsys.readouterr().err


def test_find_by_part_puts_the_starts_of_words_first():
    languages = {
        "aaa": {"name": "Xgreek"},
        "bbb": {"name": "Old Greek (to 1)"},
        "ccc": {"name": "Greek Two"},
        "ddd": {"name": "Other", "official_name": "Greekish"},
        "eee": {"name": "Else"},
        "fff": {},
    }
    found = show.find_by_part(languages, " GREEK")
    assert found == ["ccc", "bbb", "ddd", "aaa"]
    assert show.find_by_part(languages, "(to") == ["bbb"]
    assert show.find_by_part(languages, " ") == []


@pytest.mark.parametrize("command", [["show"], ["--research"]])
def test_part_of_a_name_lists_the_languages(dataset, capsys, command):
    assert cli.main([*command, "alph"]) == 1
    output = capsys.readouterr()
    # One match is listed too, and its data is not shown.
    assert output.out == ""
    assert "  Alpha (aaa)" in output.err


def test_the_list_has_a_limit(dataset, monkeypatch, capsys):
    monkeypatch.setenv("GLFM_SHOW_MATCHES", "1")
    assert cli.main(["show", "sam"]) == 1
    text = capsys.readouterr().err
    assert "Same (ccc)" in text
    assert "Same (ddd)" not in text
    assert "and 1 more" in text


COMMANDS_WITH_JSON = pytest.mark.parametrize(
    "command", [["show"], ["--research"]]
)


@COMMANDS_WITH_JSON
def test_json_lists_the_matches(dataset, monkeypatch, capsys, command):
    assert cli.main([*command, "alph", "--json"]) == 1
    output = capsys.readouterr()
    assert json.loads(output.out) == {
        "error": "not_found",
        "message": "Language not found: alph",
        "query": "alph",
        "matches": [{"code": "aaa", "name": "Alpha"}],
        "total_matches": 1,
    }
    assert output.err == ""

    assert cli.main([*command, "zzz", "--json"]) == 1
    assert json.loads(capsys.readouterr().out)["matches"] == []

    monkeypatch.setenv("GLFM_SHOW_MATCHES", "1")
    assert cli.main([*command, "same", "--json"]) == 1
    answer = json.loads(capsys.readouterr().out)
    assert answer["error"] == "ambiguous"
    assert answer["matches"] == [{"code": "ccc", "name": "Same"}]
    assert answer["total_matches"] == 2


@COMMANDS_WITH_JSON
def test_json_tells_about_a_missing_dataset(data_dir, capsys, command):
    assert cli.main([*command, "aaa", "--json"]) == 1
    answer = json.loads(capsys.readouterr().out)
    assert answer["error"] == "dataset"
    assert "glfm download" in answer["message"]
    assert "source=" not in answer["message"]


@COMMANDS_WITH_JSON
def test_json_of_a_language_has_no_error(dataset, capsys, command):
    assert cli.main([*command, "aa-XA", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == SHOWN
