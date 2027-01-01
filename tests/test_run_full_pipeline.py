"""Tests for glfm.run_full_pipeline. Only made-up steps are run."""

import sys

import pytest

from glfm import run_full_pipeline as pipeline

NEEDED = pipeline.STEP_IMPORTS


@pytest.fixture(autouse=True)
def no_needed_packages(monkeypatch):
    """The steps are made up, so they do not need the data extra."""
    monkeypatch.setattr(pipeline, "STEP_IMPORTS", {})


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
    # The build step reads the scripts from the writing status.
    assert ran.index("generate") < ran.index("writing") < ran.index("build")
    # The relatives are read from the database, and validated after that.
    assert ran.index("build") < ran.index("related") < ran.index("files")
    # Only validated datasets are copied for the other programs.
    assert ran.index("report") < ran.index("output")
    # The files of these steps are merged, and the consumer dataset gets them.
    for step in ("writing", "formats", "related", "compute"):
        assert ran.index(step) < ran.index("merge") < ran.index("consumer")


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
        lambda input_path, _output, _workers: used.append(input_path),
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


def test_time_limit_is_not_shown_if_it_is_not_exceeded(made_up_step):
    ok, text = made_up_step("print('ready')\n")
    assert ok
    assert "timeout" not in text.lower()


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


@pytest.fixture
def made_up_run(monkeypatch, tmp_path):
    """Return a function that runs the pipeline and tells what it ran.

    The steps in `bad` fail, and the step in `cancel` is interrupted.
    """
    keys = {step[2]: step[0] for step in [*pipeline.STEPS, pipeline.POS_STEP]}

    def run(*args, bad=(), cancel=None, wiktextract=True):
        ran = {}

        def fake_run_step(_title, module, _timeout, extra_args=None):
            key = keys[module]
            ran[key] = extra_args
            if key == cancel:
                sys.exit(130)
            return key not in bad

        monkeypatch.setattr(pipeline, "get_data_dir", lambda: tmp_path)
        monkeypatch.setattr(pipeline, "setup_logging", lambda log_dir: log_dir)
        monkeypatch.setattr(
            pipeline, "ensure_wiktextract_data", lambda: wiktextract
        )
        monkeypatch.setattr(pipeline, "run_step", fake_run_step)
        try:
            code = pipeline.main(list(args))
        except SystemExit as e:
            code = e.code
        return code, ran

    return run


EVERY_STEP = [step[0] for step in pipeline.STEPS]


def test_continue_runs_the_failed_step_and_the_rest(
    made_up_run, tmp_path, capsys
):
    options = ["--matrix-chunk-size", "64", "--max-neighbors", "7"]
    code, ran = made_up_run(*options, bad=["compute"])
    at = EVERY_STEP.index("compute")
    assert code == 1
    assert list(ran) == EVERY_STEP[:at + 1]
    assert "glfm pipeline --continue" in capsys.readouterr().out

    # The options are kept, and it can fail again.
    code, ran = made_up_run("--continue", bad=["compute"])
    assert (code, list(ran)) == (1, ["compute"])
    assert ran["compute"] == options

    code, ran = made_up_run("--continue", "--matrix-chunk-size", "8")
    assert code == 0
    assert list(ran) == EVERY_STEP[at:]
    assert ran["compute"] == ["--matrix-chunk-size", "8", "--max-neighbors", "7"]

    # Nothing is left.
    assert list(tmp_path.iterdir()) == []
    assert made_up_run("--continue") == (1, {})
    assert "no interrupted run" in capsys.readouterr().out


def test_continue_after_an_interruption(made_up_run):
    code, ran = made_up_run("--only", "build", "compute", "bcp47", cancel="compute")
    assert (code, list(ran)) == (130, ["build", "compute"])
    code, ran = made_up_run("--continue")
    assert (code, list(ran)) == (0, ["compute", "bcp47"])


def test_continue_does_not_repeat_failed_steps_that_did_not_stop_the_run(
    made_up_run, capsys
):
    made_up_run(bad=["formats", "bcp47"], cancel="iso")
    capsys.readouterr()
    code, ran = made_up_run("--continue")
    assert list(ran) == EVERY_STEP[EVERY_STEP.index("iso"):]
    # The result tells about the whole run.
    assert code == 1
    assert "bcp47: failed" in capsys.readouterr().out


@pytest.mark.parametrize("wiktextract", [True, False])
def test_continue_keeps_the_pos_statistics(made_up_run, wiktextract):
    made_up_run("--with-pos", bad=["generate"])
    code, ran = made_up_run("--continue", wiktextract=wiktextract)
    assert code == 0
    assert ("pos_stats" in ran) == wiktextract
    assert "build" in ran


