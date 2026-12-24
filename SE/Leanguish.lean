import Lean

open Lean Elab

namespace SE.Leanguish

/-- Elaborate trusted Lean source and retain its unexpanded command syntax. -/
def loadSource (path source : String) : IO Frontend.State := do
  let ctx := Parser.mkInputContext source path
  let (header, parser, messages) ← Parser.parseHeader ctx
  let (env, messages) ← processHeader header {} messages ctx
  let result ← IO.processCommands ctx parser (Command.mkState env messages {})
  if result.commandState.messages.hasErrors then
    for m in result.commandState.messages.toList do
      IO.eprintln (← m.toString)
    throw (IO.userError s!"Lean rejected {path}")
  return result

structure Block where
  lean : String
  startByte : Nat
  endByte : Nat
  role : String
  english : String
  deriving ToJson, Repr

abbrev Reading := Except String (Array Block)

def block (s : Syntax) (role english : String) : Reading := do
  let some a := s.getPos? | throw "Missing source start"
  let some b := s.getTailPos? | throw "Missing source end"
  return #[⟨"", a.byteIdx, b.byteIdx, role, english⟩]

/-- Original leaves retain punctuation and the order of repeated symbols. -/
partial def leaves (s : Syntax) : Array Syntax :=
  if s.isAtom || s.isIdent then #[s] else s.getArgs.flatMap leaves

def symbol (s : Syntax) (token words : String) : Reading := do
  let some a := (leaves s).find? (·.isToken token) | throw s!"Missing {token}"
  block a "symbol" words

def vocabulary (v : Json) (s : Syntax) : Except String String := do
  let name := s.getId.toString
  match v.getObjValAs? String name with
  | .ok words => return words
  | _ => throw s!"No approved reading for {name}"

def finish (source : String) (blocks : Array Block) : Array Block :=
  blocks.map fun b => { b with lean := String.Pos.Raw.extract source ⟨b.startByte⟩ ⟨b.endByte⟩ }

def sentence (blocks : Array Block) : String :=
  String.intercalate " " (blocks.toList.map (·.english)) |>.replace " ," "," |>.replace "( " "(" |>.replace " )" ")"

namespace Jigsaw

partial def readTerm (v : Json) (s : Syntax) (bound : Bool := false) : Reading := do
  match s with
  | `($a ↔ $b) =>
    let lhs ← readTerm v a
    let rhs ← readTerm v b
    if sentence lhs == sentence rhs then throw "Ambiguous reading of distinct sides of ↔"
    return lhs ++ (← symbol s "↔" "exactly when") ++ rhs
  | `(¬ $a) =>
    return (← symbol s "¬" "it is not the case that") ++ (← readTerm v a bound)
  | `($a ∧ $b) =>
    return (← readTerm v a bound) ++ (← symbol s "∧" "and") ++ (← readTerm v b bound)
  | `(∀ $x:ident ∈ $c, $b) =>
    unless x.getId == `piece && c.raw.getId == `puzzle.pieces do throw "Unknown collection or binder"
    return (← symbol s "∀" "For all") ++ (← block x "binder" "pieces") ++
      (← symbol s "∈" "in") ++ (← block c "collection" "the puzzle's collection of pieces") ++
      (← symbol s "," ", the following statement is True") ++ (← readTerm v b true)
  | `(∃ $x:ident ∈ $c, ¬ $b) =>
    unless x.getId == `piece && c.raw.getId == `puzzle.pieces do throw "Unknown collection or binder"

    return (← symbol s "∃" "There exists (at least one)") ++ (← block x "binder" "piece") ++
      (← symbol s "∈" "in") ++ (← block c "collection" "the puzzle's collection of pieces") ++
      (← symbol s "," "for which the following statement is") ++
      (← symbol s "¬" "not True") ++ (← readTerm v b true)
  | `($p:ident $x:ident) =>
    if p.getId == `IsComplete || p.getId == `AtLeastOnePieceIsOut then
      let puzzle ← vocabulary v x
      if p.getId == `IsComplete then
        return (← block x "subject" ("“The " ++ puzzle)) ++ (← block p "predicate" "is complete”")
      return (← block p "predicate" "“At least one piece is out of the") ++
        (← block x "subject" (puzzle ++ "”"))
    unless p.getId == `IsInTheCorrectPosition do throw s!"Unknown predicate {p.getId}"
    if bound && x.getId != `piece then throw "Predicate must use the bound piece"
    let subject ← if bound then pure "The piece" else vocabulary v x
    return (← block x "subject" ("“" ++ subject)) ++
      (← block p "predicate" "is in the correct position”")
  | `($n:ident) => block n "proposition" (← vocabulary v n)
  | _ => throw s!"Unsupported term {s.reprint}"

