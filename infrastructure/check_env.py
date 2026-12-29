#!/usr/bin/env python3
"""Check configuration files without ever printing a value.

  check_env.py --lint FILE [FILE ...]      .env.example files: blank values, known marks
  check_env.py --check EXAMPLE REAL        a real env file has every key the example lists

Marks, written in the comment after a key:
  [required]  must have a value on the server
  [secret]    a password, token or key
  [per-env]   different on staging and production
"""

import re
import sys
from pathlib import Path

MARKS = {"required", "secret", "per-env"}
LINE = re.compile(r"^([A-Z][A-Z0-9_]*)=(.*)$")


def parse(path: str) -> tuple[dict[str, tuple[str, set[str]]], list[str]]:
    """Return {key: (value, marks)} and a list of problems."""
    keys: dict[str, tuple[str, set[str]]] = {}
    problems: list[str] = []
    for number, raw in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        match = LINE.match(line)
        if not match:
            problems.append(f"{path}:{number}: not in the form KEY=value")
            continue
        key, rest = match.groups()
        value, _, comment = (" " + rest).partition(" #")
        if key in keys:
            problems.append(f"{path}:{number}: {key} is listed twice")
        keys[key] = (value.strip().strip("\"'"), set(re.findall(r"\[([^\]]+)\]", comment)))
    return keys, problems


def lint(paths: list[str]) -> list[str]:
    problems: list[str] = []
    for path in paths:
        keys, found = parse(path)
        problems += found
        for key, (value, marks) in keys.items():
            if value:
                problems.append(f"{path}: {key} must be blank here. Put real values in .env")
            for mark in sorted(marks - MARKS):
                problems.append(f"{path}: {key} has an unknown mark [{mark}]")
    return problems


def check(example: str, real: str) -> list[str]:
    wanted, problems = parse(example)
    actual, found = parse(real)
    problems += found
    for key, (_, marks) in wanted.items():
        if key not in actual:
            problems.append(f"{real}: {key} is missing")
        elif "required" in marks and not actual[key][0]:
            problems.append(f"{real}: {key} is required but blank")
    return problems


def main(args: list[str]) -> int:
    if len(args) >= 2 and args[0] == "--lint":
        problems = lint(args[1:])
    elif len(args) == 3 and args[0] == "--check":
        problems = check(args[1], args[2])
    else:
        print(__doc__, file=sys.stderr)
        return 2
    for problem in problems:
        print(problem, file=sys.stderr)
    print("Config check failed" if problems else "Config check passed")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
