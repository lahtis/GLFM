import json
from pathlib import Path

import numpy as np
import pytest

from glfm.tools import compute_nearest_languages as compute


class FakeLang2Vec:
    vectors = {
        "aaa": [1, 0],
        "bbb": [0, 1],
        "ccc": [1, 1],
    }

    @classmethod
    def available_languages(cls):
        return list(cls.vectors)

    @classmethod
    def get_features(cls, codes, _distance_type):
        return {code: cls.vectors[code] for code in codes}


def _data():
    return {
        code: {"iso639_3": code, "written": True}
        for code in FakeLang2Vec.vectors
    }


def test_chunked_distance_computation_and_checkpoint_resume(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(compute, "_require_numpy", lambda: np)
    monkeypatch.setattr(compute, "_require_lang2vec", lambda: FakeLang2Vec)
    checkpoint = tmp_path / "nearest.checkpoint.json"

    result = compute.build_nearest_map(
        _data(),
        max_neighbors=2,
        distance_type="syntax_knn",
        decimals=(4, 6),
        checkpoint_interval=1,
        matrix_chunk_size=1,
        checkpoint_path=checkpoint,
    )

    assert result["aaa"][0]["lang"] == "ccc"
    assert result["aaa"][0]["distance"] == 0.5
    assert result["bbb"][0]["lang"] == "ccc"
    assert result["ccc"][0]["lang"] == "aaa"

    monkeypatch.setattr(
        compute,
        "_require_lang2vec",
        lambda: (_ for _ in ()).throw(AssertionError("recomputed")),
    )
    resumed = compute.build_nearest_map(
        _data(),
        max_neighbors=2,
        distance_type="syntax_knn",
        decimals=(4, 6),
        checkpoint_interval=1,
        matrix_chunk_size=1,
        checkpoint_path=checkpoint,
    )
    assert resumed == result


def test_distance_of_binary_features_is_the_share_that_differ() -> None:
    features = np.random.default_rng(0).integers(0, 2, (40, 103)).astype(float)
    rows = [0, 7, 39]
    expected = [
        [np.count_nonzero(features[row] != other) / 103 for other in features]
        for row in rows
    ]
    # Exactly equal, so that the order of the neighbors does not change.
    assert compute.distance_rows(features, rows).tolist() == expected


def test_distance_of_continuous_features() -> None:
    features = np.array([[0.5, -0.2], [0.5, -0.2], [0.1, 0.4]])
    distances = compute.distance_rows(features, [0])[0]
    assert distances[0] == pytest.approx(0)
    assert distances[1] == pytest.approx(0)
    assert distances[2] == pytest.approx((0.4 ** 2 + 0.6 ** 2) / 2)
    assert (distances >= 0).all()


def test_distance_uses_only_features_known_for_both() -> None:
    nan = np.nan
    features = np.array([[1, 0, nan], [1, 1, 1], [nan, nan, 1]], dtype=float)
    distances = compute.distance_rows(features, [0])[0]
    assert distances[1] == 0.5
    assert np.isnan(distances[2])


def test_languages_without_shared_features_are_not_neighbors(
    tmp_path: Path, monkeypatch
) -> None:
    class MissingValues(FakeLang2Vec):
        vectors = {
            "aaa": [1.0, 0.0, "--"],
            "bbb": [1.0, 0.5, 1.0],
            "ccc": ["--", "--", 1.0],
        }

    monkeypatch.setattr(compute, "_require_lang2vec", lambda: MissingValues)
    result = compute.build_nearest_map(
        _data(),
        max_neighbors=2,
        distance_type="syntax_average",
        decimals=(4, 6),
        checkpoint_interval=10,
        matrix_chunk_size=2,
        checkpoint_path=tmp_path / "checkpoint.json",
    )
    assert result["aaa"] == [
        {"lang": "bbb", "distance": 0.125, "distance_6": 0.125}
    ]
    assert [item["lang"] for item in result["ccc"]] == ["bbb"]


@pytest.mark.parametrize(("first", "second"), [(1, 2), (2, 1)])
def test_checkpoint_with_another_number_of_neighbors_is_not_used(
    tmp_path: Path, monkeypatch, first: int, second: int
) -> None:
    monkeypatch.setattr(compute, "_require_lang2vec", lambda: FakeLang2Vec)

    def build(max_neighbors: int) -> dict:
        return compute.build_nearest_map(
            _data(),
            max_neighbors=max_neighbors,
            distance_type="syntax_knn",
            decimals=(4, 6),
            checkpoint_interval=1,
            matrix_chunk_size=1,
            checkpoint_path=tmp_path / "checkpoint.json",
        )

    build(first)
    result = build(second)
    assert {len(neighbors) for neighbors in result.values()} == {second}


def _build(path: Path, data: dict, **changes) -> dict:
    options = {
        "max_neighbors": 2,
        "distance_type": "syntax_knn",
        "decimals": (4, 6),
        "checkpoint_interval": 1,
        "matrix_chunk_size": 1,
        "checkpoint_path": path / "checkpoint.json",
    }
    return compute.build_nearest_map(data, **{**options, **changes})


def _reordered() -> dict:
    return dict(reversed(_data().items()))


def _without(code: str) -> dict:
    return {key: item for key, item in _data().items() if key != code}


@pytest.mark.parametrize(
    ("first", "second"),
    [
        (_without("ccc"), _data()),
        (_data(), _without("ccc")),
        (_data(), _reordered()),
    ],
    ids=["added", "removed", "reordered"],
)
def test_checkpoint_of_other_languages_is_not_used(
    tmp_path: Path, monkeypatch, first: dict, second: dict
) -> None:
    monkeypatch.setattr(compute, "_require_lang2vec", lambda: FakeLang2Vec)
    _build(tmp_path, first)
    (tmp_path / "new").mkdir()
    result = _build(tmp_path, second)
    assert result == _build(tmp_path / "new", second)
    assert list(result) == list(second)


def test_checkpoint_with_other_decimals_is_not_used(
    tmp_path: Path, monkeypatch
) -> None:
    class Thirds(FakeLang2Vec):
        vectors = {"aaa": [1, 0, 0], "bbb": [0, 0, 0], "ccc": [1, 1, 1]}

    monkeypatch.setattr(compute, "_require_lang2vec", lambda: Thirds)
    _build(tmp_path, _data(), decimals=(4, 6))
    result = _build(tmp_path, _data(), decimals=(2, 3))
    assert result["aaa"][0] == {
        "lang": "bbb", "distance": 0.33, "distance_6": 0.333
    }


def test_interrupted_run_continues(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(compute, "_require_lang2vec", lambda: FakeLang2Vec)
    expected = _build(tmp_path, _data())
    path = tmp_path / "checkpoint.json"
    state = json.loads(path.read_text())
    state["completed"] = ["aaa"]
    state["results"] = {"aaa": [{"lang": "from the checkpoint"}]}
    path.write_text(json.dumps(state))

    result = _build(tmp_path, _data())
    assert result["aaa"] == [{"lang": "from the checkpoint"}]
    assert result["bbb"] == expected["bbb"]
    assert result["ccc"] == expected["ccc"]


@pytest.mark.parametrize("content", [b"{", b"[]", b"\xff"])
def test_broken_checkpoint_is_not_used(
    tmp_path: Path, monkeypatch, content: bytes
) -> None:
    monkeypatch.setattr(compute, "_require_lang2vec", lambda: FakeLang2Vec)
    (tmp_path / "checkpoint.json").write_bytes(content)
    assert set(_build(tmp_path, _data())) == {"aaa", "bbb", "ccc"}


def test_distance_fields_are_empty_without_distances() -> None:
    old = {
        "distance_source": "old", "distance_type": "fam",
        "distance_bases": ["old"], "distance_decimals": [1],
        "nearest_languages": [],
    }
    data = {
        "aaa": {**old, "written": True, "written_scripts": ["Latn"]},
        "bbb": {**old, "written": False, "written_scripts": []},
    }
    compute.attach_metadata(data, "syntax_knn", (4, 6))
    assert data["aaa"]["distance_type"] == "syntax_knn"
    assert data["aaa"]["distance_decimals"] == [4, 6]
    assert data["bbb"] == {
        "distance_source": "", "distance_type": "", "distance_bases": [],
        "nearest_languages": [], "written": False, "written_scripts": [],
    }
