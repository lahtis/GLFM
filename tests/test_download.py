# tests/test_download.py
"""Tests for glfm.download."""

import gzip
import hashlib
import io
import json
from email.message import Message

import pytest

from glfm.config import CONFIG_VERSION, DEFAULT_CONFIG
from glfm.errors import OperationalError
from glfm.utils.safe_http_common import SafeHTTPError


@pytest.fixture(autouse=True)
def conf_servers(monkeypatch):
    """Turn off fetching download.conf, unless a test gives the answers.

    The list has the answers of Codeberg and its mirror.
    """
    from glfm import download

    answers = []
    fetch = download.fetch_download_conf

    def fake_fetch(config):
        if not answers:
            return None
        with monkeypatch.context() as patch:
            patch.setattr(
                download, "safe_urlopen", lambda _url, timeout: answers.pop(0)
            )
            return fetch(config)

    monkeypatch.setattr(download, "fetch_download_conf", fake_fetch)
    return answers


def test_download_rejects_unknown_tier():
    from glfm.download import download_data
    with pytest.raises(ValueError):
        download_data(tier="unknown")


def test_download_uses_safe_urlopen(monkeypatch, tmp_path):
    """Verify that safe_urlopen is used (not urllib directly)."""
    called = {}

    def fake_safe_urlopen(url, timeout):
        called["url"] = url
        called["timeout"] = timeout
        raise SafeHTTPError("stop", kind="transport")

    monkeypatch.setattr(
        "glfm.download.safe_urlopen", fake_safe_urlopen
    )
    # Isolate the test from an already-downloaded user cache.
    monkeypatch.setattr("glfm.paths.get_output_dir", lambda: tmp_path)
    with pytest.raises(OperationalError):
        from glfm.download import download_data
        download_data(tier="consumer")
    assert "url" in called


DATASET = gzip.compress(json.dumps({"fin": {"name": "Finnish"}}).encode())


class FakeResponse(io.BytesIO):
    def __init__(self, body, length=None):
        super().__init__(body)
        self.headers = Message()
        self.headers["Content-Length"] = str(
            len(body) if length is None else length
        )


# The tests have made-up data, so the sums of the real files do not fit it.
NO_SUM = (
    f"config_version = {CONFIG_VERSION}\n[download.consumer]\nsha256 = ''\n"
)


@pytest.fixture
def servers(monkeypatch, tmp_path):
    """Let each test give the answers of the main address and its mirror."""
    answers = []
    settings = tmp_path / "settings" / "config.toml"
    settings.parent.mkdir()
    settings.write_text(NO_SUM)
    monkeypatch.setenv("GLFM_CONFIG", str(settings))
    monkeypatch.delenv("GLFM_CONSUMER_SHA256", raising=False)
    monkeypatch.setattr("glfm.paths.get_output_dir", lambda: tmp_path)
    monkeypatch.setattr(
        "glfm.download.safe_urlopen", lambda _url, timeout: answers.pop(0)
    )
    return answers


BROKEN = {
    "error page": lambda: FakeResponse(b"<html>Sorry</html>"),
    "interrupted": lambda: FakeResponse(DATASET[:20], len(DATASET)),
    "cut file": lambda: FakeResponse(DATASET[:20]),
    "no languages": lambda: FakeResponse(gzip.compress(b"{}")),
    "not an object": lambda: FakeResponse(gzip.compress(b"[1]")),
    "empty": lambda: FakeResponse(b""),
}


@pytest.mark.parametrize("name", BROKEN)
def test_broken_download_does_not_replace_the_dataset(servers, tmp_path, name):
    from glfm.download import download_data

    saved = tmp_path / "languages_top20.json.gz"
    saved.write_bytes(DATASET)
    servers += [BROKEN[name](), BROKEN[name]()]
    with pytest.raises(OperationalError):
        download_data(force=True)
    assert servers == []
    assert saved.read_bytes() == DATASET
    assert not (tmp_path / ".downloaded_consumer").exists()


