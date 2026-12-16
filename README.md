# jsondiff-cli

Compare two JSON documents and print the structural differences with paths.
The tool was written for auditing log archive manifests, where the same
snapshot is exported by two collectors and the open question is which keys
moved, disappeared or changed type.

## Quick start

```console
$ python -m jsondiff.cli a.json b.json --ignore-keys ts,ingested_at
~ archive.entries[0].bytes: 1024 -> 2048
+ archive.entries[2].checksum: 'ab12'
- archive.retention_days: 30
```

Exit codes: `0` when the documents match, `1` when differences were printed,
`2` for unreadable files or invalid JSON.

## How it works

1. Each document is flattened into a map of leaf path to scalar value.
2. Object keys named in `--ignore-keys` are dropped before flattening, at any
   depth, so collector timestamps do not dominate the report.
3. The union of both path sets is walked once: paths present on one side only
   are reported as `+` or `-`, shared paths with unequal values as `~`.

Lists keep their index in the path, so `entries[2].bytes` refers to the third
element of `entries`.

## Options

| Flag | Default | Meaning |
| --- | --- | --- |
| `--ignore-keys KEY[,KEY]` | none | skip these object keys at any depth, repeatable |
| `--format {text,json}` | `text` | marker lines or a JSON report with a summary block |
| `--quiet` | off | suppress the report but keep the exit code |

Run `jsondiff --help` for the generated reference.

## Output format

Text output prints one line per difference. The JSON form keeps the same data
plus per-kind counts:

```json
{
  "summary": {"added": 1, "changed": 1, "removed": 1},
  "changes": [
    {"kind": "changed", "path": "archive.entries[0].bytes", "left": 1024, "right": 2048}
  ]
}
```

## Project layout

- `jsondiff/core.py` flattening, diffing and text rendering
- `jsondiff/cli.py` argument parsing and exit codes
- `tests/test_core.py` unittest coverage for both modules

## Development and tests

```console
python -m unittest discover -s tests -t .
```

## Limitations

Empty objects and empty lists produce no paths, so a container that is emptied
rather than removed is reported through its leaves. Numbers are compared after
JSON parsing, so `1` and `1.0` are equal. License: MIT.
