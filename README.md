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

> Shared Lean and Python tooling for generating structured English readings linked to Lean source.

SE Leanguish Kit uses Lean to parse and elaborate trusted source files.
It links the words of a reading to the Lean that produced them.
Defining a proposition gives it a name. Whether it is True is a separate question.

## Command-line usage

From the repository root with uv and the Lean toolchain installed, run the following commands.

```powershell
uv sync
lake build --wfail
lake test
uv run se-leanguish-kit --help
uv run se-leanguish-kit --version
uv run se-leanguish-kit tests/jigsaw
```

To try the local package through uvx before publication, run the following command.

```powershell
uvx --from . se-leanguish-kit tests/jigsaw
```

The supplied Jigsaw fixture contains both puzzles in state `1111`.
For other states, supply the path to a trusted Jigsaw checkout with generated state files.

```powershell
uv run se-leanguish-kit ..\..\se-explores\se-explore-jigsaw --state 0111
```

## Relationship to other SE projects

| Project | Responsibility |
| --- | --- |
| SE Leanguish Kit | Read supported Lean syntax and export source-linked JSON. |
| SE Explore: Puzzles | Supply puzzle names, pieces, Lean definitions, and decisions. |
| SE Theory: Persistence | Supply the Consistent definition for the experimental reading. |
| Explorers and illuminators | Choose how to display the paired blocks. |

The command reads Jigsaw inputs and writes JSON to standard output.
The Persistence reading is available separately in `examples/persistence.json`.
It is a draft. The kit does not translate arbitrary Lean or proofs.

## Validation

```powershell
uv run pytest
uv run ruff check
uv run ty check
uv run zensical build
uv build
```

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
