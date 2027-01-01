"""Tests for glfm.run_full_pipeline. No step is run."""

import sys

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
    monkeypatch.setattr(pipeline, "ensure_wiktextract_data", lambda _root: True)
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
