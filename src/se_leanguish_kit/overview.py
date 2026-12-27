"""Read the optional introduction and starting points for a repository's pages.

`reference/leanguish.toml` holds only what no other file states: an introduction,
and which listed names to read first. Dependencies come from the Lake file and
the repository manifest, and descriptions come from the reference tables.
"""

from collections.abc import Collection, Mapping
from difflib import get_close_matches
from pathlib import Path
import tomllib
from typing import Any

__all__ = ["CONFIG", "GUIDE", "SCAFFOLD", "dependencies", "read", "scaffold", "title"]

CONFIG = Path("reference/leanguish.toml")
SCHEMA = "se-leanguish"
GUIDE = "https://structural-explainability.github.io/se-leanguish-kit/en/introduction/"

SCAFFOLD = '''# ============================================================
# reference/leanguish.toml
# ============================================================
# Introduction and starting points for the Leanguish pages.
#
# WHY: Say what motivates this repository and which names to read first.
# REQ: Names MUST be full Lean names that the reference tables list.
# OBS: Descriptions, readings, and dependencies come from their own sources.
#      Do not repeat them here.
# OBS: This file is optional, and so is each entry.

schema = "se-leanguish"
schema_version = "0.1.0"

# === Introduction ===

[overview]
# Plain text. A blank line starts a new paragraph.
introduction = """
"""

# === Reading Order ===

[reading]
# A few names to read first, in order.
start = []

# Other names that deserve emphasis.
highlight = []
'''


def title(repository: str) -> str:
    """Make a display title from a repository name."""
    return (
        repository.removeprefix("se-").removeprefix("theory-").replace("-", " ").title()
    )


def dependencies(
    lakefile: Mapping[str, Any], manifest: Mapping[str, Any], organization: str
) -> dict[str, list[str]]:
    """Separate what Lean depends on from what only the manifest declares.

    `lean` has the packages of the same organization that the Lake file requires.
    `declared` has the other semantic dependencies in the repository manifest.
    """
    lean = [
        package["name"]
        for package in lakefile.get("require", [])
        # WHY: Libraries from other organizations are not part of the theory.
        if f"/{organization}/" in package.get("git", "")
        or package.get("scope") == organization
    ]
    depends = manifest.get("depends", {})
    declared = [
        entry["repository"]
        for group in ("required", "optional")
        for entry in depends.get(group, [])
        if entry.get("kind") == "semantic" and entry["repository"] not in lean
    ]
    return {"lean": lean, "declared": declared}


def read(root: Path, organization: str, names: Collection[str]) -> dict[str, Any]:
    """Collect what the first page shows above the list of files."""
    config = load(root / CONFIG)
    introduction, start, highlight = checked(config, names)
    found = dependencies(
        load(root / "lakefile.toml"), load(root / "SE_MANIFEST.toml"), organization
    )
    return {
        "guide": GUIDE,
        "introduction": [
            " ".join(p.split()) for p in introduction.split("\n\n") if p.strip()
        ],
        "start": start,
        "highlight": highlight,
        "buildsOn": [link(name, organization) for name in found["lean"]],
        "related": [link(name, organization) for name in found["declared"]],
    }


def load(path: Path) -> dict[str, Any]:
    """Read a TOML file. A file that does not exist is empty."""
    if not path.is_file():
        return {}
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        raise ValueError(f"{path}: {exc}") from exc


def link(repository: str, organization: str) -> dict[str, str]:
    """Give the title and the Leanguish address of another repository."""
    return {
        "title": title(repository),
        "url": f"https://{organization}.github.io/{repository}/leanguish/",
    }


def checked(
    config: Mapping[str, Any], names: Collection[str]
) -> tuple[str, list[str], list[str]]:
    """Return the introduction and the chosen names, or report every problem."""
    if not config:
        return "", [], []
    problems = []
    if config.get("schema") != SCHEMA:
        problems.append(f'`schema` must be "{SCHEMA}"')
    known = {
        "": {"schema", "schema_version", "overview", "reading"},
        "overview": {"introduction"},
        "reading": {"start", "highlight"},
    }
    tables = {key: config.get(key, {}) for key in ("overview", "reading")}
    for place, table in {"": config, **tables}.items():
        if not isinstance(table, Mapping):
            problems.append(f"`{place}` must be a table")
            tables[place] = {}
            continue
        # WHY: A misspelled key would otherwise be ignored without a message.
        problems += [
            f"`{f'{place}.{key}'.lstrip('.')}` is not a known entry"
            for key in table
            if key not in known[place]
        ]
    introduction = tables["overview"].get("introduction", "")
    if not isinstance(introduction, str):
        problems.append("`overview.introduction` must be text")
    chosen: dict[str, list[str]] = {}
    for key in ("start", "highlight"):
        value = tables["reading"].get(key, [])
        if not isinstance(value, list) or not all(isinstance(n, str) for n in value):
            problems.append(f"`reading.{key}` must be a list of names")
            value = []
        chosen[key] = value
    every = [*chosen["start"], *chosen["highlight"]]
    problems += [
        f"`{name}` is listed more than once"
        for name in dict.fromkeys(every)
        if every.count(name) > 1
    ]
    problems += [unknown(n, names) for n in dict.fromkeys(every) if n not in names]
    if problems:
        raise ValueError("\n".join([f"{CONFIG.as_posix()}:", *problems]))
    return introduction.strip(), chosen["start"], chosen["highlight"]


def unknown(name: str, names: Collection[str]) -> str:
    """Report a name that the reference tables do not list, with likely replacements."""
    last = name.rpartition(".")[2]
    moved = [n for n in names if n.rpartition(".")[2] == last]
    close = moved or get_close_matches(name, names, n=2, cutoff=0.8)
    hint = f" Did you mean {' or '.join(f'`{n}`' for n in close)}?" if close else ""
    return f"`{name}` is not in the reference tables.{hint}"


def scaffold(root: Path) -> tuple[Path, bool]:
    """Create the configuration file. Never change one that exists."""
    path = root / CONFIG
    try:
        # REQ: Write UTF-8 with LF line endings on every platform.
        with path.open("x", encoding="utf-8", newline="\n") as file:
            file.write(SCAFFOLD)
    except FileExistsError:
        return path, False
    return path, True
