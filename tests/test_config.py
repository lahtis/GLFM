# tests/test_config.py

import pytest

from glfm.config import CONFIG_VERSION, DEFAULT_CONFIG, load_config


def test_load_config_returns_deepcopy():
    from glfm.config import load_config
    c1 = load_config()
    c2 = load_config()
    assert c1 is not c2
    assert c1["sources"] is not c2["sources"]

def test_env_override(monkeypatch):
    monkeypatch.setenv("GLFM_WIKIDATA_ENDPOINT", "https://example.com/sparql")
    from glfm.config import load_config
    c = load_config()
    assert c["sources"]["wikidata"]["endpoint"] == "https://example.com/sparql"

def test_glottolog_url_can_be_overridden(monkeypatch):
    monkeypatch.setenv("GLFM_GLOTTOLOG_TREE_URL", "https://example.com/tree.txt")
    from glfm.config import load_config
    c = load_config()
    assert c["sources"]["glottolog"]["tree_url"] == "https://example.com/tree.txt"

def test_env_decimals_parsed(monkeypatch):
    monkeypatch.setenv("GLFM_NEAREST_DECIMALS", "4,6")
    from glfm.config import load_config
    c = load_config()
    assert c["nearest"]["decimals"] == [4, 6]

def test_env_timeout_parsed(monkeypatch):
    monkeypatch.setenv("GLFM_HTTP_TIMEOUT", "30")
    from glfm.config import load_config
    c = load_config()
    assert c["http"]["timeout"] == 30

def test_config_version_is_current():
    from glfm.config import CONFIG_VERSION, load_config
    c = load_config()
    assert c["config_version"] == CONFIG_VERSION

def test_old_config_version_warning_names_an_existing_file(
    monkeypatch, tmp_path, caplog
):
    from glfm.config import load_config

    path = tmp_path / "my-settings.toml"
    path.write_text("config_version = 1\n")
    monkeypatch.setenv("GLFM_CONFIG", str(path))
    load_config()
    assert "older config version" in caplog.text
    assert "config.toml in the GLFM repository" in caplog.text
    assert ".example" not in caplog.text


def test_config_toml_has_the_defaults():
    import copy
    import tomllib
    from pathlib import Path

    from glfm.config import DEFAULT_CONFIG

    path = Path(__file__).resolve().parent.parent / "config.toml"
    if not path.exists():
        return  # not in the source distribution
    defaults = copy.deepcopy(DEFAULT_CONFIG)
    # Built from the version of GLFM, so it is not in the file.
    del defaults["http"]["user_agent"]
    # In download.conf, so that there is only one place to change.
    del defaults["download"]
    assert tomllib.loads(path.read_text("utf-8")) == defaults


@pytest.fixture
def settings(monkeypatch, tmp_path):
    """Return a function that reads the given settings."""
    from glfm import config

    path = tmp_path / "config.toml"
    monkeypatch.setenv("GLFM_CONFIG", str(path))
    monkeypatch.setattr(config, "_warned", set())

    def read(text):
        path.write_text(text, encoding="utf-8")
        return config.load_config()

    return read


CURRENT = f"config_version = {CONFIG_VERSION}\n"


@pytest.mark.parametrize("text", ["", "[show]\nneighbors = 3\n"])
def test_missing_config_version_causes_one_warning(settings, caplog, text):
    settings(text)
    config = settings(text)
    assert caplog.text.count("config_version is missing") == 1
    assert f"config_version = {CONFIG_VERSION}" in caplog.text
    assert config["config_version"] == CONFIG_VERSION
    assert config["show"]["neighbors"] == (3 if text else 5)


@pytest.mark.parametrize("version", ['"9"', "true", "1.5", "[]", "-1"])
def test_wrong_config_version_causes_a_warning(settings, caplog, version):
    config = settings(f"config_version = {version}\n")
    assert "config_version" in caplog.text and "must be" in caplog.text
    assert config == DEFAULT_CONFIG


def test_warning_is_not_lost_when_the_log_is_set_up(
    settings, monkeypatch, caplog
):
    from glfm.logs import configure_logging

    monkeypatch.setattr("logging.basicConfig", lambda **_kwargs: None)
    settings("config_version = 9_999\n")
    caplog.clear()
    monkeypatch.setattr("glfm.config._warned", set())
    configure_logging()
    assert caplog.text == ""
    load_config()
    assert "newer config version" in caplog.text


@pytest.mark.parametrize(
    ("text", "name"),
    [
        ("show = 5", "show"),
        ("[show]\nneighbors = 'many'", "show.neighbors"),
        ("[show]\nneighbors = true", "show.neighbors"),
        ("[show]\nneighbors = 2.5", "show.neighbors"),
        ("[show]\nneighbors = -1", "show.neighbors"),
        ("[show.neighbors]\na = 1", "show.neighbors"),
        ("[paths]\ndata_dir = 1", "paths.data_dir"),
        ("[nearest]\ndecimals = 4", "nearest.decimals"),
        ("[nearest]\ndecimals = [4, 'x']", "nearest.decimals"),
        ("[download]\nconsumer = 'x'", "download.consumer"),
        ("[download.consumer]\nsize_kt = 'x'", "download.consumer.size_kt"),
        (
            "[download.consumer.mirrors]\nown = 1",
            "download.consumer.mirrors.own",
        ),
    ],
)
def test_wrong_value_is_reported_and_not_used(settings, caplog, text, name):
    assert settings(CURRENT + text) == DEFAULT_CONFIG
    assert f"{name} in " in caplog.text
    assert "must be" in caplog.text


