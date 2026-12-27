# Commands

Install uv and the Lean version in `lean-toolchain`.
From the kit root, run the local package before publication.

```shell
uvx --from . se-leanguish-kit --help
uvx --from . se-leanguish-kit --version
uvx --from . se-leanguish-kit tests/jigsaw
```

## Repositories with reference tables

The command accepts the path to a repository
that has `reference/theory-reference.toml`.
The repository must be built first.

```shell
lake build
uvx se-leanguish-kit@latest .
```

The JSON has three lists.

- `vocabulary` explains each term that the readings use.
- `readings` has each definition's Lean, English reading, and description.
  Its `parts` separate the name, parameters, result type, and definition,
  or the statement and parameters of a theorem.
  `dots` has what Lean resolved for each name with a dot.
  `implicit` and `workedOut` have types that the definition does not state.
- `unread` has the definitions and theorems that could not be read, with the reason for each.

## Pages

`--pages` writes one page for each Lean file that has a listed name,
in folders that match the Lean folders.

```shell
lake build
uvx se-leanguish-kit@latest . --pages site/leanguish
```

Open `index.html` in the folder. The pages work without a server.
They list every name in the reference tables, in the order of the Lean file.
A name without a reading shows its description and its Lean.

The command replaces the pages that it writes and does not remove other files.

## Introduction and starting points

A repository can have `reference/leanguish.toml`.
It holds an introduction and the names to read first.
Create it once, then edit it.

```shell
uvx se-leanguish-kit@latest . --scaffold
```

The command never changes a file that exists.

| Entry | Purpose |
| --- | --- |
| `overview.introduction` | Plain text shown first. A blank line starts a new paragraph. |
| `reading.start` | A few names to read first, in order |
| `reading.highlight` | Other names that deserve emphasis |

Each entry is optional, and so is the file.
Names are full Lean names, such as `SE.Persistence.Consistent`.
If a name is not in the reference tables, `--pages` stops,
reports every wrong name, and suggests likely replacements.

The first page also lists what the theory builds on.
That list comes from `lakefile.toml` and `SE_MANIFEST.toml`, not from this file.

## Theory map

The map in the [introduction](introduction.md) is generated.
Run these from the kit root.

```shell
uv run python tools/theory_map.py
uv run python tools/theory_map.py --write
```

The first command compares the page with the theory repositories on GitHub.
The second updates the page. Add `--from FOLDER` to read local copies instead.
A GitHub workflow runs the first command every week, on pull requests,
and when the map or its tool changes.

## Jigsaw

The command accepts the path to a trusted Jigsaw repository and an optional
`--state` of four bits. The default is `1111`.
The fixture includes only that state. Lean elaboration can execute source code.
Use only trusted input.

The six readings go to standard output as a single JSON object.
An unsupported reading or invalid source stops the export.
