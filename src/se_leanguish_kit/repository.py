"""Read the public Lean names that a repository lists in its reference tables."""

from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib
from typing import Any

from se_theory_reference_kit.declarations.config import TheoryReferenceConfig
from se_theory_reference_kit.lean.modules import lean_module_to_relative_path
from se_theory_reference_kit.reference.registry import (
    build_registry_from_config,
    section_entries,
)

from se_leanguish_kit.readings import load, parentheticals, words

__all__ = ["CONFIG", "definitions", "export", "listed", "records"]

CONFIG = Path("reference/theory-reference.toml")

# WHY: Each Lean process loads the repository's compiled modules into memory.
WORKERS = 4


def listed(root: Path) -> list[dict[str, str]]:
    """List every public Lean name, using the tables that the reference kit loads.

    A table that does not give `lean_kind` has an empty `kind`, and Lean supplies it.
    """
    with (root / CONFIG).open("rb") as source:
        config = TheoryReferenceConfig.from_toml(tomllib.load(source))
    registry = build_registry_from_config(root, config)
    return [
        {
            "name": entry["lean_symbol"],
            "source": lean_module_to_relative_path(entry["source_module"]).as_posix(),
            "description": entry.get("description", ""),
            "kind": entry.get("lean_kind", ""),
        }
        for artifact in registry.artifacts
        for section in artifact.data
        for entry in section_entries(artifact.data, section).values()
        if {"lean_symbol", "source_module"} <= set(entry)
    ]


def definitions(root: Path) -> list[dict[str, str]]:
    """List the definitions and theorems, and the names whose table gives no kind."""
    return [e for e in listed(root) if e["kind"] in ("def", "theorem", "")]


def run(command: Sequence[str | Path], folder: Path, env: dict[str, str]) -> str:
    """Run one command and return its output, or stop with its message."""
    result = subprocess.run(
        command, cwd=folder, env=env, capture_output=True, check=False
    )
    if result.returncode:
        message = (result.stderr + result.stdout).decode(errors="replace").strip()
        # WHY: Lean reports a missing file, and Lake reports a file that is not current.
        if "object file" in message or "needs to be rebuilt" in message:
            message = f"Run `lake build` in the repository first. {message}"
        raise ValueError(f"{command[0]} failed ({result.returncode}). {message}")
    return result.stdout.decode()


def lean_path(root: Path) -> str:
    """Ask Lake where the repository keeps its compiled modules."""
    for line in run(["lake", "env"], root, dict(os.environ)).splitlines():
        name, _, value = line.partition("=")
        if name == "LEAN_PATH":
            return value
    raise ValueError("Lake did not report LEAN_PATH")


def export(root: Path) -> dict[str, Any]:
    """Read the definitions and theorem statements. List the others with the reason."""
    entries = definitions(root)
    kept = [
        result
        for entry, record in zip(entries, records(root, entries), strict=True)
        if (result := checked(entry, record))
    ]
    return {
        "schema": "se-leanguish-repository-1",
        "vocabulary": vocabulary(kept),
        "readings": [r for r in kept if r["status"] == "reading"],
        "unread": [r for r in kept if r["status"] == "unread"],
    }


