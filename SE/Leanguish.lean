import Lean

open Lean Elab

namespace SE.Leanguish

/--
Elaborate trusted Lean source and retain its unexpanded command syntax.
`arts` has the compiled files that Lake found for each imported module.
-/
def loadSource (path source : String) (arts : NameMap ImportArtifacts := {}) :
    IO Frontend.State := do
  let ctx := Parser.mkInputContext source path
  let (header, parser, messages) ← Parser.parseHeader ctx
  let header : HeaderSyntax := header
  let (env, messages) ← processHeaderCore header.startPos header.imports header.isModule
    {} messages ctx (headerStx? := header) (arts := arts)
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

/-- Look up approved words. A missing reading stops the export. -/
def approved (v : Json) (table key : String) : Except String String :=
  match v.getObjVal? table >>= (·.getObjValAs? String key) with
  | .ok words => return words
  | _ => throw s!"No approved reading for {key}"

def vocabulary (v : Json) (s : Syntax) : Except String String :=
  approved v "names" s.getId.toString

/-- Read a symbol with the approved words for its place in the expression. -/
def approvedSymbol (v : Json) (s : Syntax) (token key : String) : Reading := do
  symbol s token (← approved v "symbols" key)

def finish (source : String) (blocks : Array Block) : Array Block :=
  blocks.map fun b => { b with lean := String.Pos.Raw.extract source ⟨b.startByte⟩ ⟨b.endByte⟩ }

def sentence (blocks : Array Block) : String :=
  String.intercalate " " (blocks.toList.map (·.english)) |>.replace " ," "," |>.replace "( " "(" |>.replace " )" ")"

namespace Jigsaw

/-- Read a term. Inside "For all", `bound` is true and the predicate must use the bound piece. -/
partial def readTerm (v : Json) (s : Syntax) (bound : Bool := false) : Reading := do
  let sym := approvedSymbol v s
  let word := approved v "words"
  match s with
  | `($a ↔ $b) =>
    let lhs ← readTerm v a
    let rhs ← readTerm v b
    if sentence lhs == sentence rhs then throw "Ambiguous reading of distinct sides of ↔"
    return lhs ++ (← sym "↔" "iff") ++ rhs
  | `(¬ $a) =>
    return (← sym "¬" "not") ++ (← readTerm v a bound)
  | `($a ∧ $b) =>
    return (← readTerm v a bound) ++ (← sym "∧" "and") ++ (← readTerm v b bound)
  | `(∀ $x:ident ∈ $c, $b) =>
    unless x.getId == `piece && c.raw.getId == `puzzle.pieces do throw "Unknown collection or binder"
    return (← sym "∀" "forall") ++ (← block x "binder" (← word "forall_piece")) ++
      (← sym "∈" "forall_in") ++ (← block c "collection" (← word "puzzle.pieces")) ++
      (← sym "," "forall_comma") ++ (← readTerm v b true)
  | `(∃ $x:ident ∈ $c, ¬ $p:ident $y:ident) =>
    unless x.getId == `piece && c.raw.getId == `puzzle.pieces do throw "Unknown collection or binder"
    unless p.getId == `IsInTheCorrectPosition do throw s!"Unknown predicate {p.getId}"
    unless y.getId == `piece do throw "Predicate must use the bound piece"
    let some a := p.raw.getPos? | throw "Missing source start"
    let some z := y.raw.getTailPos? | throw "Missing source end"
    -- WHY: "that" already refers to the piece, so the predicate and its piece share one block.
    let predicate := #[⟨"", a.byteIdx, z.byteIdx, "predicate", ← word "exists_not_predicate"⟩]
    return (← sym "∃" "exists") ++ (← block x "binder" (← word "exists_piece")) ++
      (← sym "∈" "exists_in") ++ (← block c "collection" (← word "puzzle.pieces")) ++
      (← sym "," "exists_comma") ++ (← sym "¬" "exists_not") ++ predicate
  | `($p:ident $x:ident) =>
    if p.getId == `IsComplete || p.getId == `AtLeastOnePieceIsOut then
      let puzzle ← vocabulary v x
      if p.getId == `IsComplete then
        return (← block x "subject" ("“The " ++ puzzle)) ++ (← block p "predicate" ((← word "IsComplete") ++ "”"))
      return (← block p "predicate" ("“" ++ (← word "AtLeastOnePieceIsOut"))) ++
        (← block x "subject" (puzzle ++ "”"))
    unless p.getId == `IsInTheCorrectPosition do throw s!"Unknown predicate {p.getId}"
    if bound && x.getId != `piece then throw "Predicate must use the bound piece"
    let subject ← if bound then word "forall_subject" else vocabulary v x
    -- WHY: After "For all", the statement continues the sentence, so it is not quoted.
    let (opening, closing) := if bound then ("", "") else ("“", "”")
    return (← block x "subject" (opening ++ subject)) ++
      (← block p "predicate" ((← word "IsInTheCorrectPosition") ++ closing))
  | `($n:ident) => block n "proposition" (← vocabulary v n)
  | _ => throw s!"Unsupported term {s.reprint}"

