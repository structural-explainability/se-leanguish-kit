"""Check the introduction, starting points, and dependencies for the first page."""

from pathlib import Path
import runpy
import sys
import tomllib

import pytest

from se_leanguish_kit import cli, overview

NAMES = ["Town.Fair", "Town.Home.Shares", "Town.same"]

LAKEFILE = """
[[require]]
name = "mathlib-mini"
git = "https://github.com/mathlib-mini/mathlib-mini.git"

[[require]]
name = "se-theory-village-green"
git = "https://github.com/example/se-theory-village-green"
"""

MANIFEST = """
[depends]
required = [
  { repository = "se-theory-village-green", kind = "semantic" },
  { repository = "se-theory-road", kind = "semantic" },
  { repository = "se-manifest-schema", kind = "schema" },
]
optional = [{ repository = "se-theory-river", kind = "semantic" }]
"""


def write(root: Path, name: str, text: str) -> None:
    """Write one file of a small repository."""
    path = root / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def config(root: Path, body: str) -> None:
    """Write the configuration file."""
    write(root, "reference/leanguish.toml", f'schema = "se-leanguish"\n{body}')


def test_everything_is_optional(tmp_path):
    found = overview.read(tmp_path, "example", NAMES)
    assert found.pop("guide") == overview.GUIDE
    assert not any(found.values())


def test_introduction_and_names(tmp_path):
    config(
        tmp_path,
        '[overview]\nintroduction = """\nOne\nline.\n\nTwo.\n"""\n'
        '[reading]\nstart = ["Town.same", "Town.Fair"]\nhighlight = ["Town.Home.Shares"]\n',
    )
    found = overview.read(tmp_path, "example", NAMES)
    assert found["introduction"] == ["One line.", "Two."]
    assert found["start"] == ["Town.same", "Town.Fair"]
    assert found["highlight"] == ["Town.Home.Shares"]


def test_dependencies_come_from_their_own_files(tmp_path):
    write(tmp_path, "lakefile.toml", LAKEFILE)
    write(tmp_path, "SE_MANIFEST.toml", MANIFEST)
    found = overview.read(tmp_path, "example", NAMES)
    assert found["buildsOn"] == [
        {
            "title": "Village Green",
            "url": "https://example.github.io/se-theory-village-green/leanguish/",
        }
    ]
    assert [item["title"] for item in found["related"]] == ["Road", "River"]


@pytest.mark.parametrize(
    ("body", "message"),
    [
        ('[reading]\nstart = ["Town.Shares"]', "Did you mean `Town.Home.Shares`"),
        ('[reading]\nstart = ["Town.Fairr"]', "Did you mean `Town.Fair`"),
        ('[reading]\nhighlight = ["Elsewhere"]', "`Elsewhere` is not in the reference"),
        (
            '[reading]\nstart = ["Town.Fair"]\nhighlight = ["Town.Fair"]',
            "more than once",
        ),
        ('[reading]\nstart = "Town.Fair"', "must be a list of names"),
        ('[reading]\nbegin = ["Town.Fair"]', "`reading.begin` is not a known entry"),
        ("[overview]\nintroduction = 3", "must be text"),
        ('intro = "Hello."', "`intro` is not a known entry"),
        ('reading = "Town.Fair"', "`reading` must be a table"),
        ("[reading", "leanguish.toml"),
    ],
)
def test_problems_are_reported(tmp_path, body, message):
    config(tmp_path, body)
    with pytest.raises(ValueError, match=message):
        overview.read(tmp_path, "example", NAMES)


def test_every_problem_is_reported_at_once(tmp_path):
    config(tmp_path, '[reading]\nstart = ["One", "Two"]')
    with pytest.raises(ValueError, match="(?s)`One`.*`Two`"):
        overview.read(tmp_path, "example", NAMES)


def test_scaffold_never_overwrites(tmp_path, monkeypatch, capsys):
    (tmp_path / "reference").mkdir()
    monkeypatch.setattr(sys, "argv", ["kit", str(tmp_path), "--scaffold"])
    cli.main()
    path = tmp_path / overview.CONFIG
    assert "Created" in capsys.readouterr().out
    assert overview.read(tmp_path, "example", NAMES)["introduction"] == []
    path.write_text("mine", encoding="utf-8", newline="\n")
    cli.main()
    assert "Kept the existing" in capsys.readouterr().out
    assert path.read_text(encoding="utf-8") == "mine"


def test_theory_map_separates_lean_from_declared():
    tool = runpy.run_path("tools/theory_map.py")
    found = {
        "se-theory-town": overview.dependencies(
            tomllib.loads(LAKEFILE), tomllib.loads(MANIFEST), "example"
        )
    }
    found |= {
        f"se-theory-{name}": {"lean": [], "declared": []}
        for name in ("village-green", "road", "river")
    }
    block = tool["draw"](found)
    assert "    village_green --> town\n" in block
    assert "    road -. related .- town\n" in block
    assert "manifest" not in block
    page = f"Before\n{tool['BEGIN']}\nold\n{tool['END']}\nAfter\n"
    assert tool["replaced"](page, block) == f"Before\n{block}\nAfter\n"
    with pytest.raises(ValueError, match="markers"):
        tool["replaced"]("No markers", block)


def test_theory_map_check_ignores_table_spacing():
    tool = runpy.run_path("tools/theory_map.py")
    plain = tool["without_table_spacing"]
    compact = "| Theory | Builds on |\n| --- | --- |\n| Town | Road |"
    aligned = "| Theory | Builds on |\n| ------ | --------- |\n| Town   | Road      |"
    assert plain(aligned) == plain(compact)
    assert plain(aligned.replace("Road ", "River")) != plain(compact)
    # Spacing outside a table still counts.
    assert plain("    a --> b") != plain("a --> b")