def records(root: Path, entries: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Ask Lean about each entry. The records have the same order as the entries."""
    if shutil.which("lake") is None:
        raise ValueError(
            "Lean is required to create readings, and it was not found. "
            "Install Lean from https://lean-lang.org/install/, "
            "open a new terminal, and run this command again."
        )
    root = root.resolve()
    kit = Path(__file__).resolve().parent / "lean"
    if not kit.is_dir():
        # WHY: Editable installs use the original sources at the repository root.
        kit = Path(__file__).resolve().parents[2]

    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        env = {**os.environ, "LEAN_PATH": f"{folder}{os.pathsep}{lean_path(root)}"}
        # WHY: Lean reads only modules compiled by its own version.
        shutil.copyfile(root / "lean-toolchain", folder / "lean-toolchain")

        # WHY: Lean looks for every SE module in the first SE folder it finds,
        #      so the reader has a name outside SE.
        shutil.copyfile(kit / "SE/Leanguish.lean", folder / "LeanguishReader.lean")
        main = (kit / "Main.lean").read_text(encoding="utf-8")
        # REQ: Write UTF-8 with LF line endings on every platform.
        (folder / "Main.lean").write_text(
            main.replace("import SE.Leanguish", "import LeanguishReader", 1),
            encoding="utf-8",
            newline="\n",
        )
        run(
            ["lean", "-o", "LeanguishReader.olean", "LeanguishReader.lean"], folder, env
        )
        tables = {
            "symbols": words("symbols"),
            "parentheticals": parentheticals("symbols"),
        }
        # REQ: Write UTF-8 with LF line endings on every platform.
        (folder / "words.json").write_text(
            json.dumps(tables), encoding="utf-8", newline="\n"
        )

        def read(item: tuple[int, str]) -> list[tuple[int, dict[str, Any]]]:
            index, path = item
            places = [i for i, e in enumerate(entries) if e["source"] == path]
            names = folder / f"names{index}.json"
            # REQ: Write UTF-8 with LF line endings on every platform.
            names.write_text(
                json.dumps([entries[i]["name"] for i in places]),
                encoding="utf-8",
                newline="\n",
            )
            # WHY: Lake knows which package has each imported module.
            #      Lean alone looks in only one folder for modules that share a first name.
            setup = folder / f"setup{index}.json"
            # REQ: Write UTF-8 with LF line endings on every platform.
            setup.write_text(
                run(["lake", "--no-build", "setup-file", path], root, dict(os.environ)),
                encoding="utf-8",
                newline="\n",
            )
            arguments = [root / path, names.name, "words.json", setup.name]
            found = json.loads(
                run(
                    ["lean", "--run", "Main.lean", "--definitions", *arguments],
                    folder,
                    env,
                )
            )
            check_source(root / path, found)
            return list(zip(places, found, strict=True))

        paths = list(dict.fromkeys(e["source"] for e in entries))
        with ThreadPoolExecutor(WORKERS) as pool:
            groups = list(pool.map(read, enumerate(paths)))
    return [record for _, record in sorted((r for g in groups for r in g), key=place)]


def place(item: tuple[int, dict[str, Any]]) -> int:
    """Give the place of a record among the entries."""
    return item[0]


def checked(entry: dict[str, str], record: dict[str, Any]) -> dict[str, Any] | None:
    """Join a table entry and its reading. Skip a name that is not a definition."""
    kind = entry["kind"]
    if record["status"] == "other":
        if not kind:
            return None
        reason = f"The table gives `{kind}`, and Lean does not"
        record = record | {"status": "unread", "reason": reason}
    # WHY: The export keeps its schema. The pages use the facts that are left out here.
    page_only = {"kind", "line", "names", "proof"}
    joined = entry | record
    return {k: v for k, v in joined.items() if k not in page_only}


def vocabulary(records: list[dict[str, Any]]) -> list[dict[str, str]]:
    """Explain each term that the readings use, once and in the table's order."""
    used = dict.fromkeys(
        (term["id"], term["type"]) for r in records for term in r.pop("terms", [])
    )
    return [
        {
            "id": entry["id"],
            "lean": fill(entry["lean"], subject),
            "english": fill(entry["english"], subject),
        }
        for entry in load("vocabulary")
        for name, subject in used
        if name == entry["id"]
    ]


def fill(text: str, subject: str) -> str:
    """Put the type from the Lean source into an explanation."""
    values = f"the natural numbers less than {subject}"
    if subject in ("2", "3", "4", "5"):
        names = [str(n) for n in range(int(subject))]
        values = f"{', '.join(names[:-1])} and {names[-1]}"
    return text.replace("{type}", subject).replace("{values}", values)


def check_source(path: Path, records: list[dict[str, Any]]) -> None:
    """Confirm that every block matches its bytes in the original file."""
    source = path.read_bytes()
    for record in records:
        for block in (b for p in record.get("parts", []) for b in p["blocks"]):
            if source[block["startByte"] : block["endByte"]].decode() != block["lean"]:
                raise ValueError(f"Source mismatch in {record['name']}")
