"""The old database is copied before a step replaces it."""

import gzip
import json

import pytest

import glfm.build_unified as builder
from glfm.backups import make_backup
from glfm.errors import OperationalError
from glfm.tools import compute_nearest_languages as compute

OLD = {"aaa": {"written": True, "nearest_languages": [{"lang": "bbb"}]}}
NEW = {"aaa": {"written": True, "nearest_languages": []}}


def _write(data_dir, data):
    text = json.dumps(data)
    (data_dir / "unified_languages.json").write_text(text)
    (data_dir / "unified_languages.json.gz").write_bytes(
        gzip.compress(text.encode())
    )


def _backups(data_dir):
    return sorted((data_dir / "backups").glob("*"))


@pytest.fixture
def data_dir(monkeypatch, tmp_path):
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.delenv("GLFM_BACKUPS_KEEP", raising=False)
    monkeypatch.setattr(builder, "get_data_dir", lambda: tmp_path)
    return tmp_path


def test_build_keeps_the_old_nearest_languages(data_dir):
    _write(data_dir, OLD)
    builder._save(NEW)

    plain, gzipped = _backups(data_dir)
    assert plain.name.endswith(".json")
    assert gzipped.name == plain.name + ".gz"
    assert json.loads(plain.read_text()) == OLD
    assert json.loads(gzip.decompress(gzipped.read_bytes())) == OLD
    saved = json.loads((data_dir / "unified_languages.json").read_text())
    assert saved == NEW


def test_build_keeps_a_downloaded_dataset(data_dir):
    # A download has only the gzipped file.
    _write(data_dir, OLD)
    (data_dir / "unified_languages.json").unlink()
    builder._save(NEW)
    (gzipped,) = _backups(data_dir)
    assert json.loads(gzip.decompress(gzipped.read_bytes())) == OLD


def test_first_build_makes_no_backup(data_dir):
    builder._save(NEW)
    assert _backups(data_dir) == []


def test_build_does_not_replace_data_that_it_cannot_copy(data_dir):
    _write(data_dir, OLD)
    (data_dir / "backups").write_text("not a directory")
    with pytest.raises(OperationalError, match="Could not back up"):
        builder._save(NEW)
    kept = json.loads((data_dir / "unified_languages.json").read_text())
    assert kept == OLD


@pytest.mark.parametrize(("data", "copies"), [(OLD, 2), (NEW, 0)])
def test_compute_copies_only_data_with_nearest_languages(
    data_dir, monkeypatch, data, copies
):
    _write(data_dir, data)
    monkeypatch.setattr(
        compute, "build_nearest_map",
        lambda _data, **_options: {"aaa": [{"lang": "ccc"}]},
    )
    path = data_dir / "unified_languages.json"
    compute.run(
        path, path,
        backup_dir=data_dir / "backups",
        checkpoint_path=data_dir / "checkpoint.json",
        do_backup=True, keep_backups=0, max_neighbors=1, distance_type="fam",
        decimals=(4, 6), checkpoint_interval=1, matrix_chunk_size=1,
    )
    assert len(_backups(data_dir)) == copies
    if copies:
        assert json.loads(_backups(data_dir)[0].read_text()) == OLD


def test_backup_of_missing_files_is_empty(tmp_path):
    assert make_backup(tmp_path / "x.json", tmp_path / "backups", 1) == []


OTHER_FILES = [
    "unified_languages.json",
    "unified_languages.my-copy.json",
    "other.20200101-000000.json",
]


def _old_backups(data_dir, days):
    directory = data_dir / "backups"
    directory.mkdir()
    for day in days:
        for suffix in (".json", ".json.gz"):
            name = f"unified_languages.2020010{day}-000000{suffix}"
            (directory / name).write_text("old")
    for name in OTHER_FILES:
        (directory / name).write_text("other")


@pytest.mark.parametrize(
    ("keep", "left"), [("2", [3]), ("1", []), ("0", [1, 2, 3])]
)
def test_build_keeps_only_the_newest_backups(
    data_dir, monkeypatch, keep, left
):
    monkeypatch.setenv("GLFM_BACKUPS_KEEP", keep)
    _write(data_dir, OLD)
    _old_backups(data_dir, [1, 2, 3])
    builder._save(NEW)

    names = {path.name for path in _backups(data_dir)}
    # Files that are not backups of the database are not touched.
    assert names.issuperset(OTHER_FILES)
    old = {name for name in names if name.startswith("unified_languages.2020")}
    assert old == {
        f"unified_languages.2020010{day}-000000{suffix}"
        for day in left for suffix in (".json", ".json.gz")
    }
    assert len(names - old - set(OTHER_FILES)) == 2


def test_build_goes_on_if_an_old_backup_cannot_be_removed(
    data_dir, monkeypatch, caplog
):
    def fail(_path):
        raise OSError("no permission")

    monkeypatch.setenv("GLFM_BACKUPS_KEEP", "1")
    _write(data_dir, OLD)
    _old_backups(data_dir, [1])
    monkeypatch.setattr("glfm.backups.Path.unlink", fail)
    builder._save(NEW)
    assert "Could not remove old backups" in caplog.text
    saved = json.loads((data_dir / "unified_languages.json").read_text())
    assert saved == NEW