def test_new_run_starts_from_the_beginning(made_up_run, capsys):
    made_up_run(bad=["compute"])
    capsys.readouterr()
    code, ran = made_up_run()
    assert (code, list(ran)) == (0, EVERY_STEP)
    assert "stopped at compute" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args",
    [["--skip", "build"], ["--only", "build"], ["--with-pos"], ["--list"],
     ["--max-neighbors", "5"]],
)
def test_continue_does_not_accept_other_steps(made_up_run, capsys, args):
    made_up_run(bad=["compute"])
    assert made_up_run("--continue", *args) == (2, {})
    assert "--continue uses the steps" in capsys.readouterr().err
    # The run can still be continued.
    assert made_up_run("--continue")[0] == 0


@pytest.mark.parametrize(
    "text",
    ["{", "[]", "{}",
     '{"left": ["unknown"], "failed": [], "skipped": [], "options": {}}',
     '{"left": [["build"]], "failed": [], "skipped": [], "options": {}}',
     '{"left": ["build"], "failed": [], "skipped": [], "options": {"a": "b"}}'],
)
def test_continue_does_not_use_a_broken_file(made_up_run, tmp_path, text):
    (tmp_path / pipeline.STATE_FILENAME).write_text(text)
    assert made_up_run("--continue") == (1, {})


def test_run_goes_on_if_the_state_cannot_be_written(
    made_up_run, monkeypatch, capsys
):
    def fail(_path, _record):
        raise OSError("disk full")

    monkeypatch.setattr(pipeline, "write_record", fail)
    code, ran = made_up_run()
    assert (code, list(ran)) == (0, EVERY_STEP)
    assert "disk full" in capsys.readouterr().out


@pytest.fixture
def broken_package(monkeypatch, tmp_path):
    """Make compute need a package whose own requirement is missing."""
    (tmp_path / "glfm_made_up.py").write_text("import glfm_not_installed\n")
    monkeypatch.syspath_prepend(tmp_path)
    monkeypatch.setattr(
        pipeline, "STEP_IMPORTS", {"compute": ("json", "glfm_made_up")}
    )
    monkeypatch.setattr(pipeline, "get_data_dir", lambda: tmp_path)

    def no_step(*_args):
        raise AssertionError("no step may run")

    monkeypatch.setattr(pipeline, "run_step", no_step)
    monkeypatch.setattr(pipeline, "ensure_wiktextract_data", no_step)


def test_missing_packages_are_told_before_the_first_step(
    broken_package, tmp_path, capsys
):
    assert pipeline.main(["--with-pos"]) == 1
    text = capsys.readouterr().out
    assert "glfm_made_up: No module named 'glfm_not_installed'" in text
    assert "json" not in text
    assert sys.executable in text
    assert "--skip compute" in text
    assert not (tmp_path / pipeline.STATE_FILENAME).exists()


def test_missing_packages_keep_the_interrupted_run(
    broken_package, tmp_path, capsys
):
    state = tmp_path / pipeline.STATE_FILENAME
    state.write_text(
        '{"left": ["compute"], "failed": [], "skipped": [], "options": {}}'
    )
    old = state.read_text()
    assert pipeline.main(["--continue"]) == 1
    # --continue does not accept --skip, so it is not suggested.
    assert "--skip" not in capsys.readouterr().out
    assert pipeline.main([]) == 1
    assert state.read_text() == old


def test_packages_are_not_needed_without_the_step(
    broken_package, monkeypatch, tmp_path
):
    assert "compute" not in _run(monkeypatch, tmp_path, "--skip", "compute")


def test_only_known_steps_need_packages():
    assert NEEDED.keys() <= {step[0] for step in pipeline.STEPS}


@pytest.mark.parametrize("prog, command", [
    ("glfm pipeline", "glfm pipeline"),
    (None, "python3 -m glfm.run_full_pipeline"),
])
def test_help_has_the_steps_and_working_examples(capsys, prog, command):
    with pytest.raises(SystemExit) as error:
        pipeline.main(["--help"], prog=prog)
    assert error.value.code == 0
    lines = capsys.readouterr().out.splitlines()
    steps = pipeline.available_steps(with_pos=True)
    shown = [line.split() for line in lines if line.endswith("]")]
    found = [
        (words[0], words[-1]) for words in shown
        if words[-1] in pipeline.KIND_MARKERS.values()
    ]
    assert found == [
        (key, pipeline.KIND_MARKERS[kind]) for key, _, _, kind in steps
    ]
    for options, _meaning in pipeline.EXAMPLES:
        assert f"  {command} {options}".rstrip() in lines
