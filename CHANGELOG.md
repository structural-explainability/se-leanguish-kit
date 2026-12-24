# Changelog

<!-- markdownlint-disable MD024 -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)** and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

### Added

- Lean reader and structured English readings with source positions.
- Python package, command-line interface, and source and wheel builds.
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
uvx pup-clean@latest
uvx pup-clean@latest --delete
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

```shell
./rel.ps1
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

[Unreleased]: https://github.com/structural-explainability/se-leanguish-kit/commits/main/

<!-- markdownlint-enable MD024 -->