def readDef (v : Json) (cmd : Syntax) : Reading := do
  let sym := approvedSymbol v cmd
  let (name, inputs, body) ← match cmd with
    | `(def $n:ident ($x:ident : $t:term) : Prop := $b:term) => do
      unless x.getId == `puzzle && t.raw.getId == `Puzzle do throw "Unsupported input"
      let args := (← symbol cmd "(" "(") ++ (← block x "parameter" "puzzle") ++
        (← sym ":" "type") ++ (← block t "type" "Puzzle") ++ (← symbol cmd ")" ")")
      pure (n.raw, args, b.raw)
    | `(def $n:ident : Prop := $b:term) => pure (n.raw, #[], b.raw)
    | _ => throw "Expected a supported proposition definition"
  let some colon := (leaves cmd).filter (·.isToken ":") |>.back? | throw "Missing result type"
  return (← sym "def" "def") ++
    (← block name "name" name.getId.toString) ++ inputs ++
    (← block colon "symbol" (← approved v "symbols" "type")) ++
    (← sym "Prop" "prop") ++ (← sym ":=" "assign") ++ (← readTerm v body)

end Jigsaw
end SE.Leanguish

namespace SE.Leanguish.General

/-! Rules for definitions in any repository. They use the shape of the Lean and
the names in it. They contain no names or meanings from a particular theory. -/

/-- The words for one place in an expression. -/
def words (v : Json) (key : String) : Except String String := approved v "symbols" key

def leafText : Syntax → String
  | .atom _ value => value
  | .ident _ raw _ _ => raw.toString
  | _ => ""

def spaceAfter (leaf : Syntax) : String :=
  if leaf.getTrailing?.any (!·.isEmpty) then " " else ""

/-- The original Lean on one line, without comments, for text that is shown as written. -/
def verbatim (s : Syntax) : String :=
  "".intercalate ((leaves s).toList.map fun leaf => leafText leaf ++ spaceAfter leaf)
    |>.trimAsciiEnd.toString

def positionOf (s : Syntax) : Nat := (s.getPos?.getD 0).byteIdx
def endOf (s : Syntax) : Nat := (s.getTailPos?.getD 0).byteIdx

/-- Whether a name is written with a dot. What the dot means comes from Lean, not from here. -/
def isDotted (s : Syntax) : Bool := s.isIdent && s.getId.components.length > 1

/-- Table words begin with a capital letter. Inside a sentence they do not. -/
def inside (v : Json) (key : String) : Except String String := return (← words v key).decapitalize

/-- One block for the source from the start of `a` to the end of `b`. -/
def span (a b : Syntax) (role english : String) : Reading := do
  let some first := a.getPos? | throw "Missing source start"
  let some last := b.getTailPos? | throw "Missing source end"
  return #[⟨"", first.byteIdx, last.byteIdx, role, english⟩]

/-- Words that are added for the reader after a place in the source. They match no Lean source. -/
def added (place : Nat) (role english : String) : Block := ⟨"", place, place, role, english⟩

/--
Read a symbol, keeping its explanatory parenthetical in a block of its own.
The explanation is added for the reader, so it matches no Lean source.
-/
def explained (v : Json) (s : Syntax) (key : String) : Reading := do
  let english ← inside v key
  let .ok explanation := approved v "parentheticals" key | block s "symbol" english
  let some last := s.getTailPos? | throw "Missing source end"
  let words := (english.dropEnd explanation.length).trimAscii.toString
  return (← block s "symbol" words) ++
    #[added last.byteIdx "explanation" explanation]

/-- Put a mark after the last word. The mark stays when an explanation before it is omitted. -/
def closed (blocks : Array Block) (mark : String) : Array Block :=
  match blocks.back? with
  | none => blocks
  | some last =>
    if last.role == "explanation" then blocks.push (added last.endByte "punctuation" mark)
    else blocks.modify (blocks.size - 1) fun b => { b with english := b.english ++ mark }

/-- Quotation marks show where a joined statement or a type begins and ends. -/
def quoted (blocks : Array Block) : Array Block :=
  closed (blocks.modify 0 fun b => { b with english := "“" ++ b.english }) "”"

/-- Read "x", "x and y", or "x, y and z". -/
def list (items : Array Syntax) (role : String) : Reading := do
  let mut result := #[]
  for h : i in [0:items.size] do
    let text := verbatim items[i]
    let text := if i + 1 == items.size && i > 0 then "and " ++ text
      else if i + 2 < items.size then text ++ "," else text
    result := result ++ (← block items[i] role text)
  return result

-- === Types ===

/-- The parts of a type that affect its reading. -/
inductive Ty where
  | prop
  | plain (text : String)
  | function (inputs : List Ty) (result : Ty)
  deriving BEq, Inhabited

/-- Split `A → B → R` into its inputs, its arrows, and its result. -/
partial def arrows (s : Syntax) : Array Syntax × Array Syntax × Syntax :=
  if s.isOfKind ``Parser.Term.arrow then
    let (inputs, marks, result) := arrows s[2]
    (#[s[0]] ++ inputs, #[s[1]] ++ marks, result)
  else (#[], #[], s)

def isProp (s : Syntax) : Bool := s.isOfKind ``Parser.Term.prop

partial def Ty.ofSyntax (s : Syntax) : Ty :=
  let (inputs, _, result) := arrows s
  if !inputs.isEmpty then .function (inputs.toList.map ofSyntax) (ofSyntax result)
  else if isProp s then .prop
  else match s with
    | `(($t)) => ofSyntax t
    | _ => .plain (verbatim s)

/-- Read a type that Lean worked out. -/
partial def Ty.ofExpr (type : Expr) : MetaM Ty := do
  let type := (← instantiateMVars type).consumeMData
  if type.isProp then return .prop
  if type.isArrow then
    let input ← ofExpr type.bindingDomain!
    match ← ofExpr type.bindingBody! with
    | .function inputs result => return .function (input :: inputs) result
    | result => return .function [input] result
  return .plain (← Meta.ppExpr type).pretty

-- === Names with a dot ===

/--
What Lean resolved for a name with a dot. The dot has one of three uses.
- `field`: `x.f` is the field `f` of a structure that has the value `x`.
- `definition`: `x.f` is the definition `f` applied to the value `x`.
- `namespace`: `A.f` is the full name of `f`.
-/
structure Dot where
  use : String
  /-- The name after the dot. -/
  name : String
  /-- The value or the namespace before the dot. -/
  owner : String
  /-- The name of the value's type. -/
  type : String := ""
  /-- The place of the value among the explicit inputs, counted from 1. It need not be first. -/
  input : Nat := 0
  /-- Whether this is the first place that the definition uses the name. -/
  first : Bool := false

/-- What Lean's elaboration establishes about the source of one definition. -/
structure Facts where
  /-- The declaration that a name at a position refers to. -/
  constants : Std.HashMap Nat Name := {}
  /-- How many leading inputs stay with an applied name at a position. -/
  leading : Std.HashMap Nat Nat := {}
  /-- The type of a name that is introduced at a position. -/
  binders : Std.HashMap Nat Ty := {}
  /-- Implicit parameters that are declared around the definition. -/
  implicit : Array (String × Ty) := #[]
  /-- Whether a parameter in square brackets has no name to show. -/
  unnamed : Bool := false
  /-- What Lean resolved for the name with a dot at a position. -/
  dots : Std.HashMap Nat Dot := {}
  /-- Why a name with a dot at a position has no reading. -/
  problems : Std.HashMap Nat String := {}
  /-- The number of explicit parameters before the colon. -/
  explicit : Nat := 0
  /-- Whether a theorem has an assumption before the colon. -/
  assumption : Bool := false

/-- Explain a name with a dot. The explanation is in parentheses, so the name stays as written. -/
def Dot.text (v : Json) (d : Dot) : Except String String := do
  let words ← words v ("dot_" ++ d.use)
  return words.replace "{name}" d.name |>.replace "{owner}" d.owner |>.replace "{type}" d.type

/-- Names, numbers, and functions applied to them are shown as written. -/
partial def checkValue (facts : Facts) (s : Syntax) : Except String Unit := do
  if s.isIdent then
    if isDotted s && !facts.dots.contains (positionOf s) then
      let reason := facts.problems.getD (positionOf s) "Lean did not record what it means"
      throw s!"No approved reading for the dot in {s.getId}: {reason}"
  else if [``Parser.Term.hole, `num, ``Parser.Term.type, ``Parser.Term.sort].any (s.isOfKind ·) then
    return
  -- WHY: Universe levels, as in `A.{u}`, are shown as written.
  else if s.isOfKind ``Parser.Term.explicitUniv then checkValue facts s[0]
  else if s.isOfKind ``Parser.Term.app then
    checkValue facts s[0]
    s[1].getArgs.forM (checkValue facts)
  else match s with
    | `(($a)) => checkValue facts a
    | _ => throw s!"No approved reading for the value {verbatim s}"

/-- Show Lean as written, with an explanation after the first use of each name with a dot. -/
def shown (v : Json) (facts : Facts) (first last : Syntax) (items : Array Syntax) (role : String) :
    Reading := do
  let mut blocks := #[]
  let mut start := first
  let mut text := ""
  for leaf in items.flatMap leaves do
    if text.isEmpty then start := leaf
    text := text ++ leafText leaf
    if let some dot := facts.dots[positionOf leaf]? then
      if dot.first && isDotted leaf then
        blocks := blocks ++ (← span start leaf role text) ++
          #[added (endOf leaf) "explanation" (← dot.text v)]
        text := ""
        continue
    text := text ++ spaceAfter leaf
  if text.isEmpty then return blocks
  return blocks ++ (← span start last role text.trimAsciiEnd.toString)

def value (v : Json) (facts : Facts) (s : Syntax) (role : String := "value") : Reading := do
  checkValue facts s
  shown v facts s s #[s] role

/-- Read "x", "x and y", or "x, y and z" for values. -/
def values (v : Json) (facts : Facts) (items : Array Syntax) (role : String) : Reading := do
  let mut result := #[]
  for h : i in [0:items.size] do
    let blocks ← value v facts items[i] role
    result := result ++ (if i + 1 == items.size && i > 0 then
        blocks.modify 0 fun b => { b with english := "and " ++ b.english }
      else if i + 2 < items.size then closed blocks "," else blocks)
  return result

-- === Function types ===

/-- The approved short names: the key of each name and the type that it is about. -/
def Ty.short? : Ty → Option (String × String)
  | .function [.plain a] .prop => some ("predicate", a)
  | .function [.plain a, .plain b] .prop => if a == b then some ("binary_relation", a) else none
  | .function [t] .prop => match t.short? with
    | some ("binary_relation", a) => some ("relation_predicate", a)
    | _ => none
  | _ => none

def number (n : Nat) : String :=
  #["no", "one", "two", "three", "four", "five", "six"].getD n (toString n)

/-- "one value of type C" or "two binary relations on C". -/
def Ty.counted (v : Json) (n : Nat) (t : Ty) : Except String (Option String) := do
  let many := if n == 1 then "" else "s"
  match t, t.short? with
  | .plain a, _ => return some s!"{number n} {← words v ("type_value" ++ many)} {a}"
  | _, some (key, a) => return some s!"{number n} {← words v (key ++ many)} {a}"
  | .prop, _ => return some s!"{number n} {← words v ("proposition" ++ many)}"
  | _, none => return none

/-- Words for a type that Lean worked out. Square brackets are grouping that Leanguish adds. -/
partial def Ty.text (v : Json) (t : Ty) (outer : Bool := true) : Except String String := do
  if let some (key, a) := t.short? then return s!"{← words v key} {a}"
  match t with
  | .prop => return "Prop"
  | .plain a => return a
  | .function inputs result =>
    let one := fun (t : Ty) => do
      match ← t.counted v 1 with
      | some words => pure words
      | none => pure s!"{number 1} {← words v "type_value"} [{← t.text v false}]"
    let first := inputs.head!
    let takes ← if inputs.length > 1 && inputs.all (· == first) then
        match ← first.counted v inputs.length with
        | some words => pure words
        | none => pure (" and ".intercalate (← inputs.mapM one))
      else pure (" and ".intercalate (← inputs.mapM one))
    let gives ← match result with
      | .prop => words v "type_prop"
      | _ => pure s!"{← words v "type_result"} {← result.text v false}"
    let text := s!"{← words v "type_takes"} {takes} {← words v "type_returns"} {gives}"
    return if outer then "“" ++ text ++ "”" else text

/-- Read a function type that has no approved short name. -/
partial def functionType (v : Json) (s : Syntax) : Reading := do
  let (inputs, marks, result) := arrows s
  let some first := inputs[0]? | throw "Expected a function type"
  let some final := marks.back? | throw "Expected a function type"
  let takes := (← words v "type_takes") ++ " "
  let types := inputs.map Ty.ofSyntax
  let same ← if inputs.size > 1 && types.all (· == types[0]!) then
    types[0]!.counted v inputs.size else pure none
  let mut blocks := #[]
  if let some words := same then
    blocks ← span first (inputs.back?.getD first) "type" (takes ++ words)
  else
    for h : i in [0:inputs.size] do
      let lead := if i == 0 then takes else ""
      if i > 0 then blocks := blocks ++ (← block marks[i - 1]! "symbol" "and")
      if let some words ← types[i]!.counted v 1 then
        blocks := blocks ++ (← block inputs[i] "type" (lead ++ words))
      else match inputs[i] with
        | `(($t)) =>
          let leaf := leaves inputs[i]
          let opening := s!"{lead}{number 1} {← words v "type_value"} ("
          blocks := blocks ++ (← block leaf[0]! "symbol" opening) ++
            (← functionType v t) ++ (← block leaf.back! "symbol" ")")
        | t => throw s!"No approved reading for the type {verbatim t}"
  blocks := blocks ++ (← block final "symbol" (← words v "type_returns"))
  if isProp result then return blocks ++ (← block result "type" (← words v "type_prop"))
  return blocks ++ (← block result "type" ((← words v "type_result") ++ " " ++ verbatim result))

/-- Every named or applied type must be one that can be shown as written. -/
partial def checkType (s : Syntax) : Except String Unit := do
  let (inputs, _, result) := arrows s
  if inputs.isEmpty then
    match s with
    | `(($t)) => checkType t
    | _ => unless isProp s do checkValue {} s
  else
    inputs.forM checkType
    checkType result

/-- Read the type after a colon. `key` gives the words for the colon in its place. -/
def typeOf (v : Json) (facts : Facts) (colon type : Syntax) (key : String) : Reading := do
  let mark ← block colon "symbol" (← words v key)
  if isProp type then return mark ++ (← block type "type" (verbatim type))
  unless type.isOfKind ``Parser.Term.arrow do return mark ++ (← value v facts type "type")
  checkType type
  if let some (short, a) := (Ty.ofSyntax type).short? then
    return mark ++ (← block type "type" s!"{← words v short} {a}")
  return mark ++ quoted (← functionType v type)

-- === Propositions ===

/-- Lean gives an input without a name a marked name of its own. -/
def namedInputs : Expr → Nat
  | .forallE name _ body info =>
    if name.hasMacroScopes then 0 else (if info.isExplicit then 1 else 0) + namedInputs body
  | _ => 0

/--
A Leanguish presentation convention. In `R P x y`, leading functions and relations
stay with the name and the remaining values follow "holds for".

The convention uses the types that the declaration gives its inputs. It applies only when
every function or relation comes before every other value, and the declaration names those
inputs. Otherwise the grouping is unclear, and every input follows "holds for".
A function whose declared type is a type parameter is a value like any other.

`written` is the place of an input that is written before a dot, so it is not in the list.
-/
def leadingInputs (type : Expr) (written : Nat := 0) : MetaM (Nat × Nat) := Meta.withReducible do
  Meta.forallTelescopeReducing type fun inputs _ => do
    let mut isFunction := #[]
    let mut clear := true
    let mut place := 0
    for input in inputs do
      if (← input.fvarId!.getBinderInfo).isExplicit then
        place := place + 1
        if place == written then continue
        let type ← Meta.inferType input
        let shown := (← Meta.whnfR type).isForall
        -- WHY: A name such as `Rel A` can stand for a function type without showing one.
        if shown != (← Meta.withDefault (Meta.whnf type)).isForall then clear := false
        isFunction := isFunction.push shown
    let total := isFunction.size
    let count := (isFunction.toList.takeWhile id).length
    let split := 0 < count && count < total && (isFunction.toList.drop count).all (!·)
    let named := namedInputs type
    let named := if 0 < written && written ≤ named then named - 1 else named
    return (if clear && split && count ≤ named then count else 0, total)

/-- An inherited field is applied to a parent of the value. Return the value itself. -/
partial def withoutParents (env : Environment) (e : Expr) : Expr :=
  match e.getAppFn.constName? with
  | some c => if env.isProjectionFn c && e.getAppNumArgs > 0 then withoutParents env e.appArg! else e
  | none => e

/--
Resolve `x.f`, where Lean recorded the value `x` and elaborated the whole as `term`.
Also return the number of leading inputs and of all inputs that are written after `x.f`.
-/
def resolveValue (s x : Syntax) (value term : Expr) : MetaM (Except String (Dot × Nat × Nat)) := do
  let env ← getEnv
  let term ← instantiateMVars term
  let value ← instantiateMVars value
  let written := s.getId.components
  unless x.getId.components.length == 1 && written.length == 2 do
    return .error "it has more than one dot"
  let some c := term.getAppFn.constName? | return .error "Lean did not resolve it to a name"
  let some typeName := (← Meta.whnfR (← Meta.inferType value)).getAppFn.constName?
    | return .error "the type of the value has no name"
  let info ← getConstInfo c
  let isField := env.isProjectionFn c
  unless isField || info matches .defnInfo _ do
    return .error "the name after the dot is not a field or a definition"
  -- WHY: Lean puts the value in the first explicit input of its type, which need not be first.
  let mut place := 0
  let mut found := 0
  let mut type := info.type
  for arg in term.getAppArgs do
    let .forallE _ domain body binder := type | break
    if binder.isExplicit then
      place := place + 1
      if found == 0 && domain.getAppFn.constName? == some c.getPrefix then
        unless arg == value || withoutParents env arg == value do
          return .error "Lean did not show which input the value is"
        found := place
    type := body
  if found == 0 then return .error "Lean did not show which input the value is"
  let (count, total) ← leadingInputs info.type found
  let name := written.getLast!.toString
  let typeName := (← unresolveNameGlobal typeName).toString
  let dot : Dot := {
    use := if isField then "field" else "definition"
    name := name
    owner := verbatim x
    type := typeName
    input := found }
  return .ok (dot, count, total)

/-- Explain a full name such as `A.f`, which ends the name that Lean resolved. -/
def resolveName (s : Syntax) (resolved : Name) : Except String Dot :=
  if s.getId.isSuffixOf resolved then
    .ok { use := "namespace", name := s.getId.components.getLast!.toString,
          owner := s.getId.getPrefix.toString }
  else .error "Lean resolved it to a different name"

/-- The names that are written with a dot, in the order of the source. -/
def dotted (s : Syntax) : Array Syntax := (leaves s).filter isDotted

partial def applications (s : Syntax) : Array Syntax :=
  (if s.isOfKind ``Parser.Term.app then #[s] else #[]) ++ s.getArgs.flatMap applications

def isTheorem (cmd : Syntax) : Bool := cmd[1].isOfKind ``Parser.Command.theorem

/-- A theorem without its proof. A reading of a statement does not use the proof. -/
def withoutProof (cmd : Syntax) : Syntax :=
  if isTheorem cmd then cmd.setArg 1 (cmd[1].setArg 3 .missing) else cmd

/--
How many inputs come before the colon of a theorem, including those declared around it.
An input after the colon, as in `∀ a, P a`, is part of the statement.
-/
def inputsBeforeColon (state : Frontend.State) (cmd : Syntax) (type : Expr) : IO (Option Nat) := do
  let stated := cmd[1][2][1][1]
  for tree in state.commandState.infoState.trees do
    let found := tree.foldInfo (init := #[]) fun ctx info found => match info with
      | .ofTermInfo t =>
        if positionOf t.stx == positionOf stated && endOf t.stx == endOf stated then
          found.push (ctx, t) else found
      | _ => found
    if let some (ctx, t) := found[0]? then
      let expr ← ctx.runMetaM t.lctx (instantiateMVars t.expr)
      return some (type.getForallBinderNames.length - expr.getForallBinderNames.length)
  return none

/-- Whether a value of a type carries a proof, as a witness does. -/
def carriesProof (type : Expr) : MetaM Bool := do
  let env ← getEnv
  let some s := (← Meta.whnf type).getAppFn.constName? | return false
  unless isStructure env s do return false
  (getStructureFieldsFlattened env s (includeSubobjectFields := false)).anyM fun field => do
    let some projection := getProjFnForField? env s field | return false
    Meta.forallTelescope (← getConstInfo projection).type fun _ result =>
      Meta.isProp result

/--
Whether an input before the colon of a theorem is an assumption.
A proof is one. So is a value that carries a proof, or that the statement never uses.
WHY: A reading that left one of these out would say more than the theorem does.
-/
def isAssumption (params : Array Expr) (stated p : Expr) : MetaM Bool := do
  if ← Meta.isProof p then return true
  if ← carriesProof (← Meta.inferType p) then return true
  unless (← p.fvarId!.getDecl).binderInfo.isExplicit do return false
  if stated.containsFVar p.fvarId! then return false
  return !(← params.anyM fun q => return (← Meta.inferType q).containsFVar p.fvarId!)

/-- Collect the facts that Lean recorded while it elaborated the declaration. -/
def gather (state : Frontend.State) (cmd : Syntax) (name : Name) : IO Facts := do
  let start := positionOf cmd
  let stop := (cmd.getTailPos?.getD 0).byteIdx
  let mut inputs : Std.HashMap Nat Nat := {}
  let mut heads : Std.HashMap Nat Nat := {}
  for a in applications cmd do
    inputs := inputs.insert (positionOf a[0]) a[1].getArgs.size
    heads := heads.insert (positionOf a[0]) (endOf a[0])
  let mut facts : Facts := {}
  let dotNames := (dotted cmd).filter (positionOf · != positionOf cmd[1][1])
  -- The value before each dot, and the whole term that begins with the name.
  let mut before : Std.HashMap Nat TermInfo := {}
  let mut whole : Std.HashMap Nat (ContextInfo × TermInfo) := {}
  -- The namespaces that are open, so that Lean shows names as the author can write them.
  let mut names : Name × List OpenDecl := (.anonymous, [])
  for tree in state.commandState.infoState.trees do
    let found := tree.foldInfo (init := #[]) fun ctx info found => match info with
      | .ofTermInfo t =>
        let p := positionOf t.stx
        let named := t.stx.isIdent || t.stx.isOfKind ``Parser.Term.app
        if named && start ≤ p && p < stop then found.push (ctx, t) else found
      | _ => found
    for (ctx, t) in found do
      names := (ctx.currNamespace, ctx.openDecls)
      let p := positionOf t.stx
      if let some s := dotNames.find? (positionOf · == p) then
        if !t.isBinder && t.stx.isIdent && endOf t.stx < endOf s then before := before.insert p t
        if !t.isBinder && endOf s ≤ endOf t.stx then
          -- WHY: The value is an input of the application that the name begins.
          if endOf s < endOf t.stx || !whole.contains p then whole := whole.insert p (ctx, t)
      unless t.stx.isIdent do continue
      if t.isBinder then
        if t.expr.isFVar then
          let type ← ctx.runMetaM t.lctx do instantiateMVars (← Meta.inferType t.expr)
          unless type.hasExprMVar do
            facts := { facts with
              binders := facts.binders.insert p (← ctx.runMetaM t.lctx (Ty.ofExpr type)) }
      else
        if let some c := t.expr.getAppFn.constName? then
          facts := { facts with constants := facts.constants.insert p c }
        if let some n := if heads[p]? == some (endOf t.stx) then inputs[p]? else none then
          let (count, total) ← ctx.runMetaM t.lctx do
            let head := t.expr.getAppFn
            let type ← match head with
              | .const c _ => pure (← getConstInfo c).type
              | _ => instantiateMVars (← Meta.inferType head)
            leadingInputs type
          if total == n then facts := { facts with leading := facts.leading.insert p count }
  let mut seen : Std.HashSet String := {}
  for s in dotNames do
    let p := positionOf s
    let some (ctx, term) := whole[p]? | continue
    let result ← match before[p]? with
      | some x => ctx.runMetaM term.lctx (resolveValue s x.stx x.expr term.expr)
      | none => pure <| match term.expr.getAppFn.constName? with
        | some c => (resolveName s c).map (·, 0, 0)
        | none => .error "Lean did not resolve it to a name"
    match result with
    | .error reason => facts := { facts with problems := facts.problems.insert p reason }
    | .ok (dot, count, total) =>
      let dot := { dot with first := !seen.contains (verbatim s) }
      seen := seen.insert (verbatim s)
      facts := { facts with dots := facts.dots.insert p dot }
      if dot.input > 0 && inputs[p]? == some total then
        facts := { facts with leading := facts.leading.insert p count }
  let declared := cmd[1][1][0]
  if isDotted declared then
    match resolveName declared name with
    | .ok dot => facts := { facts with dots := facts.dots.insert (positionOf declared) dot }
    | .error _ => pure ()
  let some info := state.commandState.env.find? name | return facts
  let context : Core.Context := {
    fileName := "", fileMap := default, currNamespace := names.1, openDecls := names.2 }
  let bound ← if isTheorem cmd then inputsBeforeColon state cmd info.type else pure none
  let (implicit, unnamed, assumption, explicit) ← Prod.fst <$> Meta.MetaM.toIO (do
    Meta.forallBoundedTelescope info.type bound fun params stated => do
      let mut result := #[]
      let mut unnamed := false
      let mut assumption := false
      let mut explicit := 0
      for p in params do
        let d ← p.fvarId!.getDecl
        if isTheorem cmd then if ← isAssumption params stated p then assumption := true
        if d.binderInfo.isExplicit then explicit := explicit + 1
        unless d.binderInfo.isExplicit do
          if d.userName.hasMacroScopes then unnamed := true
          else result := result.push (d.userName.toString, ← Ty.ofExpr d.type)
      return (result, unnamed, assumption, explicit)) context { env := state.commandState.env }
  -- WHY: The implicit parameters of the definition itself come last, and have their own sentences.
  let own := (cmd[1][2][0].getArgs.filter (·.isOfKind ``Parser.Term.implicitBinder)).flatMap
    (·[1].getArgs)
  let implicit := implicit.extract 0 (implicit.size - own.size)
  let explicit := if isTheorem cmd then explicit else namedInputs info.type
  return { facts with implicit, unnamed, assumption, explicit }

/-- A predicate or relation applied to values: `D x y` reads "D holds for x and y". -/
def application (v : Json) (facts : Facts) (s : Syntax) : Reading := do
  unless s[0].isIdent do throw s!"No approved reading for {verbatim s}"
  checkValue facts s
  let inputs := s[1].getArgs
  let n := facts.leading.getD (positionOf s[0]) 0
  let last := if n == 0 then s[0] else inputs[n - 1]!
  let name ← shown v facts s[0] last (#[s[0]] ++ inputs.extract 0 n) "relation"
  let holds ← words v "holds"
  let name := if name.back?.any (·.role == "explanation") then
      name.push (added (endOf last) "relation" holds)
    else closed name (" " ++ holds)
  return name ++ (← values v facts (inputs.extract n inputs.size) "argument")

def connectives : List (Name × String × String) :=
  [(`«term_∧_», "∧", "and"), (`«term_∨_», "∨", "or"), (`«term_↔_», "↔", "iff"),
    (``Parser.Term.arrow, "→", "implies")]

