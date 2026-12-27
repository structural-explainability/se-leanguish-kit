"""Check the general reading rules on a small repository about people and pets."""

import json
from pathlib import Path
import shutil
import subprocess

import pytest

from se_leanguish_kit import pages
from se_leanguish_kit.readings import words
from se_leanguish_kit.repository import definitions, export, fill

native = pytest.mark.skipif(not shutil.which("lake"), reason="Requires Lean")

LEAN = """universe u

namespace Town

variable {Person Pet : Type}

inductive Linked (r : Person → Person → Prop) : Person → Person → Prop where
  | one {a b : Person} : r a b → Linked r a b

-- Comments are not part of a reading.
def Fair (likes : Person → Person → Prop) : Prop :=
  ∀ a b, likes a b → ¬ Linked likes b a -- A comment after the last word.

/-- A documentation comment. -/
def Cares (feeds walks : Person → Pet → Prop) (a : Person) : Prop :=
  ∃ pet, feeds a pet ∧ walks a pet

def Swap (likes : Person → Person → Prop) : Person → Person → Prop :=
  fun a b => likes b a ∨ a = b

def Chain (likes : Person → Person → Prop) (a b : Person) : Prop :=
  Swap likes a b

def Trio (a b c : Person) (test : (Person → Prop) → Prop) : Prop :=
  (a ≠ b ∧ b ≠ c) ∨ test (Eq a)

def Steps (p q r : Prop) : Prop := p → q → r

abbrev Short (likes : Person → Person → Prop) (a b : Person) : Prop := likes a b ∧ likes b a

abbrev Pets := List Nat

def Mutual (likes : Person → Person → Prop) : Prop :=
  ∀ {a b : Person}, likes a b → likes b a

def Everyone (likes : Person → Person → Prop) : Prop :=
  ∀ (a : Person) {b : Person}, likes a b

def Never : Person → Person → Prop := fun _ _ => False

-- The values being related can be functions or relations.
inductive Matches : (Person → Pet) → (Person → Pet) → Prop where
  | same (f : Person → Pet) : Matches f f

inductive Within (r s : Person → Person → Prop) : Prop where
  | all : (∀ a b, r a b → s a b) → Within r s

inductive Near {A : Type} (step : A → A → Prop) : A → A → Prop where
  | one {a b : A} : step a b → Near step a b

def Rel (A : Type) := A → A → Prop

inductive Through (p : Person → Prop) (r : Rel Person) (a : Person) : Prop where
  | one : p a → r a a → Through p r a

inductive Picked (a : Person) (p : Person → Prop) : Prop where
  | one : p a → Picked a p

def Functions (f g : Person → Pet) : Prop := Matches f g

def Relations (r s : Person → Person → Prop) : Prop := Within r s

def Generic (step : (Person → Pet) → (Person → Pet) → Prop) (f g : Person → Pet) : Prop :=
  Near step f g

def AllFunctions (step : (Person → Pet) → (Person → Pet) → Prop) (f g : Person → Pet) :
    Prop :=
  Generic step f g

def Mixed (rel : (Person → Pet) → Person → Prop) (f : Person → Pet) (a : Person) : Prop :=
  rel f a

def Hidden (p : Person → Prop) (r : Rel Person) (a : Person) : Prop := Through p r a

def ValueFirst (a : Person) (p : Person → Prop) : Prop := Picked a p

structure Building where
  size : Nat

structure Home (A : Type) extends Building where
  near : A → A → Prop
  owner : A

variable {A : Type}

def Home.Shares (home : Home A) (likes : A → A → Prop) (a b : A) : Prop :=
  home.near a b ∧ likes a b

-- The home is the second input.
def Home.Crowded (limit : Nat) (home : Home A) (a : A) : Prop :=
  home.near a a ∧ home.size = limit

def Home.Guest (_home : Home A) : Type := A

structure Sized (S : Type u) where
  base : S

inductive Home.Quiet (home : Home A) : Prop where
  | one : home.size = 1 → home.Quiet

structure Street where
  home : Home Nat

def Second (home : Home Person) (a : Person) : Prop := home.Crowded 3 a

def Friendly (home : Home Person) (likes : Person → Person → Prop) (a b : Person) : Prop :=
  home.Shares likes a b

-- The value has the same name as its type.
def SameName (Home : Home Person) (a : Person) : Prop := Home.near a a

def FullName (home : Home Person) : Prop := Home.near home home.owner home.owner

def Inner (home : Home Person) (likes : Person → Person → Prop) : Prop :=
  Linked home.near home.owner home.owner ∧ Within (home.Shares likes) likes

def NotDefined (home : Home Person) : Prop := home.Quiet

-- An implicit parameter can come between explicit ones, and it is not written in a use.
def Between (r : Person → Person → Prop) {a b : Person} (c : Person) : Prop := r a c ∧ r c b

def Reach {T : Type} (r : T → T → Prop) (a : T) : Prop := Near r a a

def Sorted {S : Type u} {below : S → S → Prop} (a b : S) : Prop := below a b

def Settled {home : Home Person} (a : home.Guest) : Prop := home.near a home.owner

def Based {S : Type u} (item : Sized.{u} S) : Prop := item.base = item.base

def Strict ⦃a : Person⦄ (b : Person) : Prop := a = b

section
variable {place : Home Nat}
def Around (n : Nat) : Prop := place.near n place.owner
end

def TwoDots (street : Street) : Prop := street.home.size = 1

section
variable [DecidableEq Person]
def Unnamed (a : Person) : Prop := if a = a then True else False
end

def Unclear (p q r : Prop) : Prop := p ∧ q ∨ r

def Dotted (pair : Person × Person) : Prop := pair.fst = pair.snd

def age : Nat := 4

theorem same (a : Person) : a = a := rfl

structure Proof (likes : Person → Person → Prop) where
  fair : Fair likes

theorem fairMeans (likes : Person → Person → Prop) :
    Fair likes ↔ ∀ a b, likes a b → ¬ Linked likes b a := Iff.rfl

theorem unfair {likes : Person → Person → Prop} : ¬ Fair likes ↔ ¬ Fair likes := by
  exact Iff.rfl

theorem assumed (likes : Person → Person → Prop) (h : Fair likes) : Fair likes := h

theorem carried (likes : Person → Person → Prop) (p : Proof likes) : Fair likes := p.fair

theorem unused (_likes : Person → Person → Prop) (n : Nat) : n = n := rfl

end Town
"""

