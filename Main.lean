import SE.Leanguish

open Lean SE.Leanguish

/-- Read one Jigsaw definition or its equivalence example. -/
def readJigsaw (v : Json) (source : String) (state : Elab.Frontend.State) (target : String) :
    IO Json := do
  let matchesName := state.commands.filter fun cmd =>
    match cmd with
    | `($[$_doc:docComment]? def $n:ident $[$_:bracketedBinder]* : $_ := $_) => n.getId.toString == target
    | `(example : $_ ↔ ¬ $_ := $_) => target == "@equivalence"
    | _ => false
  let #[cmd] := matchesName | throw (IO.userError s!"Expected one supported definition of {target}")
  let reading := match cmd with
    | `(example : $t := $_) => Jigsaw.readTerm v t
    | _ => Jigsaw.readDef v cmd
  let some start := cmd.getPos? | throw (IO.userError "Missing command start")
  let some stop := cmd.getTailPos? | throw (IO.userError "Missing command end")
  let blocks := finish source (← IO.ofExcept reading)
  return Json.mkObj [("schema", "se-leanguish-1"), ("name", target),
    ("sourceStartByte", toJson start.byteIdx), ("lean", String.Pos.Raw.extract source start stop),
    ("status", "reading"), ("english", sentence blocks), ("blocks", toJson blocks)]

unsafe def main (args : List String) : IO Unit := do
  let (setup, path, target, vocab) ← match args with
    | ["--definitions", path, names, vocab, setup] => pure (some setup, path, names, vocab)
    | [path, target, vocab] => pure (none, path, target, vocab)
    | _ => throw (IO.userError
      "Usage: leanguish FILE NAME VOCAB.json, or leanguish --definitions FILE NAMES.json VOCAB.json SETUP.json")
  initSearchPath (← findSysroot)
  Lean.enableInitializersExecution
  let v ← IO.ofExcept (Json.parse (← IO.FS.readFile vocab))
  let source ← IO.FS.readFile path
  let arts ← match setup with
    | some file => pure (← ModuleSetup.load file).importArts
    | none => pure {}
  let state ← loadSource path source arts
  if setup.isSome then
    let names ← IO.ofExcept (Json.parse (← IO.FS.readFile target) >>= fromJson? (α := Array String))
    IO.println (toJson (← General.readAll v source state names)).compress
  else
    IO.println (← readJigsaw v source state target).compress