/-- Quantified names, with their type when the Lean gives one. -/
def binders (v : Json) (facts : Facts) (names typed : Array Syntax) : Reading := do
  unless names.all (·.isIdent) do
    throw "No approved reading for this quantifier"
  let result ← list names "binder"
  match typed with
  | #[] => return result
  | #[colon, type] => return result ++ (← typeOf v facts colon type "type")
  | _ => throw "Unsupported binder type"

/--
The names after `∀`. Braces, as in `∀ {a b : A}`, mark implicit names,
so they have a place but no words.
-/
def quantified (v : Json) (facts : Facts) (names typed : Array Syntax) : Reading := do
  let #[group] := names | binders v facts names typed
  unless group.isOfKind ``Parser.Term.implicitBinder && !group[2].isNone do
    return ← binders v facts names typed
  return (← block group[0] "implicit" "") ++
    (← binders v facts group[1].getArgs group[2].getArgs) ++
    (← block group[3] "implicit" "")

/-- Square brackets are grouping that Leanguish adds, so they match no Lean source. -/
def bracketed (blocks : Array Block) : Array Block :=
  let mark := fun (p : Nat) (text : String) => (⟨"", p, p, "grouping", text⟩ : Block)
  #[mark (blocks[0]?.map (·.startByte) |>.getD 0) "["] ++ blocks ++
    #[mark (blocks.back?.map (·.endByte) |>.getD 0) "]"]