@pytest.mark.parametrize("name", BROKEN)
def test_mirror_is_used_after_a_broken_download(servers, tmp_path, name):
    from glfm.download import download_data

    servers += [BROKEN[name](), FakeResponse(DATASET)]
    download_data()
    assert (tmp_path / "languages_top20.json.gz").read_bytes() == DATASET


def test_download_warns_when_sha256_missing(servers, caplog):
    from glfm.download import download_data

    servers.append(FakeResponse(DATASET))
    download_data()
    assert "No SHA256 configured" in caplog.text


def test_download_verifies_sha256(servers, monkeypatch, tmp_path):
    from glfm.download import download_data

    monkeypatch.setenv("GLFM_CONSUMER_SHA256", "0" * 64)
    servers += [FakeResponse(DATASET), FakeResponse(DATASET)]
    with pytest.raises(OperationalError, match="SHA256 mismatch"):
        download_data()
    assert not (tmp_path / "languages_top20.json.gz").exists()

    digest = hashlib.sha256(DATASET).hexdigest()
    monkeypatch.setenv("GLFM_CONSUMER_SHA256", digest.upper())
    servers.append(FakeResponse(DATASET))
    download_data()
    assert (tmp_path / "languages_top20.json.gz").exists()


def test_marker_requires_file(servers, tmp_path):
    """If the marker exists but the file is missing, download again."""
    from glfm.download import download_data

    (tmp_path / ".downloaded_consumer").touch()
    servers.append(FakeResponse(DATASET))
    download_data()
    assert (tmp_path / "languages_top20.json.gz").read_bytes() == DATASET


OTHER = gzip.compress(json.dumps({"est": {"name": "Estonian"}}).encode())


@pytest.mark.parametrize("from_mirror", [False, True])
def test_new_address_is_downloaded(
    servers, monkeypatch, tmp_path, from_mirror
):
    from glfm.download import download_data

    saved = tmp_path / "languages_top20.json.gz"
    if from_mirror:
        servers.append(FakeResponse(b""))
    servers.append(FakeResponse(DATASET))
    download_data()
    # The same address again: the fixture would fail without an answer.
    download_data()

    monkeypatch.setenv("GLFM_CONSUMER_URL", "https://example.com/new.json.gz")
    servers.append(FakeResponse(OTHER))
    download_data()
    assert saved.read_bytes() == OTHER
    download_data()


def test_old_file_is_kept_if_the_new_address_fails(
    servers, monkeypatch, tmp_path
):
    from glfm.download import download_data

    saved = tmp_path / "languages_top20.json.gz"
    servers.append(FakeResponse(DATASET))
    download_data()
    monkeypatch.setenv("GLFM_CONSUMER_URL", "https://example.com/new.json.gz")
    servers += [FakeResponse(b""), FakeResponse(b"")]
    with pytest.raises(OperationalError):
        download_data()
    assert saved.read_bytes() == DATASET
    # The next run tries again.
    servers.append(FakeResponse(OTHER))
    download_data()
    assert saved.read_bytes() == OTHER


@pytest.mark.parametrize("marker", [None, "", "[]", "downloaded before"])
def test_own_dataset_is_replaced_only_with_force(
    servers, monkeypatch, tmp_path, caplog, marker
):
    from glfm.download import download_data

    saved = tmp_path / "languages_top20.json.gz"
    if marker == "downloaded before":
        servers.append(FakeResponse(DATASET))
        download_data()
    elif marker is not None:
        (tmp_path / ".downloaded_consumer").write_text(marker)
    saved.write_bytes(OTHER)  # As if the pipeline had built it.
    monkeypatch.setenv("GLFM_CONSUMER_URL", "https://example.com/new.json.gz")
    download_data()
    assert saved.read_bytes() == OTHER
    assert "--force" in caplog.text

    servers.append(FakeResponse(DATASET))
    download_data(force=True)
    assert saved.read_bytes() == DATASET


