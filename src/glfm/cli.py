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
from email.message import Message
from importlib import metadata
from typing import cast

from glfm._version import __version__

# Name -> (module, description). The main() of the module gets the arguments
# after the name. The module is imported only when it is run.
COMMANDS = {
    "show": ("glfm.show", "Show the data of a language"),
    "download": ("glfm.download", "Download a prebuilt dataset"),
    "pipeline": (
        "glfm.run_full_pipeline", "Build the datasets from the sources"
    ),
    "tool": ("glfm.tool", "Run one step of the pipeline or a helper program"),
}


def about() -> str:
    """Return the facts about the program and the paths that it uses.

    The facts come from pyproject.toml through the metadata of the installed
    package. Without an installation, they are left out.
    """
    from glfm.config import get_config_path
    from glfm.paths import get_data_dir, get_output_dir

    lines = [f"GLFM - Global Language Family Mapper {__version__}"]
    rows = []
    try:
        # PackageMetadata does not tell about get() before Python 3.12.
        package = cast(Message, metadata.metadata("glfm"))
    except metadata.PackageNotFoundError:
        pass
    else:
        if summary := package.get("Summary"):
            lines.append(summary)
        rows += [
            ("Author", package.get("Author")),
            (
                "License",
                package.get("License-Expression") or package.get("License"),
            ),
        ]
        rows += [
            tuple(url.split(", ", 1))
            for url in package.get_all("Project-URL") or []
        ]
    config_path = get_config_path()
    missing = "" if config_path.exists() else " (not created, defaults in use)"
    rows += [
        ("Settings", f"{config_path}{missing}"),
        ("Data", str(get_data_dir())),
        ("Datasets", str(get_output_dir())),
    ]
    lines.append("")
    lines += [f"{label + ':':12}{value}" for label, value in rows if value]
    return "\n".join(lines)


def _build_parser() -> argparse.ArgumentParser:
    """Build the parser for the help and the errors of the main command."""
    parser = argparse.ArgumentParser(
        prog="glfm",
        description="GLFM - Global Language Family Mapper",
        epilog=(
            "Show the options of a command: glfm COMMAND --help. "
            "Read the manual page: man glfm"
        ),
    )
    parser.add_argument(
        "--version", action="version", version=f"glfm {__version__}"
    )
    parser.add_argument(
        "--about", action="store_true",
        help="show the author, license, links and paths, and exit",
    )
    parser.add_argument(
        "--research", metavar="LANGUAGE",
        help=(
            "show all data of a language in the research dataset, and exit; "
            "add --json to get the errors as JSON too"
        ),
    )
    commands = parser.add_subparsers(
        title="commands", metavar="COMMAND", required=True
    )
    for name, (_module, description) in COMMANDS.items():
        commands.add_parser(name, help=description)
    return parser


def _use_help_option(args: list[str]) -> list[str]:
    """Put --help after the command in all ways to ask for help.

    These are `help`, `help COMMAND`, `--help COMMAND` and `COMMAND help`.

    `show help` does not change, because `show` takes the name of a language.
    """
    if args and args[0] in ("help", "-h", "--help"):
        return [*args[1:], "--help"]
    if len(args) == 2 and args[1] == "help" and args[0] in COMMANDS:
        return args if args[0] == "show" else [args[0], "--help"]
    return args


def main(argv: list[str] | None = None) -> int:
    args = _use_help_option(sys.argv[1:] if argv is None else argv)
    if args and args[0] == "--research":
        from glfm import show

        return show.main(
            ["--tier", "research", *args[1:]],
            prog="glfm --research", all_data=True,
        )
    if args and args[0] in COMMANDS:
        module = importlib.import_module(COMMANDS[args[0]][0])
        return int(module.main(args[1:], prog=f"glfm {args[0]}"))

    parser = _build_parser()
    if not args:
        parser.print_help()
        return 0
    if args == ["--about"]:
        print(about())
        return 0
    if args[0].startswith("-") and args[0] not in (
        "-h", "--help", "--version", "--about"
    ):
        # Before the subcommands, glfm took the options of the pipeline.
        parser.error(
            f"give a command before {args[0]}: {', '.join(COMMANDS)} "
            f"(the pipeline is now `glfm pipeline`)"
        )
    parser.parse_args(args)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
