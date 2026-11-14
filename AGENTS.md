# Working on join-key-delta

Purpose: compare one base CSV inner-join key with an explicit composite extension,
separating pair removal from source rows losing all partners. Never execute a join
or infer a better key. Read [README](README.md), [architecture](docs/architecture.md)
and [related work](docs/related-work.md) before changing semantics.

Map: `input.py` validates mappings and bounded CSV input, then aggregates counts and
record samples; `audit.py` compares groups; `report.py` formats text; `__main__.py`
owns CLI/status handling. Tests contain a direct cartesian oracle and real CLI runs.
`scripts/check_release.py` checks the explicit release inventory and local links.

## Commands

From this folder, CPython 3.13+ with no installs:

```sh
python3 -m join_key_delta examples/left.csv examples/right.csv --base sku item --add region zone
python3 -m join_key_delta examples/left.csv examples/right.csv --base sku item --add region zone --format json
python3 -m join_key_delta --help
python3 -B -m unittest discover -s tests -v
python3.13 -B -m unittest discover -s tests -v
python3 scripts/check_release.py
python3 -m compileall -q join_key_delta tests scripts
```

These expect exit 0. Adding `--max-stranded-left 0` to the example expects exit 1
with a complete report. Input/usage failure expects 2 and no partial report.
No static checker/linter is configured; syntax compilation is not a type check.
Report actual tested runtimes/commands and final-commit CI separately at handoff.

## Invariants and ownership

- Composite matches are a subset of base matches. Pairs removed = before − after.
- Every source row belongs to exactly one outcome: already unmatched, kept with
  unchanged fanout, kept with reduced fanout, or newly stranded. Never add pair
  counts to source-row counts. Blanks in added keys do not make a row already unmatched.
- Keys are tuples of exact strings; empty components never match. No trimming,
  Unicode normalization, null inference, numeric coercion or delimiter concatenation.
- Source record numbers start at 1 after the header, not physical line numbers.
  Ranking uses removed pairs descending then first left/right record numbers.
  Reports omit raw keys, but counts/record numbers are not anonymous.
- Each input is read once into a bounded buffer; aggregation retains key counts
  and up to three earliest records per subgroup, not payload rows or join pairs.
- Semantic fixes need direct cartesian oracle and CLI regressions. Check both
  available Python runtimes, examples, exact README output and release inventory.
- Inspect worktree/catalog and preserve other owners' changes. Synthetic data only;
  no private/employer/customer data, CodeRabbit, paid reviewer, hardware, account,
  credential/security or automation changes. Do not bypass denied operations.
- Before any separately permitted publication inspect exact staged content,
  provenance, secret/private-data patterns and license. Scans are not guarantees.
  Handoff exact commit, tests, limits, actual remote/CI status and pending work.
