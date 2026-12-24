import json
import os
from pathlib import Path
import shutil
import subprocess
import tomllib

import pytest

from se_leanguish_kit import readings
from se_leanguish_kit.jigsaw import export, puzzles, tables, vocabulary

ROOT = Path("tests/jigsaw")
EXE = Path(".lake/build/bin") / ("leanguish.exe" if os.name == "nt" else "leanguish")
# WHY: lake env supplies Lean's library path, so no PATH changes are needed.
LEANGUISH = ["lake", "env", str(EXE.resolve())]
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


@pytest.mark.parametrize("name", ["symbols", "jigsaw"])
def test_reading_tables(name):
    entries = readings.load(name)
    assert readings.words(name) == {e["id"]: e["english"] for e in entries}
    assert len(readings.words(name)) == len(entries)


@pytest.mark.parametrize(
    ("table", "message"),
    [
        ('[[reading]]\nid = "a"\nlean = "a"\n', "Missing english"),
        ('[[reading]]\nid = "a"\nlean = "a"\nenglish = "a"\n' * 2, "Duplicate"),
    ],
)
def test_bad_table_refused(tmp_path, monkeypatch, table, message):
    (tmp_path / "bad.toml").write_text(table, encoding="utf-8")
    monkeypatch.setattr(readings, "__file__", str(tmp_path / "__init__.py"))
    with pytest.raises(ValueError, match=message):
        readings.load("bad")


def test_state_refused():
    with pytest.raises(ValueError, match="four bits"):
        export(ROOT, "1112")


def test_lean_required(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(ValueError, match="Lean is required"):
        export(ROOT)


@native
def test_jigsaw():
    records = export(ROOT)["readings"]
    assert len(records) == 6
    universal, existential = records[:2]
    assert universal["english"].endswith(
        "For all pieces in the puzzle's collection of pieces, the piece is in the correct position"
    )
    assert existential["english"].endswith(
        "There exists (at least one) piece in the puzzle's collection of pieces that is not in the correct position"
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
            == f"“The {puzzle['name']} is complete” if and only if it is not the case that “At least one piece is out of the {puzzle['name']}”"
        )
    for record in records:
        assert all("--" not in b["lean"] for b in record["blocks"])
        # REQ: A reading does not claim truth. "True or False" explains Prop.
        for b in record["blocks"]:
            if b["lean"] != "Prop":
                assert not {"true", "false"} & set(b["english"].lower().split())


@native
def test_persistence(tmp_path):
    root = Path("tests/persistence")
    module = Path("SE/Persistence/Relation/Generated")
    (tmp_path / module.parent).mkdir(parents=True)
    # WHY: Lean looks for every SE module in the first SE folder it finds,
    #      so the reader and the Persistence module share one folder.
    shutil.copy(".lake/build/lib/lean/SE/Leanguish.olean", tmp_path / "SE")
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
            ["lean", "--run", "Main.lean", path, "Consistent", vocab],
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
    vocab.write_text(json.dumps(tables({})), encoding="utf-8")
    source = tmp_path / "Bad.lean"
    source.write_text(f"def Test : Prop := {body}", encoding="utf-8")
    result = subprocess.run(
        [*LEANGUISH, source, "Test", vocab], check=False, capture_output=True
    )
    assert result.returncode and not result.stdout and message in result.stderr.decode()


@native
def test_missing_reading_refused(tmp_path):
    vocab = tmp_path / "v.json"
    words = tables({})
    del words["symbols"]["def"]
    vocab.write_text(json.dumps(words), encoding="utf-8")
    source = tmp_path / "Good.lean"
    source.write_text("def Test : Prop := True", encoding="utf-8")
    result = subprocess.run(
        [*LEANGUISH, source, "Test", vocab], check=False, capture_output=True
    )
    assert result.returncode and not result.stdout
    assert "No approved reading for def" in result.stderr.decode()
