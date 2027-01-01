# tests/test_config.py

def test_load_config_returns_deepcopy():
    from glfm.config import load_config, DEFAULT_CONFIG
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
    from glfm.config import load_config, CONFIG_VERSION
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
    assert tomllib.loads(path.read_text("utf-8")) == defaults
