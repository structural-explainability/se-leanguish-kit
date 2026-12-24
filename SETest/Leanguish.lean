import SE.Leanguish

open Lean SE.Leanguish

#guard (Jigsaw.readTerm Json.null Syntax.missing).isOk == false
#guard (approved Json.null "symbols" "forall").isOk == false
#guard (approved (Json.mkObj [("symbols", Json.mkObj [("forall", "For all")])]) "symbols" "forall").toOption == some "For all"
#guard (finish "a ∀ b" #[⟨"", 2, 5, "symbol", "For all"⟩])[0]?.map (·.lean) == some "∀"
#guard sentence #[⟨"", 0, 0, "symbol", "For all"⟩, ⟨"", 0, 0, "binder", "pieces"⟩] == "For all pieces"
