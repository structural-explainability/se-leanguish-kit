# DECISIONS

<!-- markdownlint-disable MD024 -->

Architectural decisions for `se-leanguish-kit`.

This document records current load-bearing decisions, rationale, and consequences.

---

## LGK-D-0001: Follow the SE Python kit naming convention

### Date recorded

2026-12-23

### Decision

Use `se-leanguish-kit` for the repository, distribution, and console command.
Use `se_leanguish_kit` for the Python import package.
Leanguish is the name of the language.

### Rationale

A predictable mapping lets callers derive the command and import from the repository name.

### Consequences

Hatchling builds the distribution. Hatch VCS derives the version.
The wheel includes the Lean reader sources so uvx can run from outside the repository.

---

## LGK-D-0002: Preserve source syntax

### Date recorded

2026-12-23

### Decision

Use Lean to parse and elaborate the input. Build readings from original syntax.
Keep the English and Lean source correspondence in JSON.

### Rationale

A reader needs to see the notation that the author wrote.
An expanded expression can introduce symbols absent from the source.

### Consequences

The command requires a compatible Lean toolchain.
Unsupported readings fail explicitly.

---

## LGK-D-0003: Keep approved words in tables

### Date recorded

2026-12-24

### Decision

Keep the English words for Lean symbols in this repository,
in TOML tables under `src/se_leanguish_kit/readings`.
Lean recognizes the shape of an expression and sets the word order.

### Rationale

The words ship with the code that uses them.
A reading can be reviewed or changed without editing the Lean reader.

### Consequences

Each entry names one symbol in one place.
A missing reading stops the export.
Puzzle and piece names stay in the Jigsaw repository.

---

## LGK-D-0004: Separate grouping from explanation

### Date recorded

2026-12-26

### Decision

Use parentheses to preserve grouping in the original Lean.
Use square brackets to add logical grouping for readability.
Use explanatory parentheticals, such as “(at least one)”, to explain a reading.
Give each convention its own role in the exported blocks.

### Rationale

Explanatory parentheticals help beginning readers
break up and understand long sentences.
A reader or a program can tell what the author wrote from what Leanguish added.

### Consequences

Explanatory parentheticals are included.
A future enhancement can add a compact mode that omits them.
Learning mode, which includes them, is the default.

---

## LGK-D-0005: Keep the shared introduction and the theory map here

### Date recorded

2026-12-27

### Decision

Keep one introduction for all the theories in `docs/en/introduction.md`.
Generate its map from each repository's `lakefile.toml` and `SE_MANIFEST.toml`.
Keep each repository's own introduction and starting points
in its `reference/leanguish.toml`.

### Rationale

Twelve copies of the same text would drift apart.
What a theory depends on is already stated in its Lake file.
What a theory is for, and what to read first, is stated nowhere else.

### Consequences

An arrow on the map is a Lean package dependency.
A line marked “related” is a relationship that only the manifest declares.
A weekly check reports a map that no longer matches the repositories.
A renamed starting point stops the pages from being built until it is corrected.

<!-- markdownlint-enable MD024 -->
