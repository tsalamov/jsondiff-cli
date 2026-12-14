"""Command line front end: jsondiff a.json b.json --ignore-keys ts."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import diff_documents, format_text, parse_ignore, summarise


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jsondiff",
        description="Compare two JSON documents and report structural differences.",
    )
    parser.add_argument("left", type=Path, help="baseline document")
    parser.add_argument("right", type=Path, help="document compared against the baseline")
    parser.add_argument(
        "--ignore-keys",
        action="append",
        default=[],
        metavar="KEY[,KEY]",
        help="skip these object keys at any depth (repeatable)",
    )
    parser.add_argument("--format", choices=("text", "json"), default="text")
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="suppress the report but keep the exit code",
    )
    return parser


def load(path: Path) -> object:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        left = load(args.left)
        right = load(args.right)
    except FileNotFoundError as exc:
        print(f"jsondiff: missing file: {exc.filename}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(
            f"jsondiff: invalid json at line {exc.lineno} column {exc.colno}",
            file=sys.stderr,
        )
        return 2

    changes = diff_documents(left, right, parse_ignore(args.ignore_keys))
    if not args.quiet:
        if args.format == "json":
            payload = {
                "summary": summarise(changes),
                "changes": [change.as_dict() for change in changes],
            }
            print(json.dumps(payload, indent=2, sort_keys=True))
        elif changes:
            print(format_text(changes))
        else:
            print("documents match")
    return 1 if changes else 0


if __name__ == "__main__":
    raise SystemExit(main())
