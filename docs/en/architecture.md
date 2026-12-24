# Architecture

Lean parses and elaborates source files. The reader matches original syntax
so a bounded quantifier retains its membership symbol.
Python loads the reading tables and the Jigsaw vocabulary, invokes Lean,
checks the byte ranges, and assembles the JSON bundle.

## Reading tables

The English words are in TOML tables in `src/se_leanguish_kit/readings`.

| Table          | Contents                                        |
| -------------- | ----------------------------------------------- |
| `symbols.toml` | Words and memory hooks for Lean symbols         |
| `jigsaw.toml`  | Words for the Jigsaw predicates and collections |

Lean recognizes the shape of an expression and sets the word order.
The tables supply only the words.

A symbol can read differently in different places,
so an entry names a symbol in one place.
For example, `forall_comma` is the comma after `∀`,
and `exists_comma` is the comma after `∃`.

A missing reading stops the export.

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
and statements. The separate Persistence example distinguishes the arrows
in a relation type from implication. Its wording remains experimental.
