"""Console entry point for SE Leanguish Kit."""

import argparse
import json
from pathlib import Path
import sys

from se_theory_reference_kit.base.errors import ReferenceKitError

from se_leanguish_kit import jigsaw, repository
from se_leanguish_kit._version import __version__

__all__ = ["main"]


def main() -> None:
    """Show command help, report the package version, or export a reading bundle."""
    parser = argparse.ArgumentParser(
        prog="se-leanguish-kit",
        description=(
            "Generate English readings from trusted Lean sources in a repository. "
            "Requires Lean and a repository with reference tables."
        ),
        allow_abbrev=False,
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument("root", nargs="?", type=Path, help="Path to the repository")
    parser.add_argument(
        "--state",
        default="1111",
        help="Four puzzle state bits (se-explore-jigsaw only)",
    )
    args = parser.parse_args()
    if args.root is None:
        parser.print_help()
        return
    if not args.root.is_dir():
        parser.error(f"Directory not found: {args.root}")
    try:
        if (args.root / repository.CONFIG).is_file():
            result = repository.export(args.root)
            read, unread = len(result["readings"]), len(result["unread"])
            # WHY: Standard output holds only the JSON.
            print(f"Read {read} of {read + unread} definitions.", file=sys.stderr)
        else:
            result = jigsaw.export(args.root, args.state)
        print(json.dumps(result, ensure_ascii=True, indent=2))
    except (OSError, ReferenceKitError, ValueError) as exc:
        parser.error(str(exc))
