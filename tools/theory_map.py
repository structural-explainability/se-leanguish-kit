"""Draw the theory map in the shared introduction from the repositories themselves.

WHY: The map has one home, `docs/en/introduction.md`. Each arrow comes from a
     `lakefile.toml`, and each line marked “related” from an `SE_MANIFEST.toml`,
     so nobody maintains the map by hand.

Check the page against the main branches on GitHub, or against local folders:

    uv run python tools/theory_map.py
    uv run python tools/theory_map.py --from ../../se-theory

Add `--write` to update the page.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import sys
import tomllib
from typing import Any
from urllib.request import urlopen

from se_leanguish_kit.overview import dependencies, link, title

ORGANIZATION = "structural-explainability"
PAGE = Path("docs/en/introduction.md")
BEGIN = "<!-- BEGIN GENERATED THEORY MAP: tools/theory_map.py -->"
END = "<!-- END GENERATED THEORY MAP -->"
FILES = ("lakefile.toml", "SE_MANIFEST.toml")

# The twelve theories, in the order of the table.
THEORIES = [
    f"se-theory-{name}"
    for name in (
        "individuation",
        "coreference",
        "transformation",
        "persistence",
        "transformation-persistence",
        "identity-regimes",
        "operational-identity",
        "interpretive-kernel",
        "neutral-substrate",
        "common-ground",
        "structural-explainability",
        "structural-assurability",
    )
]


def fetch(repository: str, folder: Path | None) -> list[dict[str, Any]]:
    """Read the two files that state what a repository depends on."""
    found = []
    for name in FILES:
        if folder:
            text = (folder / repository / name).read_text(encoding="utf-8")
        else:
            url = f"https://raw.githubusercontent.com/{ORGANIZATION}/{repository}/main/{name}"
            with urlopen(url, timeout=30) as response:
                text = response.read().decode()
        found.append(tomllib.loads(text))
    return found


def draw(found: dict[str, dict[str, list[str]]]) -> str:
    """Write the diagram and the table of links."""
    ids = {name: name.removeprefix("se-theory-").replace("-", "_") for name in found}
    lines = [BEGIN, "", "```mermaid", "flowchart TB"]
    lines += [f'    {ids[name]}["{title(name)}"]' for name in found]
    # WHY: Dotted lines can be drawn solid where lines cross, so a word marks them.
    for kind, arrow in (("lean", "-->"), ("declared", "-. related .-")):
        lines += [
            f"    {ids[source]} {arrow} {ids[name]}"
            for name, sources in found.items()
            for source in sources[kind]
        ]
    lines += [
        "```",
        "",
        "| Theory | Builds on | Also related |",
        "| --- | --- | --- |",
    ]
    for name, sources in found.items():
        item = link(name, ORGANIZATION)
        cells = [
            ", ".join(title(s) for s in sources[kind]) or "None"
            for kind in ("lean", "declared")
        ]
        lines.append(f"| [{item['title']}]({item['url']}) | {' | '.join(cells)} |")
    return "\n".join([*lines, "", END])


def replaced(page: str, block: str) -> str:
    """Put the generated block between its markers."""
    before, _, rest = page.partition(BEGIN)
    _, end, after = rest.partition(END)
    if not end:
        raise ValueError(f"{PAGE} needs both theory map markers")
    return before + block + after


def without_table_spacing(page: str) -> str:
    """Remove the spacing that lines up table columns.

    WHY: An editor may align the columns when it saves the page. The map is
         still right, so the check must not fail.
    """
    lines = page.split("\n")
    for index, line in enumerate(lines):
        if line.startswith("|"):
            line = re.sub(r" *\| *", "|", line)
            lines[index] = re.sub(r"-{3,}", "---", line)
    return "\n".join(lines)


def main() -> int:
    """Check the page, or update it with `--write`."""
    parser = argparse.ArgumentParser(description="Check or update the theory map.")
    parser.add_argument("--from", dest="folder", type=Path, metavar="FOLDER")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    with ThreadPoolExecutor() as pool:
        files = pool.map(lambda name: fetch(name, args.folder), THEORIES)
    found = {
        name: dependencies(lakefile, manifest, ORGANIZATION)
        for name, (lakefile, manifest) in zip(THEORIES, files, strict=True)
    }
    missing = {s for f in found.values() for k in f.values() for s in k} - set(THEORIES)
    if missing:
        print(f"Not in the list of theories: {', '.join(sorted(missing))}")
        return 1
    page = PAGE.read_text(encoding="utf-8")
    current = replaced(page, draw(found))
    if without_table_spacing(current) == without_table_spacing(page):
        print("The theory map matches the repositories.")
        return 0
    if args.write:
        # REQ: Write UTF-8 with LF line endings on every platform.
        PAGE.write_text(current, encoding="utf-8", newline="\n")
        print(f"Updated {PAGE}.")
        return 0
    print("The theory map is out of date. Run tools/theory_map.py with --write.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
