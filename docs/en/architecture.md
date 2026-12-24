# Architecture

Lean parses and elaborates source files. The reader matches original syntax
so a bounded quantifier retains its membership symbol.
Python reads the Jigsaw vocabulary, invokes Lean, checks the byte ranges,
and assembles the JSON bundle.

## Reading conventions

| Lean | Reading |
| --- | --- |
| `def` | Define the custom name |
| `:` | of the type |
| `Prop` | proposition (a statement that can be True or False) |
| `:=` | as |
| `∀` | For all |
| `∃` | There exists (at least one) |
| `∈` | in |
| `¬` | not |
| `∧` | and |
| `↔` | exactly when |

## Source correspondence

Blocks appear in reading order. A block contains its Lean spelling, role,
English wording, and a half-open UTF-8 byte range in the original source.
Consumers can sort by source position for Lean display and retain the
original array for English display.

## Scope

The Jigsaw command supports selected Four-Piece Board Puzzle definitions
and statements. The separate Persistence example distinguishes the arrows
in a relation type from implication. Its wording remains experimental.
