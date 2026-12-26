# SE Leanguish Kit

[![PyPI](https://img.shields.io/pypi/v/se-leanguish-kit?logo=pypi&label=pypi)](https://pypi.org/project/se-leanguish-kit/)
[![Docs Site](https://img.shields.io/badge/docs-site-blue?logo=github)](https://structural-explainability.github.io/se-leanguish-kit/)
[![Repo](https://img.shields.io/badge/repo-GitHub-black?logo=github)](https://github.com/structural-explainability/se-leanguish-kit)
[![uv managed](https://img.shields.io/badge/uv-managed-DE5FE9?logo=uv)](https://docs.astral.sh/uv/)
[![ty type checked](https://img.shields.io/badge/ty-type_checked-DE5FE9)](https://docs.astral.sh/ty/)
[![Zensical docs](https://img.shields.io/badge/Zensical-docs-blue)](https://zensical.org/)
[![License](https://img.shields.io/badge/license-Apache--2.0-blue.svg)](https://github.com/structural-explainability/se-leanguish-kit/blob/main/LICENSE)

[![CI](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/ci-python-zensical.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/ci-python-zensical.yml)
[![Docs-Deploy](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/deploy-zensical.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/deploy-zensical.yml)
[![Release](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/release-pypi.yml/badge.svg)](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/release-pypi.yml)
[![Links](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/links.yml/badge.svg?branch=main)](https://github.com/structural-explainability/se-leanguish-kit/actions/workflows/links.yml)
[![Dependabot](https://img.shields.io/badge/Dependabot-enabled-brightgreen.svg)](https://github.com/structural-explainability/se-leanguish-kit/security)

> Source-linked English readings of formal mathematics.

SE Leanguish Kit generates structured English readings
from supported Lean expressions, preserving the connection
between formal statements and their human-readable meaning.

## Project Goal

Make formal reasoning readable.

## Example: A Lean Proposition

```lean
∀ piece ∈ puzzle.pieces,
  IsInTheCorrectPosition piece
```

## Becomes an English Reading

For all pieces in the puzzle's collection of pieces,
the piece is in the correct position.

## Note: Propositions Can Be True or False

A **proposition** is a statement that can be **True** or **False**.

A reading says what a proposition **means**.

Whether it is True is a separate question.

## Additional Examples

| Lean                                                                | English reading                                                                                                               |
| ------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------- |
| `∃ piece ∈ puzzle.pieces, ¬ IsInTheCorrectPosition piece`           | There exists (at least one) piece in the puzzle's collection of pieces that is not in the correct position                    |
| `IsComplete sunnyDayPuzzle ↔ ¬ AtLeastOnePieceIsOut sunnyDayPuzzle` | “The Sunny Day Puzzle is complete” if and only if it is not the case that “At least one piece is out of the Sunny Day Puzzle” |

## Requirements

- [uv](https://docs.astral.sh/uv/)
- [Lean](https://lean-lang.org/install/)

## Command-line usage

From the root folder of a Lean project that has reference tables,
such as [Persistence Theory](https://github.com/structural-explainability/se-theory-persistence),
run the following commands.

```shell
lake build
uvx se-leanguish-kit@latest --help
uvx se-leanguish-kit@latest --version
uvx se-leanguish-kit@latest .
```

The last command writes the readings as JSON.
Lean can run code in the files it reads,
so use only in trusted projects.

It also reads the puzzle definitions in the
[Puzzle Explorer](https://github.com/structural-explainability/se-explore-jigsaw).

## Supported Lean (Early Version)

This version reads `def` and `abbrev` when they name a proposition, a predicate, or a relation.
It also reads the statement of a `theorem` that has no assumption before the colon.
It reads `∀`, `∃`, `∧`, `∨`, `¬`, `→`, `↔`, `=`, `≠`, `fun`, and names with a dot.
It does not translate arbitrary Lean or proofs.
If a definition or a theorem cannot be read, the kit lists it and says why.

## The Name

Leanguish is “Lean”, “language”, and “English” squished together.

## Authority Manifest

[.accountability/surfaces.toml](https://github.com/structural-explainability/se-leanguish-kit/blob/main/.accountability/surfaces.toml)

## Changelog

[CHANGELOG.md](https://github.com/structural-explainability/se-leanguish-kit/blob/main/CHANGELOG.md)

## Citation

[CITATION.cff](https://github.com/structural-explainability/se-leanguish-kit/blob/main/CITATION.cff)

## Documentation

[SE Leanguish Kit Documentation](https://structural-explainability.github.io/se-leanguish-kit/)

## Documentation Source

[docs/en](https://github.com/structural-explainability/se-leanguish-kit/tree/main/docs/en)

## License

[Apache 2.0](https://github.com/structural-explainability/se-leanguish-kit/blob/main/LICENSE)

## Repository

[se-leanguish-kit](https://github.com/structural-explainability/se-leanguish-kit)

## Repository Manifest

[SE_MANIFEST.toml](https://github.com/structural-explainability/se-leanguish-kit/blob/main/SE_MANIFEST.toml)