def readDef (v : Json) (cmd : Syntax) : Reading := do
  let (name, inputs, body) ← match cmd with
    | `(def $n:ident ($x:ident : $t:term) : Prop := $b:term) => do
      unless x.getId == `puzzle && t.raw.getId == `Puzzle do throw "Unsupported input"
      let args := (← symbol cmd "(" "(") ++ (← block x "parameter" "puzzle") ++
        (← symbol cmd ":" "of the type") ++ (← block t "type" "Puzzle") ++ (← symbol cmd ")" ")")
      pure (n.raw, args, b.raw)
    | `(def $n:ident : Prop := $b:term) => pure (n.raw, #[], b.raw)
    | _ => throw "Expected a supported proposition definition"
  let some colon := (leaves cmd).filter (·.isToken ":") |>.back? | throw "Missing result type"
  return (← symbol cmd "def" "Define the custom name") ++
    (← block name "name" name.getId.toString) ++ inputs ++
    (← block colon "symbol" "of the type") ++
    (← symbol cmd "Prop" "proposition (a statement that can be True or False)") ++
    (← symbol cmd ":=" "as") ++ (← readTerm v body)

end Jigsaw
end SE.Leanguish

namespace SE.Leanguish.Persistence

/-- Read the two arrows inside a binary relation type separately from implication. -/
def relationType (s : Syntax) : Reading := do
  let `($a:ident → $b:ident → Prop) := s | throw "Expected a binary relation"
  unless a.getId == b.getId do throw "Relation domains differ"
  let #[one, two] := (leaves s).filter (·.isToken "→") | throw "Unexpected arrows"
  return (← block a "type" ("takes a value of type " ++ a.getId.toString)) ++
    (← block one "function" "and a second value of type") ++
    (← block b "type" b.getId.toString) ++ (← block two "function" "and gives a") ++
    (← symbol s "Prop" "proposition")

/-- Candidate wording is kept separate from the Jigsaw profile. -/
def readConsistency (cmd : Syntax) : Reading := do
  let `($[$_doc:docComment]? def $n:ident ($p:ident $d:ident : $t:term) : Prop := $body) := cmd
    | throw "Unsupported declaration"
  let `(∀ $x:ident $y:ident, $r:ident $i:ident $j:ident → ¬ $g:ident $q:ident $k:ident $l:ident) := body
    | throw "Unsupported consistency body"
  unless n.getId == `Consistent && g.getId == `Generated && p.getId == q.getId &&
    d.getId == r.getId && x.getId == i.getId && x.getId == k.getId &&
    y.getId == j.getId && y.getId == l.getId && x.getId != y.getId do
      throw "Unexpected reference or argument order"
  let some colon := (leaves cmd).filter (·.isToken ":") |>.back? | throw "Missing result type"
  let name := fun (z : TSyntax `ident) => block z "name" z.getId.toString
  return (← symbol cmd "def" "Define the custom name") ++ (← name n) ++
    (← symbol cmd "(" "(") ++ (← name p) ++ (← name d) ++ (← symbol cmd ":" "of the type") ++
    (← relationType t) ++ (← symbol cmd ")" ")") ++ (← block colon "symbol" "of the type") ++
    (← symbol cmd "Prop" "proposition (a statement that can be True or False)") ++
    (← symbol cmd ":=" "as") ++ (← symbol body "∀" "For all") ++ (← name x) ++
    (← block y "binder" ("and " ++ y.getId.toString)) ++ (← symbol body "," ",") ++
    (← block r "relation" ("“" ++ r.getId.toString ++ " holds for")) ++ (← name i) ++
    (← block j "argument" ("and " ++ j.getId.toString ++ "”")) ++
    (← symbol body "→" "implies") ++ (← symbol body "¬" "it is not the case that") ++
    (← block g "relation" "“Generated") ++ (← block q "argument" (q.getId.toString ++ " holds for")) ++
    (← name k) ++ (← block l "argument" ("and " ++ l.getId.toString ++ "”"))

end SE.Leanguish.Persistence
