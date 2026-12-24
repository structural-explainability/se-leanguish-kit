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

<!-- markdownlint-enable MD024 -->
