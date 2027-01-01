# src/glfm/loaders/load_writing_status.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""Load the scripts of the written languages from writing_status.json."""

import json
import logging

from glfm.logic.decide_default_script import _is_valid_script
from glfm.paths import get_data_dir
from glfm.show import WRITING_FILENAME

log = logging.getLogger(__name__)


def load_writing_status() -> dict[str, list[str]]:
    """Return the scripts of each written language, the main script first.

    Only languages with the status `written` and a known main script are in
    the result. The file is optional: without it, the result is empty.
    """
    path = get_data_dir() / WRITING_FILENAME
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        result = {}
        for code, item in data.items():
            main = item["main_script"]
            if item["writing_status"] == "written" and _is_valid_script(main):
                others = [s for s in item["scripts_in_use"] if s != main]
                result[code] = [main, *others]
    except FileNotFoundError:
        problem = "it does not exist"
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as e:
        problem = f"{type(e).__name__}: {e}"
    else:
        log.info("Loaded the scripts of %d written languages", len(result))
        return result
    log.warning(
        "Missing scripts are not filled in, because %s cannot be used: %s. "
        "Build it with: python3 -m glfm.tools.build_writing_status",
        path, problem,
    )
    return {}