def test_own_dataset_that_is_the_published_one_is_up_to_date(
    servers, monkeypatch, tmp_path, caplog
):
    from glfm.download import download_data

    saved = tmp_path / "languages_top20.json.gz"
    saved.write_bytes(DATASET)  # Built here and then published.
    digest = hashlib.sha256(DATASET).hexdigest()
    monkeypatch.setenv("GLFM_CONSUMER_SHA256", digest.upper())
    with caplog.at_level("INFO"):
        download_data()
    assert "already here" in caplog.text
    assert "--force" not in caplog.text

    # The next published data replaces it without --force.
    monkeypatch.setenv("GLFM_CONSUMER_URL", "https://example.com/new.json.gz")
    monkeypatch.setenv(
        "GLFM_CONSUMER_SHA256", hashlib.sha256(OTHER).hexdigest()
    )
    servers.append(FakeResponse(OTHER))
    download_data()
    assert saved.read_bytes() == OTHER


def test_download_goes_to_the_configured_directory(monkeypatch, tmp_path):
    """The file is saved where the other programs read it."""
    from glfm import paths, show
    from glfm.download import download_data

    output = tmp_path / "my-datasets"
    settings = tmp_path / "settings" / "config.toml"
    settings.parent.mkdir()
    settings.write_text(NO_SUM)
    monkeypatch.setenv("GLFM_CONFIG", str(settings))
    monkeypatch.setenv("GLFM_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("GLFM_DATA_DIR", str(tmp_path / "data"))
    monkeypatch.setenv("GLFM_OUTPUT_DIR", str(output))
    # The directory does not depend on where the command is given.
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("GLFM_CONSUMER_SHA256", raising=False)
    monkeypatch.setattr(
        "glfm.download.safe_urlopen",
        lambda _url, timeout: FakeResponse(DATASET),
    )
    paths._get_cache_dir_cached.cache_clear()
    paths._get_data_dir_cached.cache_clear()
    try:
        assert download_data(tier="consumer") == output
        assert show.find_dataset("consumer").parent == output
    finally:
        paths._get_cache_dir_cached.cache_clear()
        paths._get_data_dir_cached.cache_clear()

    saved = output / "languages_top20.json.gz"
    assert saved.read_bytes() == DATASET
    assert not (tmp_path / "cache").exists()
    assert not (tmp_path / "data").exists()


@pytest.fixture
def here(servers, monkeypatch, tmp_path):
    """Give the command in a directory that is not that of the datasets."""
    directory = tmp_path / "here"
    directory.mkdir()
    monkeypatch.chdir(directory)
    return directory


NAME = "languages_top20.json.gz"


def _publish(monkeypatch, data, address="https://example.com/1.json.gz"):
    monkeypatch.setenv("GLFM_CONSUMER_URL", address)
    monkeypatch.setenv(
        "GLFM_CONSUMER_SHA256", hashlib.sha256(data).hexdigest()
    )


def test_command_downloads_to_the_current_directory(
    servers, monkeypatch, here, tmp_path, capsys
):
    from glfm.download import main

    _publish(monkeypatch, DATASET)
    servers.append(FakeResponse(DATASET))
    assert main([]) == 0
    assert [path.name for path in here.iterdir()] == [NAME]
    assert (here / NAME).read_bytes() == DATASET
    assert str(here / NAME) in capsys.readouterr().out
    assert not (tmp_path / NAME).exists()

    assert main([]) == 0  # Would fail if it downloaded the same file again.


def test_install_saves_the_data_for_show(
    servers, monkeypatch, here, tmp_path, capsys
):
    from glfm.download import main

    _publish(monkeypatch, DATASET)
    servers.append(FakeResponse(DATASET))
    assert main(["--install"]) == 0
    assert (tmp_path / NAME).read_bytes() == DATASET
    assert str(tmp_path / NAME) in capsys.readouterr().out
    assert list(here.iterdir()) == []


def test_own_dataset_does_not_prevent_the_download(
    servers, monkeypatch, here, tmp_path
):
    from glfm.download import main

    (tmp_path / NAME).write_bytes(OTHER)  # As if the pipeline had built it.
    _publish(monkeypatch, DATASET)
    servers.append(FakeResponse(DATASET))
    assert main([]) == 0
    assert (here / NAME).read_bytes() == DATASET
    assert (tmp_path / NAME).read_bytes() == OTHER

    servers.append(FakeResponse(DATASET))
    assert main(["--install", "--force"]) == 0
    assert (tmp_path / NAME).read_bytes() == DATASET


def test_newer_data_replaces_the_file_here(servers, monkeypatch, here):
    from glfm.download import main

    _publish(monkeypatch, DATASET)
    servers.append(FakeResponse(DATASET))
    assert main([]) == 0
    _publish(monkeypatch, OTHER, "https://example.com/2.json.gz")
    servers.append(FakeResponse(OTHER))
    assert main([]) == 0
    assert (here / NAME).read_bytes() == OTHER
    assert (here / f"{NAME}.old").read_bytes() == DATASET


def test_failed_download_keeps_the_file_in_the_current_directory(
    servers, monkeypatch, here
):
    from glfm.download import main

    (here / NAME).write_bytes(OTHER)
    _publish(monkeypatch, DATASET)
    servers += [FakeResponse(b""), FakeResponse(b"")]
    assert main([]) == 1
    assert [path.name for path in here.iterdir()] == [NAME]
    assert (here / NAME).read_bytes() == OTHER


def test_help_tells_the_sizes_in_the_settings(monkeypatch, tmp_path, capsys):
    from glfm import download

    config = tmp_path / "config.toml"
    config.write_text(
        "[download.consumer]\nsize_kt = 12.5\n"
        "[download.research]\nsize_mb = 67.5\n"
    )
    monkeypatch.setenv("GLFM_CONFIG", str(config))
    monkeypatch.setattr("sys.argv", ["glfm-download", "--help"])
    with pytest.raises(SystemExit):
        download.main()
    text = " ".join(capsys.readouterr().out.split())
    assert "consumer (12.5 kB) or research (67.5 MB)" in text


@pytest.mark.parametrize("tier", ["consumer", "research"])
def test_default_settings_check_the_published_file(
    servers, monkeypatch, tmp_path, tier
):
    """A usable file that is not the published one is not accepted."""
    from glfm.download import download_data

    sha256 = DEFAULT_CONFIG["download"][tier]["sha256"]
    assert len(bytes.fromhex(sha256)) == 32
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    servers += [FakeResponse(DATASET), FakeResponse(DATASET)]
    with pytest.raises(OperationalError, match="change sha256 too"):
        download_data(tier=tier)
    assert not list(tmp_path.glob("*.json.gz"))


@pytest.mark.parametrize("setting", [None, "my-program/1.0"])
def test_every_address_gets_the_user_agent_of_the_settings(
    servers, monkeypatch, setting
):
    from glfm.download import download_data

    requests = []

    def fake_urlopen(request, timeout):
        requests.append(request)
        return servers.pop(0)

    monkeypatch.setattr("glfm.download.safe_urlopen", fake_urlopen)
    monkeypatch.delenv("GLFM_USER_AGENT", raising=False)
    if setting:
        monkeypatch.setenv("GLFM_USER_AGENT", setting)
    servers += [FakeResponse(b""), FakeResponse(DATASET)]
    download_data()
    expected = setting or DEFAULT_CONFIG["http"]["user_agent"]
    assert [r.get_header("User-agent") for r in requests] == [expected] * 2


def _conf(data=DATASET, release="v9", sha256=None, url="https://example.com"):
    """Return a made-up download.conf with the sum of the data."""
    sha256 = hashlib.sha256(data).hexdigest() if sha256 is None else sha256
    text = f'release = "{release}"\n'
    for tier, size in (("consumer", "size_kt"), ("research", "size_mb")):
        text += (
            f'[{tier}]\nurl = "{url}/{{release}}/{tier}"\n'
            f'sha256 = "{sha256}"\n{size} = 1.5\ntimeout = 5\n'
        )
    return text.encode()


@pytest.fixture
def checked(servers, monkeypatch, tmp_path):
    """Use the sums of download.conf, and not the empty one of the tests."""
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    return servers


def test_newest_download_conf_is_used(checked, conf_servers, tmp_path):
    from glfm.download import download_data

    saved = tmp_path / "languages_top20.json.gz"
    for release, data in (("v9", DATASET), ("v10", OTHER)):
        conf_servers.append(FakeResponse(_conf(data, release)))
        checked.append(FakeResponse(data))
        download_data()
        assert saved.read_bytes() == data
        record = json.loads((tmp_path / ".downloaded_consumer").read_text())
        assert record["url"] == f"https://example.com/{release}/consumer"
    # The same release again: nothing is downloaded.
    conf_servers.append(FakeResponse(_conf(OTHER, "v10")))
    download_data()


def test_sum_of_the_newest_download_conf_is_checked(checked, conf_servers):
    from glfm.download import download_data

    conf_servers.append(FakeResponse(_conf(OTHER)))
    checked.append(FakeResponse(DATASET))
    with pytest.raises(OperationalError, match="SHA256 mismatch"):
        download_data()


BROKEN_CONF = {
    "error page": b"<html>Sorry</html>",
    "not text": b"\xff\xfe",
    "too large": b"#" * 101 * 1024,
    "no datasets": b'release = "v9"\n',
    "no sum": _conf(sha256=""),
    "wrong sum": _conf(sha256="x" * 64),
    "not https": _conf(url="http://example.com"),
}


@pytest.mark.parametrize("name", BROKEN_CONF)
def test_mirror_is_used_if_download_conf_is_broken(
    checked, conf_servers, tmp_path, name
):
    from glfm.download import download_data

    conf_servers += [FakeResponse(BROKEN_CONF[name]), FakeResponse(_conf())]
    checked.append(FakeResponse(DATASET))
    download_data()
    assert (tmp_path / "languages_top20.json.gz").read_bytes() == DATASET


def test_installed_download_conf_is_the_last_choice(
    servers, conf_servers, tmp_path, caplog
):
    from glfm.download import download_data

    conf_servers += [FakeResponse(b""), FakeResponse(b"")]
    servers.append(FakeResponse(DATASET))
    download_data()
    record = json.loads((tmp_path / ".downloaded_consumer").read_text())
    assert record["url"] == DEFAULT_CONFIG["download"]["consumer"]["url"]
    assert "Using those of this version" in caplog.text


def test_newer_data_is_not_replaced_if_download_conf_is_not_found(
    checked, conf_servers, tmp_path, caplog
):
    from glfm.download import download_data

    conf_servers.append(FakeResponse(_conf()))
    checked.append(FakeResponse(DATASET))
    download_data()
    conf_servers += [FakeResponse(b""), FakeResponse(b"")]
    download_data()  # Would fail if it downloaded something.
    assert (tmp_path / "languages_top20.json.gz").read_bytes() == DATASET
    assert "Could not check for new data" in caplog.text


def test_own_settings_replace_the_newest_download_conf(
    checked, conf_servers, monkeypatch, tmp_path
):
    from glfm.download import download_data

    url = "https://example.org/mine"
    monkeypatch.setenv("GLFM_CONSUMER_URL", url)
    conf_servers.append(FakeResponse(_conf()))
    checked.append(FakeResponse(DATASET))
    download_data()
    record = json.loads((tmp_path / ".downloaded_consumer").read_text())
    assert record["url"] == url


def test_empty_address_fetches_no_download_conf(
    servers, conf_servers, tmp_path
):
    from glfm.download import download_data

    settings = tmp_path / "settings" / "config.toml"
    settings.write_text(NO_SUM + '[download_conf]\nurl = ""\n')
    conf_servers.append(FakeResponse(_conf()))
    servers.append(FakeResponse(DATASET))
    download_data()
    assert len(conf_servers) == 1


def test_reports_of_the_package_are_written_next_to_it(servers, tmp_path):
    from glfm import packages
    from glfm.download import download_data

    package = packages.add_reports(DATASET, {".md": b"# Good", ".html": b"<p>"})
    servers += [FakeResponse(package), FakeResponse(DATASET)]
    download_data(force=True)
    report = tmp_path / "languages_top20_validation_report.md"
    assert report.read_bytes() == b"# Good"
    # The old report does not stay next to a dataset that has no reports.
    download_data(force=True)
    assert not report.exists()
