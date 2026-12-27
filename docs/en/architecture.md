# Architecture

Lean parses and elaborates source files. The reader matches original syntax
so a bounded quantifier retains its membership symbol.
Python loads the reading tables, invokes Lean,
checks the byte ranges, and assembles the JSON bundle.

## Finding definitions

`se-theory-reference-kit` loads the tables in the `reference` folder.
They list each public Lean name, its source module, and a description.
The kit reads the entries whose `lean_kind` is `def` or `theorem`.
If an entry does not give `lean_kind`, Lean determines what the name is.

Lake identifies the package that has each imported module.
The modules of a repository and its dependencies can share a first name, such as `SE`.

Jigsaw has no `reference/theory-reference.toml`,
so its definitions have their own command path.

## General rules

The rules for repositories use the shape of the Lean and the names in it.
They contain no names or meanings from a particular theory.

- A reading has a sentence for the name, each group of parameters,
  the result type, and the definition.
- A definition's implicit parameters are read in the order that they are written,
  as in `{α : Type u}`.
  They do not appear in the applied name, because a use normally omits them.
- Implicit parameters declared around the definition are listed separately.
- Names, numbers, and functions applied to them appear as written.
- Quotation marks show where a joined statement or a function type begins and ends.
- Different connectives without parentheses are not read,
  because English does not show how they are grouped.
- The types that Lean works out come from Lean's elaboration.
  They are separate from the types that the author wrote.

## Theorem statements

A theorem reads “The theorem X states that …”.
The reading comes from the statement. It does not repeat Lean's check of the proof.

A theorem with an assumption before the colon is listed as unread.
An assumption can be a proof, a value that carries a proof,
or a value that the statement never uses.
A reading without it would say more than the theorem does.

When `¬` begins the left side of `↔` or `→`, square brackets show what it covers.

## Pages

A page keeps three sources apart.

| Row         | Source                        |
| ----------- | ----------------------------- |
| Description | The reference tables          |
| Leanguish   | The approved reading rules    |
| Lean        | The original Lean file        |

The links between names come from what Lean resolved.
They do not come from spelling.

The first page has more, and each part has its own source.

| Part | Source |
| --- | --- |
| Introduction, starting points, highlights | `reference/leanguish.toml` |
| Builds on | Packages of the same organization in `lakefile.toml` |
| Related theories | Other semantic dependencies in `SE_MANIFEST.toml` |
| Descriptions and readings | The same as on every page |

## Parentheses and brackets

A reading uses three conventions.

| Convention                    | Purpose                                 | Role in the blocks |
| ----------------------------- | --------------------------------------- | ------------------ |
| Parentheses                   | Preserve grouping in the original Lean  | `symbol`           |
| Square brackets               | Add logical grouping for readability    | `grouping`         |
| Explanatory parentheticals    | Explain a reading, as “(at least one)”  | `explanation`      |

Parentheses inside a value that is shown as written, such as `(Extend P x y)`,
stay with that value.
Square brackets and explanatory parentheticals match no Lean source.
In the reading tables, `parenthetical` marks the explanatory part of a reading.

### Future enhancement

The separate roles can support two modes.

- Learning mode, the default, includes explanatory parentheticals.
- Compact mode omits explanatory parentheticals.

## Application convention

This is a Leanguish presentation convention.
It does not change the meaning of the Lean, in which every input is a value.

- `Generated P x y` reads “Generated P holds for x and y”.
  `P` is a relation, and `x` and `y` are ordinary values.
- Functions and relations stay with the name when they all come first
  and the declaration names those inputs.
- Otherwise, every input follows “holds for”.
  `Admissible P D E` reads “Admissible holds for P, D and E”.
- The convention uses the types in the declaration.
  If a declaration relates two values of any type `A`,
  the values can be functions or relations and still follow “holds for”.
- If a type has a name that hides a function type, every input follows “holds for”.

The place of the colon in a declaration does not determine
how many inputs a relation has.

## Names with a dot

A name with a dot appears as written, just as other names do.
An explanatory parenthetical follows its first use in a definition.

| Use          | Lean                         | Explanation                                                                                       |
| ------------ | ---------------------------- | ------------------------------------------------------------------------------------------------- |
| `field`      | `dynamics.step`              | (step is a field of dynamics, which is of the type Dynamics)                                      |
| `definition` | `classification.identityRel` | (identityRel is a definition applied to classification, which is of the type Classification)      |
| `namespace`  | `ClassificationValue.prs`    | (prs is a name within the ClassificationValue namespace)                                          |

The use comes from what Lean resolved. It does not come from spelling or capitalization.

- If Lean recorded a value before the dot, the use is `field` or `definition`.
  Otherwise, the whole is a full name.
- Lean puts the value before the dot into the first explicit input of its type,
  which need not be the first input.
  The export records the place of that input,
  and the reading lists only the inputs that are written after the name.
- A name with more than one dot that begins with a value is not read.
- A name after a value that is neither a field nor a definition is not read.

In the export, `dots` lists each name with a dot and what Lean resolved for it.

## Reading tables

The English words are in TOML tables in `src/se_leanguish_kit/readings`.

| Table             | Contents                                        |
| ----------------- | ----------------------------------------------- |
| `symbols.toml`    | Words and memory hooks for Lean symbols         |
| `vocabulary.toml` | Explanations that come before the readings      |
| `jigsaw.toml`     | Words for the Jigsaw predicates and collections |

Lean recognizes the shape of an expression and sets the word order.
The tables supply only the words.

A symbol can read differently in different places,
so an entry names a symbol in one place.
For example, `forall_comma` is the comma after `∀`,
and `exists_comma` is the comma after `∃`.

For a repository, a definition with a missing reading is listed with the reason.
For Jigsaw, a missing reading stops the export.

## Reading and truth

Reading a proposition and establishing its truth are separate operations.
`IsInTheCorrectPosition sunPiece` has the same reading in states `1111` and `0111`.
Lean establishes that it is True in `1111` and False in `0111`.
The export contains readings and does not report truth values.

## Source correspondence

Blocks appear in reading order. A block contains its Lean spelling, role,
English wording, and a half-open UTF-8 byte range in the original source.
Consumers can sort by source position for Lean display and retain the
original array for English display.

## Scope

The Jigsaw command supports selected Four-Piece Board Puzzle definitions
and statements. The repository command supports `def` when it names
a proposition, a predicate, or a relation, and `theorem` when it has no assumption
before the colon.
An arrow in a type and an arrow between propositions have different readings.
