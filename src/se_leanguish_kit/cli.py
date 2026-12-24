"""Console entry point for SE Leanguish Kit."""

import argparse
import json
from pathlib import Path

from se_leanguish_kit._version import __version__
from se_leanguish_kit.jigsaw import export

__all__ = ["main"]


def main() -> None:
    """Show command help, report the package version, or export a reading bundle."""
    parser = argparse.ArgumentParser(
        prog="se-leanguish-kit",
        description=(
            "Generate English readings from trusted Lean sources in a Jigsaw checkout. "
            "Requires the Lean toolchain specified by the kit."
        ),
        allow_abbrev=False,
    )
    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__version__}"
    )
    parser.add_argument("root", nargs="?", type=Path, help="Path to se-explore-jigsaw")
    parser.add_argument("--state", default="1111", help="Four puzzle state bits")
    args = parser.parse_args()
    if args.root is None:
        parser.print_help()
        return
    if not args.root.is_dir():
        parser.error(f"Directory not found: {args.root}")
    try:
        print(json.dumps(export(args.root, args.state), ensure_ascii=True, indent=2))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
