# src/glfm/cli.py
#
# GLFM Project
# Copyright (c) 2026 Tuomas Lähteenmäki
#
# https://codeberg.org/lahtis/GLFM
# Licensed under the MIT License.
#
"""The `glfm` command, which runs the subcommands."""

import argparse
import importlib
import sys

from glfm._version import __version__

# Name -> (module, description). The main() of the module gets the arguments
# after the name. The module is imported only when it is run.
COMMANDS = {
    "show": ("glfm.show", "Show the data of a language"),
    "download": ("glfm.download", "Download a prebuilt dataset"),
    "pipeline": (
        "glfm.run_full_pipeline", "Build the datasets from the sources"
    ),
}


def _build_parser() -> argparse.ArgumentParser:
    """Build the parser for the help and the errors of the main command."""
    parser = argparse.ArgumentParser(
        prog="glfm",
        description="GLFM - Global Language Family Mapper",
        epilog="Show the options of a command: glfm COMMAND --help",
    )
    parser.add_argument(
        "--version", action="version", version=f"glfm {__version__}"
    )
    commands = parser.add_subparsers(
        title="commands", metavar="COMMAND", required=True
    )
    for name, (_module, description) in COMMANDS.items():
        commands.add_parser(name, help=description)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in COMMANDS:
        module = importlib.import_module(COMMANDS[args[0]][0])
        return module.main(args[1:], prog=f"glfm {args[0]}")

    parser = _build_parser()
    if not args:
        parser.print_help()
        return 0
    if args[0].startswith("-") and args[0] not in ("-h", "--help", "--version"):
        # Before the subcommands, glfm took the options of the pipeline.
        parser.error(
            f"give a command before {args[0]}: {', '.join(COMMANDS)} "
            f"(the pipeline is now `glfm pipeline`)"
        )
    parser.parse_args(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