CONFIG = """schema = "se-theory-reference"
schema_version = "0.1.0"

[repository]
organization = "example"
name = "town"
theory = "town"
description = "People and pets."

[lean]
root_module = "Town"
public_modules = ["Town"]

[reference]
root = "reference"

[export]
root = "data"

[surface_kinds]
predicate = "reference/predicates.toml"
"""

RELATION = "of the type binary relation on Person"
NEAR = "(near is a field of home, which is of the type Home)"
SHARES = "(Shares is a definition applied to home, which is of the type Home)"
GUEST = "(Guest is a definition applied to home, which is of the type Home)"
MEANINGS = {
    "Fair": "for all a and b, “likes holds for a and b” implies "
    "it is not the case that “Linked likes holds for b and a”",
    "Cares": "there exists (at least one) pet such that "
    "“feeds holds for a and pet” and “walks holds for a and pet”",
    "Swap": "the function that takes a and b and returns "
    "“likes holds for b and a” or “a is equal to b”",
    "Chain": "“Swap likes holds for a and b”",
    "Trio": "(“a is not equal to b” and “b is not equal to c”) or "
    "“test holds for (Eq a)”",
    "Steps": "“p” implies [“q” implies “r”]",
    "Short": "“likes holds for a and b” and “likes holds for b and a”",
    "Mutual": "for all a and b of the type Person, “likes holds for a and b” implies "
    "“likes holds for b and a”",
    "Never": "the function that ignores both inputs and returns False",
    "Functions": "“Matches holds for f and g”",
    "Relations": "“Within holds for r and s”",
    "Generic": "“Near step holds for f and g”",
    "AllFunctions": "“Generic holds for step, f and g”",
    "Mixed": "“rel holds for f and a”",
    "Hidden": "“Through holds for p, r and a”",
    "ValueFirst": "“Picked holds for a and p”",
    "Home.Shares": f"“home.near {NEAR} holds for a and b” and “likes holds for a and b”",
    "Home.Crowded": f"“home.near {NEAR} holds for a and a” and "
    "“home.size (size is a field of home, which is of the type Home) "
    "is equal to limit”",
    "Second": "“home.Crowded (Crowded is a definition applied to home, "
    "which is of the type Home) holds for 3 and a”",
    "Friendly": f"“home.Shares {SHARES} likes holds for a and b”",
    "SameName": "“Home.near (near is a field of Home, which is of the type Home) "
    "holds for a and a”",
    "FullName": "“Home.near (near is a name within the Home namespace) holds for "
    "home, home.owner (owner is a field of home, which is of the type Home) "
    "and home.owner”",
    "Between": "“r holds for a and c” and “r holds for c and b”",
    "Reach": "“Near r holds for a and a”",
    "Sorted": "“below holds for a and b”",
    "Settled": "“home.near (near is a field of home, which is of the type Home) "
    "holds for a and home.owner "
    "(owner is a field of home, which is of the type Home)”",
    "Based": "“item.base (base is a field of item, which is of the type Sized) "
    "is equal to item.base”",
    "Around": "“place.near (near is a field of place, which is of the type Home) "
    "holds for n and place.owner "
    "(owner is a field of place, which is of the type Home)”",
    "Inner": f"“Linked home.near {NEAR} holds for home.owner "
    "(owner is a field of home, which is of the type Home) and home.owner” and "
    f"“Within holds for (home.Shares {SHARES} likes) and likes”",
}
REASONS = {
    "NotDefined": "not a field or a definition",
    "Strict": "No approved reading for the input",
    "TwoDots": "more than one dot",
    "Unnamed": "has no name",
    "Unclear": "Different connectives are joined without parentheses",
    "Dotted": "No approved reading",
    "Everyone": "No approved reading for this quantifier",
    "age": "does not give a proposition",
    "Pets": "does not state its type",
    "Missing": "did not declare",
}
THEOREMS = {
    "fairMeans": "“Fair holds for likes” if and only if [for all a and b, "
    "“likes holds for a and b” implies it is not the case that "
    "“Linked likes holds for b and a”]",
    # Square brackets show that the first words cover only one side.
    "unfair": "[it is not the case that “Fair holds for likes”] if and only if "
    "it is not the case that “Fair holds for likes”",
}
# A reading must not leave out something that a theorem depends on.
ASSUMING = ["assumed", "carried", "unused"]
# Lean says which of these are definitions, because the table does not.
UNMARKED = ["Reach", "TwoDots"]
NOT_DEFINITIONS = ["same", "Building.size", "Home", "Linked"]


