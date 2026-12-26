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

## Jigsaw

The command accepts the path to a trusted Jigsaw repository and an optional
`--state` of four bits. The default is `1111`.
The fixture includes only that state. Lean elaboration can execute source code.
Use only trusted input.

The six readings go to standard output as a single JSON object.
An unsupported reading or invalid source stops the export.
