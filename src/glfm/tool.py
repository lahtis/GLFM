# src/glfm/tool.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""`glfm tool`, which runs one step of the pipeline or a helper program."""

import argparse
import importlib
import sys

from glfm.run_full_pipeline import available_steps

# Programs that are not steps of the pipeline: name -> (module, description)
HELPERS = {
    "wiktextract": (
        "glfm.tools.download_wiktextract", "Download the Wiktextract dump (~3 GB)"
    ),
    "cldr": (
        "glfm.loaders.load_cldr_likely_subtags", "Download the CLDR data"
    ),
    "languages": (
        "glfm.tools.all_language_tests",
        "Check the scripts and tags, and write a list of the languages",
    ),
    "quick-test": (
        "glfm.tools.run_full_pipeline_test",
        "Run the build step and some of the validators",
    ),
    "msgpack": (
        "glfm.tools.convert_to_msgpack",
        "Convert a dataset to MessagePack (requires the data extra)",
    ),
    "compress": (
        "glfm.tools.compress_stdlib",
        "Compare the sizes of gzipped JSON and gzipped Pickle",
    ),
    "extinct": (
        "glfm.logic.build_extinct_json",
        "Write a list of extinct, ancient and historical languages",
    ),
    "iso-data": (
        "glfm.tools.build_iso_data", "Write the codes of ISO 639-1, 639-2 and 639-3"
    ),
    "iso-sil": (
        "glfm.models.iso_639_3", "Write the codes of the file of SIL"
    ),
    "iso-loc": (
        "glfm.models.iso_639_2",
        "Write the codes of the file of the Library of Congress",
    ),
    "iso-parse": (
        "glfm.tools.parse_iso_files", "Read the files of ISO 639 that are given"
    ),
    "research": (
        "glfm.tools.research",
        "Print the data of one language (older than glfm show)",
    ),
}

STEPS = {
    key: (module, title)
    for key, title, module, _kind in available_steps(with_pos=True)
}
TOOLS = {**STEPS, **HELPERS}


def _build_parser(prog: str | None) -> argparse.ArgumentParser:
    width = max(map(len, TOOLS))
    lines = []
    for heading, tools in (
        ("Steps of the pipeline:", STEPS), ("Helper programs:", HELPERS),
    ):
        lines.append(heading)
        lines += [f"  {name:{width}}  {text}" for name, (_, text) in tools.items()]
        lines.append("")
    lines.append(f"Show the options of a program: {prog or 'glfm tool'} NAME --help")
    parser = argparse.ArgumentParser(
        prog=prog,
        description="Run one step of the pipeline or a helper program.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="\n".join(lines),
    )
    parser.add_argument(
        "name", metavar="NAME", choices=TOOLS, help="name of the program"
    )
    parser.add_argument(
        "options", metavar="OPTIONS", nargs="*", help="options of the program"
    )
    return parser


def main(argv: list[str] | None = None, prog: str | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if not args:
        _build_parser(prog).print_help()
        return 0
    if args[0] not in TOOLS:
        _build_parser(prog).parse_args(args)
        return 2
    module = importlib.import_module(TOOLS[args[0]][0])
    # The programs read their options and their name from sys.argv.
    old = sys.argv
    sys.argv = [f"{prog or 'glfm tool'} {args[0]}", *args[1:]]
    try:
        return int(module.main())
    finally:
        sys.argv = old


if __name__ == "__main__":
    raise SystemExit(main())