def kind(name: str) -> str:
    """Give the kind that the table states for a name."""
    return "theorem" if name in [*THEOREMS, *ASSUMING] else "def"


@pytest.fixture(scope="module")
def town(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a repository that shares no names with the SE theories."""
    folder = tmp_path_factory.mktemp("town")
    names = [*MEANINGS, *REASONS, *THEOREMS, *ASSUMING]
    unmarked = [*UNMARKED, *NOT_DEFINITIONS]
    entries = "\n".join(
        f'[predicate."{n}"]\nlean_symbol = "Town.{n}"\n'
        + ("" if n in unmarked else f'lean_kind = "{kind(n)}"\n')
        + f'source_module = "Town"\ndescription = "About {n}."\n'
        for n in [*names, *NOT_DEFINITIONS]
    )
    skipped = (
        '[predicate.LinkedMarked]\nlean_symbol = "Town.Linked"\nlean_kind = "inductive"\n'
        'source_module = "Town"\n'
    )
    files = {
        "SE_MANIFEST.toml": "",  # WHY: The reference kit uses it to find the root.
        "Town.lean": LEAN,
        "lakefile.toml": 'name = "town"\n[[lean_lib]]\nname = "Town"\n',
        "lean-toolchain": Path("lean-toolchain").read_text(encoding="utf-8"),
        "reference/theory-reference.toml": CONFIG,
        "reference/predicates.toml": f"{entries}\n{skipped}",
        "reference/leanguish.toml": 'schema = "se-leanguish"\n'
        '[reading]\nstart = ["Town.Fair"]\n',
    }
    (folder / "reference").mkdir()
    for name, text in files.items():
        (folder / name).write_text(text, encoding="utf-8", newline="\n")
    return folder


@pytest.fixture(scope="module")
def exported(town: Path) -> dict:
    """Read the repository once. The tests only look at the result."""
    return export(town)


def test_definitions_come_from_the_reference_tables(town):
    listed = definitions(town)
    names = [*MEANINGS, *REASONS, *THEOREMS, *ASSUMING, *NOT_DEFINITIONS]
    assert [e["name"] for e in listed] == [f"Town.{n}" for n in names]
    unmarked = [e["name"] for e in listed if not e["kind"]]
    assert set(unmarked) == {f"Town.{n}" for n in (*UNMARKED, *NOT_DEFINITIONS)}
    assert listed[0]["source"] == "Town.lean"
    assert listed[0]["description"] == "About Fair."


def part(record: dict, name: str) -> list[str]:
    """Return the sentences in one part of a reading."""
    return [p["english"] for p in record["parts"] if p["part"] == name]


@native
def test_general_readings(town, exported):
    result = exported
    source = (town / "Town.lean").read_bytes()
    readings = {r["name"].removeprefix("Town."): r for r in result["readings"]}
    unread = {r["name"].removeprefix("Town."): r["reason"] for r in result["unread"]}
    assert set(unread) == {*REASONS, *ASSUMING}
    for name, reason in REASONS.items():
        assert reason in unread[name]

    for name, meaning in MEANINGS.items():
        record = readings[name]
        [definition] = part(record, "definition")
        applied, english = definition.split(" is defined as ", 1)
        assert english == f"{meaning}."
        assert applied.split()[0] == name
        space, _, last = name.rpartition(".")
        note = f" ({last} is a name within the {space} namespace)" if space else ""
        noun = "abbreviation" if record["lean"].startswith("abbrev") else "name"
        assert part(record, "name") == [f"Define the custom {noun} {name}{note}."]
        assert record["english"] == " ".join(p["english"] for p in record["parts"])
        for block in (b for p in record["parts"] for b in p["blocks"]):
            original = source[block["startByte"] : block["endByte"]].decode()
            assert original == block["lean"]
            assert "--" not in block["lean"] + block["english"]

    assert part(readings["Swap"], "parameter") == [f"likes is {RELATION}."]
    assert part(readings["Swap"], "result type") == [f"Swap likes is {RELATION}."]
    assert part(readings["Chain"], "parameter") == [
        f"likes is {RELATION}.",
        "Each of a and b is of the type Person.",
    ]
    assert part(readings["Chain"], "result type") == [
        "Chain likes a b is of the type Prop."
    ]
    assert readings["Fair"]["implicit"] == ["Person is of the type Type."]
    assert readings["Cares"]["workedOut"] == ["pet is of the type Pet."]
    assert readings["Never"]["workedOut"] == []


@native
def test_theorem_statements(exported):
    readings = {r["name"].removeprefix("Town."): r for r in exported["readings"]}
    for name, meaning in THEOREMS.items():
        record = readings[name]
        assert part(record, "statement") == [
            f"The theorem {name} states that {meaning}."
        ]
        assert ":=" not in record["lean"]
    assert part(readings["fairMeans"], "parameter") == [f"likes is {RELATION}."]
    unread = {r["name"].removeprefix("Town."): r["reason"] for r in exported["unread"]}
    for name in ASSUMING:
        assert "assumption" in unread[name]


@native
def test_pages_follow_the_lean_files(town, tmp_path):
    read, total = pages.write(town, tmp_path)
    text = (tmp_path / "entries.js").read_text(encoding="utf-8")
    data = json.loads(text.removeprefix("const LEANGUISH = ").removesuffix(";\n"))
    entries = data["entries"]
    assert (
        total
        == len(entries)
        == len(set(MEANINGS | REASONS | THEOREMS)) + len([*ASSUMING, *NOT_DEFINITIONS])
    )
    # Lean says that `same` is a theorem, because the table does not.
    assert entries["Town.same"]["kind"] == "theorem"
    assert read == len(MEANINGS) + len([*THEOREMS, "same"])
    lines = [e["line"] for e in entries.values()]
    assert lines == sorted(lines)

    theorem = entries["Town.fairMeans"]
    assert theorem["short"] == "fairMeans"
    assert theorem["kind"] == "theorem"
    assert theorem["proof"] == ":= Iff.rfl"
    assert theorem["reading"].startswith("The theorem fairMeans states that ")
    assert theorem["links"] == {"Fair": "Town.Fair", "Linked": "Town.Linked"}
    assert entries["Town.Home"]["kind"] == "structure"
    assert entries["Town.Home"]["lean"].startswith("structure Home")
    assert not entries["Town.Home"]["reading"]

    assert data["overview"]["start"] == ["Town.Fair"]
    assert data["overview"]["buildsOn"] == []

    page = (tmp_path / "Town.html").read_text(encoding="utf-8")
    assert 'data-source="Town.lean"' in page
    for name in ("index.html", "pages.css", "pages.js"):
        assert (tmp_path / name).is_file()


def test_pages_omit_shared_namespaces():
    assert pages.shared_prefix(["A.B.x", "A.B.C.y"]) == "A.B."
    assert pages.shared_prefix(["A.x", "B.x"]) == ""
    assert pages.shared_prefix(["A.B"]) == "A."
    assert pages.shared_prefix([]) == ""


def test_links_need_one_meaning():
    pairs = [["a", "X.a"], ["b", "X.b"], ["b", "Y.b"], ["c", "Z.c"]]
    assert pages.links(pairs, {"X.a", "X.b"}) == {"a": "X.a"}


@native
def test_implicit_parameters_are_read_where_they_are_written(exported):
    readings = {r["name"].removeprefix("Town."): r for r in exported["readings"]}
    assert part(readings["Between"], "parameter") == [
        f"r is {RELATION}.",
        "Each of a and b is of the type Person.",
        "c is of the type Person.",
    ]
    assert part(readings["Between"], "result type") == [
        "Between r c is of the type Prop."
    ]
    assert readings["Between"]["implicit"] == ["Person is of the type Type."]
    marks = [
        (b["lean"], b["role"])
        for p in readings["Between"]["parts"]
        for b in p["blocks"]
        if b["lean"] in ("(", ")", "{", "}")
    ]
    assert marks == [
        *[("(", "explicit"), (")", "explicit")],
        *[("{", "implicit"), ("}", "implicit")],
        *[("(", "explicit"), (")", "explicit")],
    ]
    assert part(readings["Sorted"], "parameter") == [
        "S is of the type Type u.",
        "below is of the type binary relation on S.",
        "Each of a and b is of the type S.",
    ]
    assert part(readings["Settled"], "parameter") == [
        "home is of the type Home Person.",
        f"a is of the type home.Guest {GUEST}.",
    ]
    assert part(readings["Based"], "parameter") == [
        "S is of the type Type u.",
        "item is of the type Sized.{u} S.",
    ]
    # An implicit parameter around the definition keeps its place in the list.
    assert readings["Around"]["implicit"] == ["place is of the type Home Nat."]
    assert ("type", "T : Type") in [
        (v["id"], v["lean"]) for v in exported["vocabulary"]
    ]


@native
def test_modules_can_share_a_first_name_with_a_dependency(tmp_path):
    """Two packages each have a `Shared` folder, as the SE theories do."""
    library = '[[lean_lib]]\nname = "{0}"\nroots = ["Shared.{0}"]\n'
    require = '[[require]]\nname = "base"\npath = "../base"\n'
    table = (
        '[predicate.Pair]\nlean_symbol = "Shared.Pair"\nsource_module = "Shared.Use"\n'
    )
    files = {
        "base/lakefile.toml": 'name = "base"\n' + library.format("Base"),
        "base/Shared/Base.lean": "def Shared.Base (n : Nat) : Prop := n = 1\n",
        "use/lakefile.toml": 'name = "use"\n'
        + require
        + library.format("Local")
        + library.format("Use"),
        "use/Shared/Local.lean": "def Shared.Local (n : Nat) : Prop := n = 2\n",
        "use/Shared/Use.lean": "import Shared.Base\nimport Shared.Local\n"
        "def Shared.Pair (n : Nat) : Prop := Base n ∨ Local n\n",
        "use/SE_MANIFEST.toml": "",
        "use/reference/theory-reference.toml": CONFIG.replace("Town", "Shared"),
        "use/reference/predicates.toml": table,
    }
    toolchain = Path("lean-toolchain").read_text(encoding="utf-8")
    files |= {f"{n}/lean-toolchain": toolchain for n in ("base", "use")}
    for name, text in files.items():
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        # REQ: Write UTF-8 with LF line endings on every platform.
        (tmp_path / name).write_text(text, encoding="utf-8", newline="\n")

    with pytest.raises(ValueError, match="Run `lake build` in the repository first"):
        export(tmp_path / "use")
    subprocess.run(["lake", "build", "Use"], cwd=tmp_path / "use", check=True)
    [reading] = export(tmp_path / "use")["readings"]
    assert reading["english"].endswith(
        "is defined as “Base holds for n” or “Local holds for n”."
    )


@native
def test_explanations_are_separate_from_grouping(exported):
    readings = {r["name"].removeprefix("Town."): r for r in exported["readings"]}

    def added(name: str, role: str) -> list[str]:
        blocks = [b for p in readings[name]["parts"] for b in p["blocks"]]
        assert all(not b["lean"] for b in blocks if b["role"] == role)
        return [b["english"] for b in blocks if b["role"] == role]

    assert added("Cares", "explanation") == ["(at least one)"]
    assert added("Cares", "grouping") == []
    assert added("Steps", "grouping") == ["[", "]"]
    assert added("Steps", "explanation") == []
    assert added("Trio", "grouping") == added("Trio", "explanation") == []


@native
def test_dots_come_from_what_lean_resolved(exported):
    readings = {r["name"].removeprefix("Town."): r for r in exported["readings"]}

    def dots(name: str) -> list[tuple[str, str, int | None]]:
        return [(d["lean"], d["use"], d.get("input")) for d in readings[name]["dots"]]

    assert dots("Second") == [("home.Crowded", "definition", 2)]
    assert dots("Friendly") == [("home.Shares", "definition", 1)]
    assert dots("SameName") == [("Home.near", "field", 1)]
    assert dots("FullName")[:2] == [
        ("Home.near", "namespace", None),
        ("home.owner", "field", 1),
    ]
    assert dots("Fair") == []


@native
def test_reading_is_whole_without_explanations(exported):
    readings = {r["name"].removeprefix("Town."): r for r in exported["readings"]}
    [definition] = [
        p for p in readings["FullName"]["parts"] if p["part"] == "definition"
    ]
    kept = [b["english"] for b in definition["blocks"] if b["role"] != "explanation"]
    assert " ".join(kept).endswith(
        "“Home.near holds for home, home.owner and home.owner”"
    )


@native
def test_abbrev_has_its_own_words(exported):
    readings = {r["name"].removeprefix("Town."): r for r in exported["readings"]}
    first = readings["Short"]["parts"][0]
    assert first["english"] == "Define the custom abbreviation Short."
    assert first["blocks"][0]["lean"] == "abbrev"


@native
def test_vocabulary_has_each_term_once(exported):
    vocabulary = exported["vocabulary"]
    terms = [(v["id"], v["lean"]) for v in vocabulary]
    assert len(terms) == len(set(terms))
    assert ("predicate", "Person → Prop") in terms
    assert ("binary_relation", "Person → Person → Prop") in terms
    assert ("type", "Pet : Type") in terms
    assert {
        "implicit",
        "explicit",
        "holds",
        "parentheses",
        "brackets",
        "explanation",
    } <= {name for name, _ in terms}
    assert "fin" not in {name for name, _ in terms}


def test_fin_values():
    assert fill("{type}: {values}", "3") == "3: 0, 1 and 2"
    assert fill("{type}: {values}", "k") == "k: the natural numbers less than k"


def test_lean_required(town, monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    with pytest.raises(ValueError, match="Lean is required"):
        export(town)


def test_rules_name_no_theory():
    """The general rules and shared words belong to no particular repository."""
    source = Path("SE/Leanguish.lean").read_text(encoding="utf-8")
    general = source.split("namespace SE.Leanguish.General", 1)[1].lower()
    for name in ("persist", "identity", "commitment", "consistent", "puzzle"):
        assert name not in general
        for table in ("symbols", "vocabulary"):
            assert name not in json.dumps(words(table)).lower()
