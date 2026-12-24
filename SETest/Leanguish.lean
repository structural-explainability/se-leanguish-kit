import SE.Leanguish

open Lean SE.Leanguish

#guard (Jigsaw.readTerm Json.null Syntax.missing).isOk == false
#guard (finish "a ∀ b" #[⟨"", 2, 5, "symbol", "For all"⟩])[0]?.map (·.lean) == some "∀"
#guard sentence #[⟨"", 0, 0, "symbol", "For all"⟩, ⟨"", 0, 0, "binder", "pieces"⟩] == "For all pieces"
