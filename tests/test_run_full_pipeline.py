"""Tests for glfm.run_full_pipeline. Only made-up steps are run."""

import sys

import pytest

from glfm import run_full_pipeline as pipeline


def _run(monkeypatch, tmp_path, *args):
    """Run main() with made-up steps and return the keys of the steps run."""
    titles = {step[1]: step[0] for step in [*pipeline.STEPS, pipeline.POS_STEP]}
    ran = []

    def fake_run_step(title, _module, _timeout, _extra_args=None):
        ran.append(titles[title])
        return True

    monkeypatch.setattr(sys, "argv", ["glfm", *args])
    monkeypatch.setattr(pipeline, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "setup_logging", lambda log_dir: log_dir)
    monkeypatch.setattr(pipeline, "ensure_wiktextract_data", lambda: True)
    monkeypatch.setattr(pipeline, "run_step", fake_run_step)
    assert pipeline.main() == 0
    return ran


def test_pos_statistics_are_computed_before_the_build(monkeypatch, tmp_path):
    ran = _run(monkeypatch, tmp_path, "--with-pos")
    # The ISO modules are needed first, and build reads the statistics.
    assert ran.index("generate") < ran.index("pos_stats") < ran.index("build")
    assert ran.index("build") < ran.index("pos")


def test_pos_statistics_are_left_out_by_default(monkeypatch, tmp_path):
    ran = _run(monkeypatch, tmp_path)
    assert ran == [step[0] for step in pipeline.STEPS]


def test_wiktextract_dump_has_the_name_in_the_settings(monkeypatch, tmp_path):
    from glfm import paths
    from glfm.tools import build_pos_stats

    dump = tmp_path / "my-dump.jsonl.gz"
    dump.write_bytes(b"")
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    monkeypatch.setenv("GLFM_WIKTEXTTRACT_FILENAME", dump.name)
    monkeypatch.setattr(paths, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(build_pos_stats, "get_data_dir", lambda: tmp_path)

    def no_download(*_args):
        raise AssertionError("the dump exists")

    monkeypatch.setattr(pipeline, "run_step", no_download)
    assert pipeline.ensure_wiktextract_data()

    used = []
    monkeypatch.setattr(
        build_pos_stats, "build_pos_stats",
        lambda input_path, _output: used.append(input_path),
    )
    monkeypatch.setattr(sys, "argv", ["build_pos_stats"])
    assert build_pos_stats.main() == 0
    assert used == [dump]


@pytest.fixture
def made_up_step(tmp_path, monkeypatch):
    """Return a function that runs the given code as a step with a log."""
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    # setup_logging replaces these, and monkeypatch restores them.
    monkeypatch.setattr(sys, "stdout", sys.stdout)
    monkeypatch.setattr(sys, "stderr", sys.stderr)

    def run(code, timeout=30):
        (tmp_path / "made_up_step.py").write_text(code, encoding="utf-8")
        log_path = pipeline.setup_logging(tmp_path / "logs")
        ok = pipeline.run_step("Made-up step", "made_up_step", timeout)
        return ok, log_path.read_text(encoding="utf-8")

    return run


def test_log_has_the_output_and_the_errors_of_a_step(made_up_step, capsys):
    ok, text = made_up_step(
        "import sys\n"
        "print('first V\u00f5ro')\n"
        "print('second', file=sys.stderr)\n"
        "raise ValueError('the reason')\n"
    )
    assert not ok
    # The order is the same as in the step.
    parts = ["first V\u00f5ro", "second", "ValueError: the reason", "[FAILED]"]
    places = [text.index(part) for part in parts]
    assert places == sorted(places)
    # The terminal shows the same.
    assert "ValueError: the reason" in capsys.readouterr().out


def test_log_has_the_output_of_a_step_that_was_killed(made_up_step):
    ok, text = made_up_step(
        "import time\nprint('started')\ntime.sleep(60)\n", timeout=2
    )
    assert not ok
    assert text.index("started") < text.index("[TIMEOUT]")


def test_long_output_does_not_stop_the_step(made_up_step):
    ok, text = made_up_step("for i in range(50_000): print('line', i)\n")
    assert ok
    assert "line 49999\n" in text


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--only", "build", "comptue"], "comptue"),
        (["--skip", "comptue"], "comptue"),
        (["--only"], "--only"),
        (["--skip"], "--skip"),
        (["--only", "pos_stats"], "needs --with-pos"),
    ],
)
def test_wrong_step_names_run_nothing(monkeypatch, tmp_path, capsys, args, message):
    def no_step(*_args):
        raise AssertionError("a step was run")

    monkeypatch.setattr(pipeline, "get_data_dir", lambda: tmp_path)
    monkeypatch.setattr(pipeline, "setup_logging", lambda log_dir: log_dir)
    monkeypatch.setattr(pipeline, "run_step", no_step)
    with pytest.raises(SystemExit) as error:
        pipeline.main(args)
    assert error.value.code == 2
    assert message in capsys.readouterr().err


def test_right_step_names_are_used(monkeypatch, tmp_path):
    # The steps run in their own order.
    assert _run(monkeypatch, tmp_path, "--only", "compute", "build") == [
        "build", "compute"
    ]
    every = [step[0] for step in pipeline.STEPS]
    every.remove("compute")
    # pos_stats is not in the run without --with-pos, but it can be skipped.
    args = ["--skip", "compute", "pos_stats"]
    assert _run(monkeypatch, tmp_path, *args) == every


def test_quick_test_does_not_accept_wrong_step_names(monkeypatch, capsys):
    from glfm.tools import run_full_pipeline_test as quick_test

    def no_step(*_args):
        raise AssertionError("a step was run")

    monkeypatch.setattr(quick_test, "run_module", no_step)
    monkeypatch.setattr(sys, "argv", ["run_full_pipeline_test", "--skip", "biuld"])
    with pytest.raises(SystemExit) as error:
        quick_test.main()
    assert error.value.code == 2
    assert "biuld" in capsys.readouterr().err