/-- Read a proposition. `quote` is true where a simple statement needs quotation marks. -/
partial def proposition (v : Json) (facts : Facts) (s : Syntax) (quote : Bool := true) :
    Reading := do
  let atom := fun (blocks : Array Block) => if quote then quoted blocks else blocks
  if let some (_, token, key) := connectives.find? (s.isOfKind ·.1) then
    for side in [s[0], s[2]] do
      -- WHY: Lean ranks its connectives, but English does not. Never guess the grouping.
      if connectives.any (fun c => side.isOfKind c.1 && !s.isOfKind c.1) then
        throw "Different connectives are joined without parentheses"
    let mark ← block s[1] "symbol" (← words v key)
    unless s[1].isToken token do throw s!"Missing {token}"
    let right ← proposition v facts s[2]
    let nested := key == "implies" && s[2].isOfKind ``Parser.Term.arrow ||
      s[2].isOfKind ``Parser.Term.forall || s[2].isOfKind `«term∃_,_»
    let left ← proposition v facts s[0]
    -- WHY: English does not show whether a leading "it is not the case that" covers both sides.
    let left := if (key == "iff" || key == "implies") && s[0].isOfKind `«term¬_» then
      bracketed left else left
    return left ++ mark ++ (if nested then bracketed right else right)
  if s.isOfKind ``Parser.Term.forall then
    return (← block s[0] "symbol" (← inside v "forall")) ++
      (← quantified v facts s[1].getArgs (s[2].getArgs.flatMap (·.getArgs))) ++
      (← block s[3] "symbol" (← words v "forall_comma")) ++ (← proposition v facts s[4] false)
  if s.isOfKind `«term∃_,_» then
    let names := s[1][0]
    unless names.isOfKind ``Lean.unbracketedExplicitBinders do
      throw "No approved reading for this quantifier"
    return (← explained v s[0] "exists") ++
      (← binders v facts (names[0].getArgs.map (·[0])) names[1].getArgs) ++
      (← block s[2] "symbol" (← words v "exists_such_that")) ++ (← proposition v facts s[3] false)
  if s.isOfKind ``Parser.Term.app then return atom (← application v facts s)
  match s with
  | `(($p)) =>
    let leaf := leaves s
    return (← block leaf[0]! "symbol" "(") ++ (← proposition v facts p quote) ++
      (← block leaf.back! "symbol" ")")
  | `(¬ $p) => return (← block s[0] "symbol" (← words v "not")) ++ (← proposition v facts p)
  | `($a = $b) =>
    return atom ((← value v facts a) ++ (← block s[1] "symbol" (← words v "eq")) ++ (← value v facts b))
  | `($a ≠ $b) =>
    return atom ((← value v facts a) ++ (← block s[1] "symbol" (← words v "ne")) ++ (← value v facts b))
  | _ => if s.isIdent then return atom (← value v facts s)
    throw s!"No approved reading for {verbatim s}"

-- === Definitions ===

/-- One sentence of a reading. -/
structure Part where
  part : String
  blocks : Array Block

/-- Begin a sentence about one name or several. -/
def subject (v : Json) (names : Array Syntax) (role : String) : Reading := do
  let blocks ← list names role
  if names.size < 2 then return blocks
  let each ← words v "each"
  return blocks.modify 0 fun b => { b with english := each ++ " " ++ b.english }

def subjectText (v : Json) (names : Array String) : Except String String := do
  if names.size < 2 then return names[0]?.getD ""
  let start := ", ".intercalate (names.pop.toList)
  return s!"{← words v "each"} {start} and {names.back?.getD ""}"

/--
Parentheses mark an explicit parameter and braces mark an implicit parameter,
so they have a place but no words.
-/
def input (v : Json) (facts : Facts) (s : Syntax) : Reading := do
  let explicit := s.isOfKind ``Parser.Term.explicitBinder && s[3].isNone
  unless explicit || s.isOfKind ``Parser.Term.implicitBinder do
    throw s!"No approved reading for the input {verbatim s}"
  let mark := if explicit then "explicit" else "implicit"
  let #[colon, type] := s[2].getArgs | throw s!"The input {verbatim s} has no type"
  return (← block s[0] mark "") ++ (← subject v s[1].getArgs "parameter") ++
    (← typeOf v facts colon type "type_sentence") ++ (← block s[s.getNumArgs - 1] mark "")

/-- Read `fun`, saying which inputs it takes or that it ignores them. -/
def function (v : Json) (facts : Facts) (s : Syntax) (count : Nat) : Reading := do
  let f := s[1]
  let names := f[0].getArgs
  unless f.isOfKind ``Parser.Term.basicFun && f[1].isNone && names.size == count do
    throw "No approved reading for this form of `fun`"
  let ignored := names.all (·.isOfKind ``Parser.Term.hole)
  unless ignored || names.all (·.isIdent) do
    throw "No approved reading for a `fun` that names only some of its inputs"
  let inputs ← if ignored then
      let which := match count with
        | 1 => "its input"
        | 2 => "both inputs"
        | n => s!"all {number n} inputs"
      span names[0]! names.back! "binder" s!"{← words v "fun_ignores"} {which}"
    else
      let blocks ← list names "binder"
      let takes ← words v "fun_takes"
      pure (blocks.modify 0 fun b => { b with english := takes ++ " " ++ b.english })
  return (← block s[0] "symbol" (← words v "fun")) ++ inputs ++
    (← block f[2] "symbol" (← words v "fun_arrow")) ++
    (← proposition v facts f[3] (quote := !f[3].isIdent))

/--
Read a `def` or an `abbrev` that names a proposition, a predicate, or a relation.
Both have the same parts. Lean sees through an `abbrev` to its meaning more readily.
-/
def definition (v : Json) (facts : Facts) (cmd : Syntax) : Except String (Array Part) := do
  let d := cmd[1]
  let word ← if d.isOfKind ``Parser.Command.definition then pure "def"
    else if d.isOfKind ``Parser.Command.abbrev then pure "abbrev"
    else throw "Only `def` and `abbrev` are supported"
  unless d[3].isOfKind ``Parser.Command.declValSimple do throw "No approved reading for `where`"
  if facts.unnamed then throw "A parameter of the definition has no name"
  let some spec := d[2][1].getArgs[0]? | throw "The definition does not state its type"
  let (needs, _, result) := arrows spec[1]
  unless isProp result do throw "The definition does not give a proposition"
  let params := d[2][0].getArgs
  let declared ← match facts.dots[positionOf d[1]]? with
    | some dot => pure #[added (endOf d[1][0]) "explanation" (← dot.text v)]
    | none => pure #[]
  let mut parts := #[⟨"name", (← block d[0] "symbol" (← words v word)) ++
    (← block d[1] "name" (verbatim d[1])) ++
    declared⟩]
  for i in params do parts := parts.push ⟨"parameter", ← input v facts i⟩
  let names := (params.filter (·.isOfKind ``Parser.Term.explicitBinder)).flatMap (·[1].getArgs)
  unless names.size == facts.explicit do
    throw "An explicit parameter is declared outside the definition"
  let applied ← block d[1] "applied" (" ".intercalate ((#[d[1]] ++ names).toList.map verbatim))
  parts := parts.push ⟨"result type", applied ++ (← typeOf v facts spec[0] spec[1] "type_sentence")⟩
  let body := d[3][1]
  let meaning ← if needs.isEmpty then proposition v facts body
    else if body.isOfKind ``Parser.Term.fun then function v facts body needs.size
    else value v facts body
  return parts.push ⟨"definition",
    applied ++ (← block d[3][0] "symbol" (← words v "assign_sentence")) ++ meaning⟩

/--
Read the statement of a theorem. The statement comes first, and then the parameters.
The proof is not read. Lean checks the proof, and a reading does not repeat that check.
-/
def statement (v : Json) (facts : Facts) (cmd : Syntax) : Except String (Array Part) := do
  let d := cmd[1]
  if facts.unnamed then throw "A parameter of the theorem has no name"
  if facts.assumption then throw "No approved reading for an assumption before the colon"
  let params := d[2][0].getArgs
  let names := (params.filter (·.isOfKind ``Parser.Term.explicitBinder)).flatMap (·[1].getArgs)
  unless names.size == facts.explicit do
    throw "An explicit parameter is declared outside the theorem"
  let declared ← match facts.dots[positionOf d[1]]? with
    | some dot => pure #[added (endOf d[1][0]) "explanation" (← dot.text v)]
    | none => pure #[]
  let spec := d[2][1]
  let stated := (← block d[0] "symbol" (← words v "theorem")) ++
    (← block d[1] "name" (verbatim d[1])) ++ declared ++
    (← block spec[0] "symbol" (← words v "theorem_states")) ++ (← proposition v facts spec[1])
  return #[⟨"statement", stated⟩] ++ (← params.mapM fun i => return ⟨"parameter", ← input v facts i⟩)

/-- The names in a definition that have no written type. -/
partial def untyped (s : Syntax) : Array Syntax :=
  let here := if s.isOfKind ``Parser.Term.forall && s[2].isNone then s[1].getArgs
    else if s.isOfKind ``Lean.unbracketedExplicitBinders && s[1].isNone then s[0].getArgs.map (·[0])
    else if s.isOfKind ``Parser.Term.basicFun && s[1].isNone then s[0].getArgs
    else #[]
  here.filter (·.isIdent) ++ s.getArgs.flatMap untyped

/-- One sentence for each type, in the order that the types first appear. -/
def typeSentences (v : Json) (items : Array (String × Ty)) : Except String (Array String) := do
  let mut groups : Array (Ty × Array String) := #[]
  for (name, type) in items do
    match groups.findIdx? (·.1 == type) with
    | some i => groups := groups.modify i fun (t, names) =>
        (t, if names.contains name then names else names.push name)
    | none => groups := groups.push (type, #[name])
  groups.mapM fun (type, names) =>
    return s!"{← subjectText v names} {← words v "type_sentence"} {← type.text v}."

/-- The types that Lean worked out for names without a written type. -/
def workedOut (map : FileMap) (facts : Facts) (cmd : Syntax) : Array (String × Ty) :=
  let items := (untyped cmd).filterMap fun s =>
    facts.binders[positionOf s]?.map fun type => (verbatim s, type, s)
  items.map fun (name, type, s) =>
    -- WHY: One name can be introduced twice with different types.
    if items.all fun (n, t, _) => n != name || t == type then (name, type)
    else (s!"{name} (line {(map.toPosition (s.getPos?.getD 0)).line})", type)

/-- A vocabulary entry that a reading needs, with the type that fills its explanation. -/
def term (id : String) (type : String := "") : Json := Json.mkObj [("id", id), ("type", type)]

partial def Ty.terms (t : Ty) : Array Json :=
  let nested := match t with
    | .function inputs result => inputs.toArray.flatMap Ty.terms ++ result.terms
    | .prop => #[term "proposition"]
    | .plain _ => #[]
  nested ++ match t.short? with
    | some (key, a) => #[term key a]
    | none => #[]

/-- The types written after the colons of a definition. -/
partial def written (s : Syntax) : Array Syntax :=
  let here := if s.isOfKind ``Parser.Term.explicitBinder ||
      s.isOfKind ``Parser.Term.implicitBinder then #[s[2][1]]
    else if s.isOfKind ``Parser.Term.typeSpec then #[s[1]]
    else if s.isOfKind ``Lean.unbracketedExplicitBinders && !s[1].isNone then #[s[1][1]]
    else #[]
  here ++ s.getArgs.flatMap written

/-- The implicit parameters in a definition that are written with the type `Type`. -/
def writtenTypes (cmd : Syntax) : Array String :=
  (cmd[1][2][0].getArgs.filter fun p =>
    p.isOfKind ``Parser.Term.implicitBinder && Ty.ofSyntax p[2][1] == .plain "Type").flatMap
    (·[1].getArgs.map verbatim)

def terms (facts : Facts) (cmd : Syntax) (parts : Array Part) (types : Array (String × Ty)) :
    Array Json :=
  let blocks := parts.flatMap (·.blocks)
  let has := fun (role : String) => blocks.any (·.role == role)
  let inDefinition := (parts.filter fun p =>
    p.part == "definition" || p.part == "statement").flatMap (·.blocks)
  let sizes := (applications cmd).filter fun a =>
    facts.constants[positionOf a[0]]? == some ``Fin && a[1].getArgs.size == 1
  -- WHY: The colon of a theorem comes before its statement, which is not a type to explain.
  let typed := if isTheorem cmd then written cmd[1][2][0] ++ written cmd[1][2][1][1] else written cmd
  (typed.flatMap (Ty.terms ∘ Ty.ofSyntax)) ++ types.flatMap (·.2.terms) ++
    sizes.map (fun a => term "fin" (verbatim a[1])) ++
    (facts.implicit.filter (·.2 == .plain "Type")).map (fun (name, _) => term "type" name) ++
    (writtenTypes cmd).map (fun name => term "type" name) ++
    (if facts.implicit.isEmpty && !has "implicit" then #[] else #[term "implicit"]) ++
    (if has "explicit" then #[term "explicit"] else #[]) ++
    (if has "relation" then #[term "holds"] else #[]) ++
    (if inDefinition.any fun b => b.role != "explanation" && b.english.contains '(' then
      #[term "parentheses"] else #[]) ++
    (if has "grouping" then #[term "brackets"] else #[]) ++
    (if has "explanation" then #[term "explanation"] else #[])

/-- What Lean resolved for each name with a dot, so that the reading can be checked. -/
def dotFacts (facts : Facts) (cmd : Syntax) : Array Json :=
  (dotted cmd).filterMap fun s => facts.dots[positionOf s]?.map fun dot =>
    Json.mkObj ([("lean", toJson (verbatim s)), ("startByte", toJson (positionOf s)),
      ("use", toJson dot.use), ("name", toJson dot.name), ("owner", toJson dot.owner)] ++
      if dot.input == 0 then [] else [("type", toJson dot.type), ("input", toJson dot.input)])

partial def declarations (s : Syntax) : Array Syntax :=
  if s.isOfKind ``Parser.Command.declaration then #[s] else s.getArgs.flatMap declarations

/-- Find a declaration by its full name, using the position that Lean recorded for it. -/
def find? (state : Frontend.State) (map : FileMap) (name : Name) : Option Syntax := do
  let env := state.commandState.env
  let ranges ← declRangeExt.find? (level := .exported) env name <|>
    declRangeExt.find? (level := .server) env name
  (state.commands.flatMap declarations).find? fun d =>
    match d[1][1].getPos? with
    | some p => map.toPosition p == ranges.selectionRange.pos
    | none => false

/-- Join the words of one sentence. -/
def finished (blocks : Array Block) : String :=
  sentence (blocks.filter (·.english != "")) |>.replace "[ " "[" |>.replace " ]" "]" |>.replace " ”" "”"

/--
The full name that Lean resolved for each name written in a declaration.
The types of its values are included, so that a reader can follow them too.
-/
def resolved (state : Frontend.State) (cmd : Syntax) : IO (Array (String × String)) := do
  let start := positionOf cmd
  let stop := (cmd.getTailPos?.getD 0).byteIdx
  let mut result := #[]
  for tree in state.commandState.infoState.trees do
    let found := tree.foldInfo (init := #[]) fun ctx info found => match info with
      | .ofTermInfo t =>
        let p := positionOf t.stx
        if t.stx.isIdent && start ≤ p && p < stop then found.push (ctx, t) else found
      | _ => found
    for (ctx, t) in found do
      if let some c := t.expr.getAppFn.constName? then
        result := result.push (verbatim t.stx, c.toString)
      if t.expr.isFVar then
        result := result ++ (← ctx.runMetaM t.lctx do
          let type ← instantiateMVars (← Meta.inferType t.expr)
          type.getUsedConstants.mapM fun c =>
            return ((← unresolveNameGlobal c).toString, c.toString))
  return result.toList.eraseDups.toArray

/-- What a declaration is, using the word that begins it in the source. -/
def kindOf (env : Environment) (name : Name) (cmd : Option Syntax) : String :=
  match cmd.bind fun cmd => (leaves cmd[1][0])[0]? with
  | some word => verbatim word
  | none => if env.isProjectionFn name then "field"
    else if env.find? name matches some (.ctorInfo _) then "constructor" else ""

/--
Read each named definition and theorem statement.
One that cannot be read gives the reason. Any other declaration keeps its source.
-/
def readAll (v : Json) (source : String) (state : Frontend.State) (names : Array String) :
    IO (Array Json) :=
  names.mapM fun (name : String) => do
    let env := state.commandState.env
    let map := source.toFileMap
    let whole? := find? state map name.toName
    let ranges := declRangeExt.find? (level := .exported) env name.toName <|>
      declRangeExt.find? (level := .server) env name.toName
    let shared := [("name", toJson name), ("kind", toJson (kindOf env name.toName whole?)),
      ("line", toJson (ranges.map (·.selectionRange.pos.line) |>.getD 0))]
    let unread := fun (lean reason : String) =>
      Json.mkObj (shared ++ [("status", toJson "unread"), ("lean", toJson lean), ("reason", toJson reason)])
    let names ← match whole? with
      | some cmd => resolved state (withoutProof cmd)
      | none => pure #[]
    let shared := shared ++ [("names", toJson names)]
    -- WHY: A table does not always say which names are definitions, so Lean does.
    if let some info := env.find? name.toName then
      unless (info matches .defnInfo _ | .thmInfo _) && !env.isProjectionFn name.toName do
        let lean := match whole?, ranges with
          | some cmd, _ =>
            String.Pos.Raw.extract source (cmd[1].getPos?.getD 0) (cmd[1].getTailPos?.getD 0)
          | none, some r =>
            String.Pos.Raw.extract source (map.ofPosition r.range.pos) (map.ofPosition r.range.endPos)
          | none, none => ""
        return Json.mkObj (shared ++ [("status", toJson "other"), ("lean", toJson lean)])
    let some whole := whole?
      | return unread "" "Lean did not declare this name in the file"
    let cmd := withoutProof whole
    let proof := if isTheorem whole then
        String.Pos.Raw.extract source (whole[1][3].getPos?.getD 0) (whole[1][3].getTailPos?.getD 0)
      else ""
    let shared := shared ++ [("proof", toJson proof)]
    let start := (cmd[1].getPos?.getD 0)
    let stop := (cmd[1].getTailPos?.getD 0)
    let lean := String.Pos.Raw.extract source start stop
    let facts ← gather state cmd name.toName
    let types := workedOut source.toFileMap facts cmd
    let result : Except String Json := do
      let parts ← if isTheorem cmd then statement v facts cmd else definition v facts cmd
      let parts := parts.map fun p => { p with blocks := finish source p.blocks }
      let sentences := parts.map fun p => finished p.blocks ++ "."
      let json := (parts.zip sentences).map fun (p, text) =>
        Json.mkObj [("part", p.part), ("english", text), ("blocks", toJson p.blocks)]
      return Json.mkObj <| shared ++ [("status", toJson "reading"),
        ("sourceStartByte", toJson start.byteIdx), ("lean", toJson lean),
        ("english", toJson (" ".intercalate sentences.toList)), ("parts", toJson json),
        ("implicit", toJson (← typeSentences v facts.implicit)),
        ("workedOut", toJson (← typeSentences v types)),
        ("dots", toJson (dotFacts facts cmd)),
        ("terms", toJson (terms facts cmd parts types))]
    match result with
    | .ok json => return json
    | .error reason =>
      return Json.mkObj (shared ++ [("status", toJson "unread"), ("lean", toJson lean), ("reason", toJson reason)])

end SE.Leanguish.General
