# Changelog

<!-- markdownlint-disable MD024 -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)** and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

### Changed

- Updated the shared project files with `pup-up`.
- Docs deployment uses no caches, so that old files are never published.
- The theory map check ignores the spacing that lines up table columns.

### Fixed

- The theory map shows that Structural Explainability also builds on Persistence,
  Structural Assurability, Operational Identity, and Common Ground.

### Planned

- Readings of theorem statements that have an assumption before the colon.
- Readings of structures, inductive types, and definitions that use `where`.
- Readings of `∈`, `∪`, and `⊆` outside a quantifier.

---

## [0.10.0] - 2026-12-27

### Added

- Introduction to the theories, with a map of their dependencies
  and instructions for reading Leanguish pages.
- `tools/theory_map.py` generates the map from the theory repositories
  and reports when it is out of date. A workflow runs the check every week.
- Optional `reference/leanguish.toml` with an introduction, names to read first,
  and names to highlight. A name that the tables do not list is reported.
- `--scaffold` creates that file and never changes one that exists.
- The first page of a repository shows its introduction, starting points,
  highlighted names, and the theories that it builds on.

---

## [0.9.0] - 2026-12-26

### Added

- Readings of `abbrev` when it names a proposition, a predicate, or a relation.
- Readings of `∀` with one group of implicit names, as in `∀ {a b : A}`.
- Readings of theorem statements that have no assumption before the colon.
- Pages for a repository, one for each Lean file, with `--pages FOLDER`.
  They list every name in the reference tables,
  and each listed name in a reading opens its own entry.

---

## [0.8.0] - 2026-12-26

### Added

- Readings of implicit parameters that a definition declares.
- Readings of types that name a universe level, as in `Type u` and `A.{u}`.

### Changed

- Show the types of surrounding implicit parameters with the names
  that are open in the Lean source.

### Fixed

- Read repositories that share a first module name, such as `SE`, with a dependency.
- Find definitions in reference tables that do not give `lean_kind`.
- Ask for `lake build` when Lake reports that a compiled file is not current.

---

## [0.7.0] - 2026-12-26

### Added

- Readings of the public Lean definitions in any repository with reference tables,
  which `se-theory-reference-kit` loads.
- General reading rules for predicates, relations, function types, `fun`,
  `∨`, `→`, `=`, `≠`, and quantifiers without `∈`.
- A vocabulary that explains each term before the readings use it.
- Separate sentences for the name, parameters, result type, and definition.
- Types that Lean works out, from its elaboration.
- Separate roles for original grouping, added grouping, and explanatory parentheticals.
- A convention for reading a name followed by its inputs.
- Readings of names with a dot, as fields, definitions applied to a value,
  and names within a namespace.
- A list of the definitions that cannot be read, with the reason for each.

### Changed

- Read the Persistence `Consistent` definition with the general rules.

---

## [0.6.1] - 2026-12-24

### Added

- Lean reader and structured English readings with source positions.
- Python package, command-line interface, and source and wheel builds.
- Reading tables for Lean symbols and Jigsaw predicates.
- Readings that leave open whether a proposition is True or False.
- Clear errors when Lean is not installed or a reading is missing.
- Draft reading of the Persistence `Consistent` definition.
- Jigsaw and Persistence fixtures and tests.

---

## Notes on versioning and releases

- The project uses **SemVer**.
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible changes
  - **PATCH** - fixes, documentation, tooling
- Versions are driven by git tags.
- Release tags follow the pattern `vX.Y.Z`.

## Release Procedure (Required)

The following procedure applies when preparing a release.

### Task 1. Update release metadata (manual edits)

1.1. `CHANGELOG.md`: add section, move unreleased entries, update links
1.2. `CITATION.cff`: update version and date-released
1.3. `pyproject.toml`: update [tool.hatch] `version.fallback-version`

### Task 2. Set up and Validate

On Windows, tool updates and Markdown checks are recommended.

```shell
git update-git-for-windows
uv self update

npx markdownlint-cli2 --fix

# check complexity; no output is good
uvx radon cc src/se_leanguish_kit -s -a -n C
```

GitHub Actions updates and pinning to specific vx.y.z SHAs are required.
The resulting GitHub configuration requires a security audit.
Informational/ignored and some suppressed are fine.

```shell
uvx gha-tools@latest autoupdate --pin=all -s specific --write .github/workflows
uvx zizmor@latest .github/
```

Release setup follows these checks.
On macOS and Linux, the setup command is `bash sit.sh`.

On Windows, the following command enables running the .ps1 files from the GH repo
in the current terminal.

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
```

```shell
./rel.ps1
uv sync --reinstall-package se-leanguish-kit
./sit.ps1
uvx cffconvert --validate
uvx --with packaging validate-pyproject pyproject.toml
uvx se-manifest-schema validate-manifest --strict
```

After successful validation, the distribution checks are required.

```shell
uv build
uvx twine check dist/*
```

The script must complete successfully before the next step.

### Task 3. Commit, push, and tag

```shell
git add -A
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

The GitHub Actions runs must succeed before tagging.

```shell
git tag vX.Y.Z -m "X.Y.Z"
git push origin vX.Y.Z
```

### Task 4. After tagging, verify tag consistency

```shell
uvx se-manifest-schema check-version --require-tag
```

This check compares the citation version with the pushed Git tag.
It requires the tag to have been pushed.

## Only As Needed (delete a tag)

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

## Links

[Unreleased]: https://github.com/structural-explainability/se-leanguish-kit/compare/v0.10.0...HEAD
[0.10.0]: https://github.com/structural-explainability/se-leanguish-kit/releases/tag/v0.10.0
[0.9.0]: https://github.com/structural-explainability/se-leanguish-kit/releases/tag/v0.9.0
[0.8.0]: https://github.com/structural-explainability/se-leanguish-kit/releases/tag/v0.8.0
[0.7.0]: https://github.com/structural-explainability/se-leanguish-kit/releases/tag/v0.7.0
[0.6.1]: https://github.com/structural-explainability/se-leanguish-kit/releases/tag/v0.6.1

<!-- markdownlint-enable MD024 -->
