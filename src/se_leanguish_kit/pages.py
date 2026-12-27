"""Write one page for each Lean file, for reading a repository from any of its names.

Each page keeps its sources apart: the original Lean, the description from the
reference tables, and the Leanguish reading. The pages work without a server.
"""

from collections import Counter
import html
from importlib.resources import files
import json
from pathlib import Path
import tomllib
from typing import Any

from se_leanguish_kit import overview
from se_leanguish_kit.repository import CONFIG, listed, records

__all__ = ["build", "write"]

ASSETS = ("pages.css", "pages.js")

PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<link rel="stylesheet" href="{root}pages.css">
</head>
<body>
<main id="page" data-source="{source}" data-root="{root}">
<noscript>These pages need JavaScript.</noscript>
</main>
<footer>
<a href="https://github.com/structural-explainability/se-leanguish-kit">SE Leanguish Kit</a>
<a href="https://github.com/structural-explainability">Structural Explainability</a>
</footer>
<script src="{root}entries.js"></script>
<script src="{root}pages.js"></script>
</body>
</html>
"""


def build(root: Path) -> dict[str, Any]:
    """Collect everything that the pages show, in the order of the Lean files."""
    # WHY: A name can be listed in two tables. The first entry is kept.
    entries = list({e["name"]: e for e in reversed(listed(root))}.values())[::-1]
    names = {e["name"] for e in entries}
    prefix = shared_prefix(sorted(names))
    with (root / CONFIG).open("rb") as source:
        repository = tomllib.load(source)["repository"]
    # WHY: Report a wrong name in the configuration before the slower Lean step.
    about = overview.read(root, repository.get("organization", ""), names)
    items = [
        item(entry, record, names, prefix)
        for entry, record in zip(entries, records(root, entries), strict=True)
    ]
    items.sort(key=lambda i: (i["source"], i["line"], i["name"]))
    return {
        "repository": repository["name"],
        "overview": about,
        "entries": {i.pop("name"): i for i in items},
    }


def shared_prefix(names: list[str]) -> str:
    """Find the namespaces that every name begins with, so that pages can omit them."""
    if not names:
        return ""
    shared = []
    # WHY: The last part is the name itself, which is always shown.
    for parts in zip(*(n.split(".")[:-1] for n in names), strict=False):
        if len(set(parts)) > 1:
            break
        shared.append(parts[0])
    return "".join(f"{part}." for part in shared)


def item(
    entry: dict[str, str], record: dict[str, Any], names: set[str], prefix: str
) -> dict[str, Any]:
    """Join a table entry and what Lean reported, for one name."""
    parts = record.get("parts", [])
    # WHY: These two parts say what each name is. The others say what is stated or defined.
    about = [
        p["english"] for p in parts if p["part"] in ("parameter", "result type")
    ] + [*record.get("implicit", []), *record.get("workedOut", [])]
    main = [
        p["english"] for p in parts if p["part"] in ("name", "definition", "statement")
    ]
    return {
        "name": entry["name"],
        "short": entry["name"].removeprefix(prefix),
        "source": entry["source"],
        "line": record.get("line", 0),
        "kind": record.get("kind") or entry["kind"],
        "description": entry["description"],
        "reading": " ".join(main),
        "about": list(dict.fromkeys(about)),
        "reason": record.get("reason", ""),
        "lean": record["lean"],
        "proof": record.get("proof", ""),
        "links": links(record.get("names", []), names - {entry["name"]}),
    }


def links(pairs: list[list[str]], names: set[str]) -> dict[str, str]:
    """Keep the written names that Lean resolved to exactly one listed name."""
    found = {(written, full) for written, full in pairs}
    count = Counter(written for written, _ in found)
    return {w: f for w, f in sorted(found) if f in names and count[w] == 1}


def write(root: Path, folder: Path) -> tuple[int, int]:
    """Write the pages. Return how many names have a reading, and how many are listed."""
    data = build(root)
    entries = data["entries"].values()
    folder.mkdir(parents=True, exist_ok=True)
    assets = files("se_leanguish_kit") / "web"
    texts = {name: (assets / name).read_text(encoding="utf-8") for name in ASSETS}
    texts["entries.js"] = (
        f"const LEANGUISH = {json.dumps(data, ensure_ascii=False, indent=1)};\n"
    )
    texts["index.html"] = page(data["repository"], "", "")
    for source in dict.fromkeys(e["source"] for e in entries):
        path = Path(source)
        title = f"{path.stem} · {data['repository']}"
        depth = "../" * len(path.parent.parts)
        texts[path.with_suffix(".html").as_posix()] = page(title, source, depth)
    for name, text in texts.items():
        target = folder / name
        target.parent.mkdir(parents=True, exist_ok=True)
        # REQ: Write UTF-8 with LF line endings on every platform.
        target.write_text(text, encoding="utf-8", newline="\n")
    return sum(bool(e["reading"]) for e in entries), len(entries)


def page(title: str, source: str, root: str) -> str:
    """Fill the page that every Lean file shares."""
    return PAGE.format(title=html.escape(title), source=html.escape(source), root=root)
