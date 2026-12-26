"""Approved English readings, kept as TOML tables."""

from pathlib import Path
import tomllib

__all__ = ["load", "parentheticals", "words"]


def load(name: str) -> list[dict[str, str]]:
    """Return the entries of one table, refusing incomplete or repeated ones."""
    with (Path(__file__).parent / f"{name}.toml").open("rb") as source:
        entries = tomllib.load(source)["reading"]
    seen: set[str] = set()
    for entry in entries:
        for field in ("id", "lean", "english"):
            if not entry.get(field):
                raise ValueError(f"Missing {field} in {name}.toml: {entry}")
        if not entry["english"].endswith(entry.get("parenthetical", "")):
            raise ValueError(
                f"Parenthetical is not in the reading in {name}.toml: {entry}"
            )
        if entry["id"] in seen:
            raise ValueError(f"Duplicate reading {entry['id']} in {name}.toml")
        seen.add(entry["id"])
    return entries


def words(name: str) -> dict[str, str]:
    """Map each reading identifier to its English words."""
    return {entry["id"]: entry["english"] for entry in load(name)}


def parentheticals(name: str) -> dict[str, str]:
    """Map a reading identifier to its explanatory parenthetical, if it has one."""
    return {
        entry["id"]: entry["parenthetical"]
        for entry in load(name)
        if "parenthetical" in entry
    }
