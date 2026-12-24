# Commands

Install uv and the Lean version in `lean-toolchain`.
From the kit root, run the local package before publication.

```shell
uvx --from . se-leanguish-kit --help
uvx --from . se-leanguish-kit --version
uvx --from . se-leanguish-kit tests/jigsaw
```

The command accepts the path to a trusted Jigsaw repository and an optional
`--state` of four bits. The default is `1111`.
The fixture includes only that state. Lean elaboration can execute source code.
Use only trusted input.

The six readings go to standard output as a single JSON object.
An unsupported reading or invalid source stops the export.
