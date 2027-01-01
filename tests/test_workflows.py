"""The SLSA workflow is opt-in."""

from pathlib import Path

import pytest

WORKFLOW = (
    Path(__file__).resolve().parent.parent
    / ".github/workflows/generator-generic-ossf-slsa3-publish.yml"
)


def test_slsa_workflow_runs_only_when_asked():
    if not WORKFLOW.exists():
        pytest.skip("the workflows are not in the source distribution")
    text = WORKFLOW.read_text("utf-8")
    build = text.partition("\n  build:\n")[2].partition("\n  provenance:\n")[0]
    assert build.startswith(
        "    if: github.event_name == 'workflow_dispatch' "
        "|| vars.SLSA_PROVENANCE == 'true'\n"
    )
    # The other jobs are skipped with the build.
    assert "\n  provenance:\n    needs: [build]\n" in text
    assert "\n  upload:\n    needs: [build, provenance]\n" in text
