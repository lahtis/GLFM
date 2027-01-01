"""Tests for glfm.tools.build_pos_stats. The dumps are made up."""

import gzip
import json
import os
import signal
import subprocess
import sys
import textwrap
import time

import pytest

from glfm.errors import DataError, OperationalError
from glfm.tools import build_pos_stats as builder

LINES = [
    json.dumps({"lang_code": "fi", "pos": "noun", "word": "y\u00f6"}).encode(),
    json.dumps({"lang_code": " FI ", "pos": "noun"}).encode(),
    json.dumps({"lang_code": "fi", "pos": "verb"}).encode(),
    json.dumps({"lang_code": "sv", "pos": "noun"}).encode(),
    # These have no language or part of speech.
    json.dumps({"lang": "Finnish", "pos": "noun"}).encode(),
    json.dumps({"lang_code": "fi"}).encode(),
    json.dumps({"lang_code": "fi", "pos": ["noun"]}).encode(),
    # These are broken.
    b"{", b"", b"[1]", b'{"lang_code": "\xff"}',
]
ROUNDS = 50
EXPECTED = {
    "fi": {"noun": 2 * ROUNDS, "verb": ROUNDS}, "sv": {"noun": ROUNDS},
}


@pytest.fixture
def dump(monkeypatch, tmp_path):
    """A dump that is divided into many blocks."""
    monkeypatch.setenv("GLFM_CONFIG", str(tmp_path / "missing.toml"))
    read_blocks = builder._read_blocks
    monkeypatch.setattr(
        builder, "_read_blocks", lambda path, _size: read_blocks(path, 300)
    )
    path = tmp_path / "dump.jsonl.gz"
    path.write_bytes(gzip.compress(b"\n".join(LINES * ROUNDS)))
    return path


@pytest.mark.parametrize("workers", [1, 3])
def test_number_of_processes_does_not_change_the_result(
    dump, tmp_path, monkeypatch, caplog, workers
):
    monkeypatch.setattr(builder, "choose_workers", lambda wanted: wanted)
    output = tmp_path / "pos_stats.json"
    with caplog.at_level("INFO"):
        assert builder.build_pos_stats(dump, output, workers) == EXPECTED
    assert json.loads(output.read_text()) == EXPECTED
    assert "Processed 550 lines, 200 errors" in caplog.text
    assert "Used 200 / 550 lines" in caplog.text


@pytest.mark.parametrize("end", [b"", b"\n"])
@pytest.mark.parametrize("size", [1, 5, 300, 10**6])
def test_blocks_have_whole_lines(tmp_path, size, end):
    path = tmp_path / "dump.gz"
    data = b"\n".join(LINES) + end
    path.write_bytes(gzip.compress(data))
    blocks = list(builder._read_blocks(path, size))
    assert b"".join(blocks) == data
    assert all(block.endswith(b"\n") for block in blocks[:-1])


@pytest.mark.parametrize("workers", [1, 2])
@pytest.mark.parametrize("broken", ["cut", "not gzip", "changed"])
def test_broken_dump_keeps_the_old_file(
    dump, tmp_path, monkeypatch, workers, broken
):
    monkeypatch.setattr(builder, "choose_workers", lambda wanted: wanted)
    data = dump.read_bytes()
    dump.write_bytes({
        "cut": data[:-20],
        "not gzip": b"<html>",
        "changed": data[:40] + b"\xff" * 40 + data[80:],
    }[broken])
    output = tmp_path / "pos_stats.json"
    output.write_text("{}")
    with pytest.raises(DataError, match="Corrupt gzip"):
        builder.build_pos_stats(dump, output, workers)
    assert output.read_text() == "{}"


def _stop_suddenly(_block):
    os._exit(1)


def test_stopped_process_is_an_error(dump, tmp_path, monkeypatch):
    monkeypatch.setattr(builder, "choose_workers", lambda wanted: wanted)
    monkeypatch.setattr(builder, "_count_lines", _stop_suddenly)
    with pytest.raises(OperationalError, match="--workers"):
        builder.build_pos_stats(dump, tmp_path / "pos_stats.json", 2)


def test_processes_are_not_more_than_the_cores(monkeypatch):
    monkeypatch.setattr(
        os, "sched_getaffinity", lambda _pid: {0, 1, 2}, raising=False
    )
    assert [builder.choose_workers(n) for n in (0, 1, 2, 8)] == [3, 1, 2, 3]


def test_number_of_processes_comes_from_the_settings(
    dump, tmp_path, monkeypatch
):
    wanted = []
    monkeypatch.setattr(
        builder, "choose_workers", lambda number: wanted.append(number) or 1
    )
    monkeypatch.setenv("GLFM_POS_STATS_WORKERS", "5")
    builder.build_pos_stats(dump, tmp_path / "pos_stats.json")
    builder.build_pos_stats(dump, tmp_path / "pos_stats.json", 2)
    assert wanted == [5, 2]


@pytest.mark.skipif(
    not os.path.isdir("/proc/self"), reason="needs /proc to find the processes"
)
def test_workers_stop_if_the_main_process_is_killed(tmp_path):
    """The pipeline kills a step that it interrupts."""
    script = tmp_path / "run.py"
    script.write_text(textwrap.dedent("""
        import os, sys, time
        from glfm.tools import build_pos_stats as builder

        def blocks():
            yield b"{}"
            yield b"{}"
            yield b"{}"
            yield b"{}"
            time.sleep(60)

        if __name__ == "__main__":
            for _ in builder._count_blocks(blocks(), 2):
                print(os.getpid(), flush=True)
    """))
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(sys.path)}
    process = subprocess.Popen(
        [sys.executable, script], env=env, stdout=subprocess.PIPE, text=True
    )

    def workers():
        found = []
        for name in filter(str.isdigit, os.listdir("/proc")):
            try:
                with open(f"/proc/{name}/cmdline", "rb") as f:
                    command = f.read()
            except OSError:
                continue
            if str(script).encode() in command:
                found.append(int(name))
        return found

    try:
        assert process.stdout.readline()
        assert len(workers()) >= 3
        process.kill()
        process.wait()
        end = time.monotonic() + 10
        while workers() and time.monotonic() < end:
            time.sleep(0.05)
        assert workers() == []
    finally:
        process.kill()
        process.stdout.close()
        for pid in workers():
            os.kill(pid, signal.SIGKILL)
