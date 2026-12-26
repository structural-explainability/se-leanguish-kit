"""Check the general reading rules on a small repository about people and pets."""

import json
from pathlib import Path
import shutil

import pytest

from se_leanguish_kit.readings import words
from se_leanguish_kit.repository import definitions, export, fill

native = pytest.mark.skipif(not shutil.which("lake"), reason="Requires Lean")

LEAN = """namespace Town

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

def TwoDots (street : Street) : Prop := street.home.size = 1

section
variable [DecidableEq Person]
def Unnamed (a : Person) : Prop := if a = a then True else False
end

def Unclear (p q r : Prop) : Prop := p ∧ q ∨ r

def Dotted (pair : Person × Person) : Prop := pair.fst = pair.snd

def age : Nat := 4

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
    "Inner": f"“Linked home.near {NEAR} holds for home.owner "
    "(owner is a field of home, which is of the type Home) and home.owner” and "
    f"“Within holds for (home.Shares {SHARES} likes) and likes”",
}
REASONS = {
    "NotDefined": "not a field or a definition",
    "TwoDots": "more than one dot",
    "Unnamed": "has no name",
    "Unclear": "Different connectives are joined without parentheses",
    "Dotted": "No approved reading",
    "age": "does not give a proposition",
    "Missing": "did not declare",
}


@pytest.fixture(scope="module")
def town(tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Create a repository that shares no names with the SE theories."""
    folder = tmp_path_factory.mktemp("town")
    names = [*MEANINGS, *REASONS]
    entries = "\n".join(
        f'[predicate."{n}"]\nlean_symbol = "Town.{n}"\nlean_kind = "def"\n'
        f'source_module = "Town"\ndescription = "About {n}."\n'
        for n in names
    )
    skipped = (
        '[predicate.Linked]\nlean_symbol = "Town.Linked"\nlean_kind = "inductive"\n'
        'source_module = "Town"\n'
    )
    files = {
        "SE_MANIFEST.toml": "",  # WHY: The reference kit uses it to find the root.
        "Town.lean": LEAN,
        "lakefile.toml": 'name = "town"\n[[lean_lib]]\nname = "Town"\n',
        "lean-toolchain": Path("lean-toolchain").read_text(encoding="utf-8"),
        "reference/theory-reference.toml": CONFIG,
        "reference/predicates.toml": f"{entries}\n{skipped}",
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
    assert [e["name"] for e in listed] == [f"Town.{n}" for n in (*MEANINGS, *REASONS)]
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
    assert set(unread) == set(REASONS)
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
        assert part(record, "name") == [f"Define the custom name {name}{note}."]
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
