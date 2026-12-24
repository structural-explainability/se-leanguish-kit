import SE.Leanguish

open Lean SE.Leanguish

unsafe def main (args : List String) : IO Unit := do
  let [path, target, vocab] := args | throw (IO.userError "Usage: leanguish FILE NAME VOCAB.json")
  initSearchPath (← findSysroot)
  Lean.enableInitializersExecution
  let v ← IO.ofExcept (Json.parse (← IO.FS.readFile vocab))
  let source ← IO.FS.readFile path
  let state ← loadSource path source
  let matchesName := state.commands.filter fun cmd =>
    match cmd with
    | `($[$_doc:docComment]? def $n:ident $[$_:bracketedBinder]* : $_ := $_) => n.getId.toString == target
    | `(example : $_ ↔ ¬ $_ := $_) => target == "@equivalence"
    | _ => false
  let #[cmd] := matchesName | throw (IO.userError s!"Expected one supported definition of {target}")
  let reading := if target == "Consistent" then Persistence.readConsistency cmd else match cmd with
    | `(example : $t := $_) => Jigsaw.readTerm v t
    | _ => Jigsaw.readDef v cmd
  let some start := cmd.getPos? | throw (IO.userError "Missing command start")
  let some stop := cmd.getTailPos? | throw (IO.userError "Missing command end")
  let blocks := finish source (← IO.ofExcept reading)
  IO.println (Json.mkObj [("schema", "se-leanguish-1"), ("name", target),
    ("sourceStartByte", toJson start.byteIdx), ("lean", String.Pos.Raw.extract source start stop),
    ("status", if target == "Consistent" then "draft" else "reading"), ("english", sentence blocks), ("blocks", toJson blocks)]).compress