def test_right_values_are_used_without_warnings(settings, caplog):
    config = settings(CURRENT + """
[show]
neighbors = 0
[nearest]
decimals = [2, 3]
[download.consumer]
size_kt = 5
[download.consumer.mirrors]
own = "https://example.com/"
""")
    assert config["show"] == {"neighbors": 0, "matches": 20}
    assert config["nearest"]["decimals"] == [2, 3]
    assert config["download"]["consumer"]["size_kt"] == 5
    assert len(config["download"]["consumer"]["mirrors"]) == 2
    assert not [r for r in caplog.records if r.levelname == "WARNING"]


def test_one_wrong_value_does_not_affect_the_others(settings):
    config = settings(CURRENT + "[show]\nneighbors = 'x'\nmatches = 7\n")
    assert config["show"] == {"neighbors": 5, "matches": 7}


@pytest.mark.parametrize(
    "variable",
    ["GLFM_HTTP_TIMEOUT", "GLFM_NEAREST_DECIMALS", "GLFM_SHOW_NEIGHBORS"],
)
@pytest.mark.parametrize("value", ["many", "-1"])
def test_wrong_variable_is_reported_and_not_used(
    settings, monkeypatch, caplog, variable, value
):
    monkeypatch.setenv(variable, value)
    assert settings(CURRENT) == DEFAULT_CONFIG
    assert f"{variable} must be" in caplog.text


@pytest.mark.parametrize("text", ["show = ", "\x00"])
def test_broken_file_gives_the_defaults(settings, caplog, text):
    assert settings(text) == DEFAULT_CONFIG
    assert "Config error" in caplog.text
    assert "config_version" not in caplog.text


def test_user_agent_has_the_version():
    from glfm._version import __version__

    assert DEFAULT_CONFIG["http"]["user_agent"].startswith(
        f"GLFM/{__version__} "
    )


def test_no_program_has_a_user_agent_of_its_own():
    """The version in a second copy would become old."""
    import re
    from pathlib import Path

    source = Path(__file__).resolve().parent.parent / "src" / "glfm"
    found = [
        path.name for path in source.rglob("*.py")
        if re.search(r"[\"\']GLFM/", path.read_text("utf-8"), re.IGNORECASE)
    ]
    assert found == ["safe_http_common.py"]


def test_download_conf_is_complete():
    """The file can be edited in a browser, where no test is run."""
    from glfm.config import (
        DOWNLOAD_CONF,
        check_download_conf,
        read_download_conf,
    )
    from glfm.download import TIER_FILENAMES

    conf = read_download_conf(DOWNLOAD_CONF)
    assert conf == DEFAULT_CONFIG["download"]
    check_download_conf(conf, "download.conf")
    assert conf.keys() == TIER_FILENAMES.keys()
    for tier, dataset in conf.items():
        assert len(bytes.fromhex(dataset["sha256"])) == 32
        assert type(dataset["timeout"]) is int
        for url in (dataset["url"], *dataset["mirrors"].values()):
            assert url.startswith("https://")
            assert url.endswith("/" + TIER_FILENAMES[tier])
            assert "{" not in url
    assert isinstance(conf["consumer"]["size_kt"], float)
    assert isinstance(conf["research"]["size_mb"], float)


def test_release_is_added_to_every_address(tmp_path):
    from glfm.config import read_download_conf

    path = tmp_path / "download.conf"
    path.write_text(
        'release = "v9"\n[a]\nurl = "https://example.com/{release}/a"\n'
        '[a.mirrors]\nm = "https://example.org/{release}/a"\n'
        '[b]\nurl = "https://example.com/b"\n'
    )
    assert read_download_conf(path) == {
        "a": {
            "url": "https://example.com/v9/a",
            "mirrors": {"m": "https://example.org/v9/a"},
        },
        "b": {"url": "https://example.com/b", "mirrors": {}},
    }


@pytest.mark.parametrize("text", [
    None, "release = ", "[a]\nurl = 'x'\n", "release = 1\n[a]\nurl = 'x'\n",
    "release = 'v9'\na = 1\n", "release = 'v9'\n[a]\n",
])
def test_broken_download_conf_is_named_in_the_error(tmp_path, text):
    from glfm.config import read_download_conf
    from glfm.errors import ConfigError

    path = tmp_path / "download.conf"
    if text is not None:
        path.write_text(text)
    with pytest.raises(ConfigError, match="download.conf"):
        read_download_conf(path)
