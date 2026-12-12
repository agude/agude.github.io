#!/usr/bin/env python3
# /// script
# requires-python = ">=3.10"
# ///
"""List the standalone scripts with descriptions and invocation examples.

`just blog --help` lists the commands that have moved into the blog package.
"""

import ast
import re
import sys
from pathlib import Path

SCRIPT_ROOT = Path(__file__).resolve().parent
SKIP_MARKER = "# not-a-script"
LOCKED_PYTHON = "uv run --locked --project _scripts python"

# ANSI escape codes.
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
RESET = "\033[0m"


def parse_docstring(source: str) -> tuple[str, str]:
    """Return (first_line, example_args) from a module docstring.

    Looks for a line matching ``Example: <args>`` in the docstring body.
    """
    try:
        docstring = ast.get_docstring(ast.parse(source))
    except SyntaxError:
        docstring = None

    if not docstring:
        return ("** missing docstring **", "")

    lines = docstring.split("\n")
    first_line = lines[0]

    example_args = ""
    for line in lines[1:]:
        match = re.match(r"\s*Example:\s*(.*)", line)
        if match:
            example_args = match.group(1).strip()
            break

    return (first_line, example_args)


def main() -> None:
    # Disable colors when stdout is not a terminal (e.g. piped to a file).
    if not sys.stdout.isatty():
        bold = dim = cyan = reset = ""
    else:
        bold, dim, cyan, reset = BOLD, DIM, CYAN, RESET

    print(f"{bold}Standalone scripts{reset} {dim}(run from the repo root){reset}")
    print(f"{dim}`just blog --help` lists the commands of the blog package.{reset}")

    subdirs = sorted(
        p.name
        for p in SCRIPT_ROOT.iterdir()
        if p.is_dir() and not p.name.startswith((".", "__")) and p.name != "tests"
    )

    first_group = True
    for subdir in subdirs:
        dirpath = SCRIPT_ROOT / subdir
        scripts: list[tuple[str, str, str]] = []
        for pyfile in sorted(dirpath.glob("*.py")):
            source = pyfile.read_text()
            if SKIP_MARKER in source.splitlines()[:10]:
                continue
            desc, example_args = parse_docstring(source)
            # A script with inline metadata runs in its own environment. The
            # others need the locked project, which has the blog package.
            runner = "uv run" if "# /// script" in source else LOCKED_PYTHON
            invocation = f"{runner} _scripts/{subdir}/{pyfile.name} {example_args}".rstrip()
            scripts.append((pyfile.name, desc, invocation))

        if not scripts:
            continue

        if not first_group:
            print()
        first_group = False
        print()
        print(f"{bold}{cyan}{subdir}{reset}")
        for i, (name, desc, invocation) in enumerate(scripts):
            if i > 0:
                print()
            print(f"  {bold}{name}{reset}  {desc}")
            print(f"  {dim}$ {invocation}{reset}")

    print()


if __name__ == "__main__":
    main()
