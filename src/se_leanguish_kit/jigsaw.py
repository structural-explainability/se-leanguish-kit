"""Compile selected Jigsaw readings with the native Lean reader."""

import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import tomllib

from se_leanguish_kit.readings import words

BASE = Path("SE/Explore/Jigsaw/FourPieces")


def puzzles(root: Path) -> list[dict]:
    """Read the explorer's vocabulary without changing its names."""
    with (root / "reference/four-pieces-puzzles.toml").open("rb") as source:
        return tomllib.load(source)["puzzle"]


def vocabulary(puzzle: dict) -> dict[str, str]:
    """Use the full puzzle and piece names supplied by the explorer."""
    key = puzzle["id"]
    value = key[0].lower() + key[1:]
    names = {piece["id"]: piece["english"] for piece in puzzle["pieces"]}
    if len(names) != len(puzzle["pieces"]):
        raise ValueError("Duplicate piece identifier")
    return {**names, value: puzzle["name"]}


def tables(names: dict[str, str]) -> dict[str, dict[str, str]]:
    """Combine the approved readings with the explorer's names for the Lean reader."""
    return {"symbols": words("symbols"), "words": words("jigsaw"), "names": names}


def export(root: Path, state: str = "1111") -> dict:
    """Build readings from trusted sources, keeping generated modules in a temporary folder."""
    if len(state) != 4 or set(state) - {"0", "1"}:
        raise ValueError("Expected four bits")
    if shutil.which("lean") is None:
        raise ValueError(
            "Lean is required to create readings, and it was not found. "
            "Install Lean from https://lean-lang.org/install/, "
            "open a new terminal, and run this command again."
        )
    # === LEAN TOOLCHAIN AND SOURCE ===
    source_dir = Path(__file__).resolve().parent / "lean"
    if not source_dir.is_dir():
        # WHY: Editable installs use the original sources at the repository root.
        source_dir = Path(__file__).resolve().parents[2]
    root = root.resolve()
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        env = {**os.environ, "LEAN_PATH": str(folder)}
        shutil.copyfile(source_dir / "lean-toolchain", folder / "lean-toolchain")
        (folder / BASE).mkdir(parents=True)

        def lean(*args: str | Path) -> bytes:
            result = subprocess.run(
                ["lean", *args], env=env, cwd=folder, capture_output=True, check=False
            )
            if result.returncode:
                message = (result.stderr + result.stdout).decode(errors="replace")
                raise ValueError(f"Lean failed ({result.returncode}). {message}")
            return result.stdout

        # === COMPILE THE READER AND JIGSAW IMPORTS ===
        lean(
            "-R",
            source_dir,
            "-o",
            folder / "SE/Leanguish.olean",
            source_dir / "SE/Leanguish.lean",
        )
        for stem in ("Domain", "Propositions"):
            path = BASE / stem
            lean(
                "-R",
                root,
                "-o",
                folder / path.with_suffix(".olean"),
                root / path.with_suffix(".lean"),
            )
        vocab = folder / "names.json"

        # === EXPORT AND VERIFY SOURCE CORRESPONDENCE ===
        def read(path: Path, name: str, names: dict[str, str]) -> dict:
            vocab.write_text(json.dumps(tables(names)), encoding="utf-8")
            record = json.loads(
                lean("--run", source_dir / "Main.lean", root / path, name, vocab)
            )
            source = (root / path).read_bytes()
            for block in record["blocks"]:
                if (
                    source[block["startByte"] : block["endByte"]].decode()
                    != block["lean"]
                ):
                    raise ValueError(f"Source mismatch in {name}")
            return {"source": path.as_posix(), **record}

        records = [
            read(BASE / "Propositions.lean", name, {})
            for name in ("IsComplete", "AtLeastOnePieceIsOut")
        ]
        for puzzle in puzzles(root):
            key = puzzle["id"]
            path = BASE / key / f"State{state}.lean"
            for name in (key + "IsComplete", "@equivalence"):
                records.append({"puzzle": key, **read(path, name, vocabulary(puzzle))})
        return {"schema": "se-leanguish-jigsaw-1", "state": state, "readings": records}
