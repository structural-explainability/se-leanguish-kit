import json
import os
from pathlib import Path
import shutil
import subprocess
import tomllib

import pytest

from se_leanguish_kit.jigsaw import export, puzzles, vocabulary

ROOT = Path("tests/jigsaw")
EXE = Path(".lake/build/bin") / ("leanguish.exe" if os.name == "nt" else "leanguish")
native = pytest.mark.skipif(
    not shutil.which("lean") or not EXE.exists(), reason="Requires lake build"
)


def test_names():
    sunny, zoo = map(vocabulary, puzzles(ROOT))
    assert sunny["sunnyDayPuzzle"] == "Sunny Day Puzzle"
    assert sunny["dogPiece"] == "The dog piece"
    assert zoo["zooTimePuzzle"] == "Zoo Time Puzzle"
    assert zoo["giraffePiece"] == "The giraffe piece"


def test_duplicate_refused():
    with pytest.raises(ValueError, match="Duplicate"):
        vocabulary({"id": "Puzzle", "pieces": [{"id": "a", "english": "a"}] * 2})


def test_state_refused():
    with pytest.raises(ValueError, match="four bits"):
        export(ROOT, "1112")


@native
def test_jigsaw():
    records = export(ROOT)["readings"]
    assert len(records) == 6
    universal, existential = records[:2]
    assert universal["english"].endswith(
        "For all pieces in the puzzle's collection of pieces, the following statement is True “The piece is in the correct position”"
    )
    assert existential["english"].endswith(
        "There exists (at least one) piece in the puzzle's collection of pieces for which the following statement is not True “The piece is in the correct position”"
    )
    with (ROOT / "src/se_explore_jigsaw/web/text.toml").open("rb") as source:
        parts = tomllib.load(source)["fp4"]["read_parts"]
    for puzzle, definition, example in zip(
        puzzles(ROOT), records[2::2], records[3::2], strict=True
    ):
        assert definition["english"].endswith(
            " and ".join(
                f"“{p['english']} is in the correct position”" for p in puzzle["pieces"]
            )
        )
        assert [b["english"] for b in definition["blocks"][:5]] == [
            s.format(name=definition["name"]) for s in parts[:5]
        ]
        assert sum(b["lean"] == "∧" for b in definition["blocks"]) == 3
        assert (
            example["english"]
            == f"“The {puzzle['name']} is complete” exactly when it is not the case that “At least one piece is out of the {puzzle['name']}”"
        )
    for record in records:
        assert all("--" not in b["lean"] for b in record["blocks"])


@native
def test_persistence(tmp_path):
    root = Path("tests/persistence")
    module = Path("SE/Persistence/Relation/Generated")
    (tmp_path / module.parent).mkdir(parents=True)
    subprocess.run(
        [
            "lean",
            "-R",
            root,
            "-o",
            tmp_path / module.with_suffix(".olean"),
            root / module.with_suffix(".lean"),
        ],
        check=True,
    )
    vocab = tmp_path / "v.json"
    vocab.write_text("{}")
    path = root / "SE/Persistence/Commitment/Consistency.lean"
    record = json.loads(
        subprocess.check_output(
            [EXE, path, "Consistent", vocab],
            env={**os.environ, "LEAN_PATH": str(tmp_path)},
        )
    )
    assert record["status"] == "draft"
    assert [b["role"] for b in record["blocks"] if b["lean"] == "→"] == [
        "function",
        "function",
        "symbol",
    ]
    for b in record["blocks"]:
        assert path.read_bytes()[b["startByte"] : b["endByte"]].decode() == b["lean"]


@native
@pytest.mark.parametrize(
    ("body", "message"),
    [
        ("True ∨ False", "Unsupported term"),
        ("1", "Lean rejected"),
        ("True", "No approved reading"),
    ],
)
def test_refusals(tmp_path, body, message):
    vocab = tmp_path / "v.json"
    vocab.write_text("{}")
    source = tmp_path / "Bad.lean"
    source.write_text(f"def Test : Prop := {body}", encoding="utf-8")
    result = subprocess.run(
        [EXE, source, "Test", vocab], check=False, capture_output=True
    )
    assert result.returncode and not result.stdout and message in result.stderr.decode()
