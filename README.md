# join-key-delta

Before adding an equality predicate to a CSV inner join, see **how many pairs
disappear and how many source rows lose their final partner**. Counts alone can
hide the difference: removing five pairs might strand only one row on each side.
This offline standard-library Python tool reads each input once per side, counts
key groups, and compares the original and refined match sets without constructing
either join. It never guesses keys or changes input data.

## Quickstart

CPython 3.13+; no package install. From this folder:

```sh
python3 -m join_key_delta examples/left.csv examples/right.csv --base sku item --add region zone
python3 -m join_key_delta examples/left.csv examples/right.csv --base sku item --add region zone --format json
python3 -m join_key_delta --help
python3 -B -m unittest discover -s tests -v
python3 scripts/check_release.py
```

These commands exit 0. The text example produces:

<!-- example-output:start -->
```text
join-key-delta: blank key components never match
pairs: base=11 refined=5 removed=6
left: rows=6 already_unmatched=1 kept_unchanged=1 kept_reduced=2 stranded=2
right: rows=6 already_unmatched=1 kept_unchanged=1 kept_reduced=2 stranded=2
matched buckets: unchanged=1 reduced=1 eliminated=1
bucket L1/R1: reduced pairs=9->4 removed=5
  left: kept_unchanged=0 records=[none]; kept_reduced=2 records=[1,2]; stranded=1 records=[3]
  right: kept_unchanged=0 records=[none]; kept_reduced=2 records=[1,2]; stranded=1 records=[3]
bucket L6/R6: eliminated pairs=1->0 removed=1
  left: kept_unchanged=0 records=[none]; kept_reduced=0 records=[none]; stranded=1 records=[6]
  right: kept_unchanged=0 records=[none]; kept_reduced=0 records=[none]; stranded=1 records=[6]
bucket L4/R4: unchanged pairs=1->1 removed=0
  left: kept_unchanged=1 records=[4]; kept_reduced=0 records=[none]; stranded=0 records=[none]
  right: kept_unchanged=1 records=[4]; kept_reduced=0 records=[none]; stranded=0 records=[none]
evidence: omitted_buckets=0 sample_limit=3
left-stranding guard: disabled
```
<!-- example-output:end -->

The first SKU group has left NORTH×2/SOUTH×1 and right NORTH×2/EAST×1.
SKU alone produces 9 pairs; adding region keeps 4 and removes 5. Both NORTH rows
on each side still match, with fewer partners; record 3 on each side loses every
partner. A separate GONE group loses its only pair, STEADY stays unchanged, and
the LEFT_ONLY/RIGHT_ONLY rows were unmatched before the change.

## Explicit mappings and blank semantics

`--base LEFT RIGHT` and `--add LEFT RIGHT` are repeatable, each requiring both
header names. At least one of each is required; at most eight mappings combined.
Each column may appear only once per side across all mappings. Different header
names are supported; shell-quote names containing spaces. Repeating an option
adds another tuple component, never a delimiter-concatenated string key.

All fields are exact strings. `01` differs from `1`, spaces are significant, and
Unicode normalization/case folding never occurs. An **empty string component never
matches**, even against another empty string. A whitespace-only field is nonempty.
The blank rule applies separately to the predicates currently being evaluated:

- Blank in a base component: row is already unmatched.
- Valid matched base, blank in an added component: row becomes newly stranded.
- No blank: equality of every mapped component is required.

This is an explicit project rule, not pandas or SQL-dialect emulation. CSV has no
intrinsic typed NULL. No normalization, repair, key discovery or type coercion occurs.

## Pairs, source rows and evidence

`pairs.base`, `pairs.refined` and `pairs.removed` are exact integer pair counts.
For each side, every source row is in exactly one category:

| Category | Meaning |
| --- | --- |
| `already_unmatched` | No partner under the base key |
| `kept_unchanged` | Has partners and the count is unchanged |
| `kept_reduced` | Still has partners but fewer than before |
| `stranded` | Previously matched; now has zero partners |

Those four counts sum to `rows`. Pair removals cannot be added to row losses.
Matched base buckets are `unchanged`, `reduced` (some pairs survive) or `eliminated`.
Already-unmatched buckets are included in global row counts, not the ranked list.

`--top` controls the number of matched buckets shown (default 5, range 0–20),
including unchanged ones if space remains. Rank by removed pairs descending,
then first left record and first right record ascending. Output identifies each
bucket through those record numbers and shows counts plus up to three earliest
records per side/outcome. `omitted_buckets` records truncation. All totals and the
guard remain exact even with `--top 0`. JSON includes the mapping names and all
displayed evidence; text summarizes the same counts and samples.

Record 1 is the first data record **after the header**, not physical line 2.
Quoted multiline fields do not change record numbering. No raw key values,
payload columns or input paths are included in reports. Counts, mapping names
and record references can still reveal information: this is not anonymization.

## CI guard and exits

This example intentionally exits **1**, with a complete report, because two left
rows are newly stranded:

```sh
python3 -m join_key_delta examples/left.csv examples/right.csv --base sku item --add region zone --max-stranded-left 0
```

The nonnegative integer limit is inclusive: `--max-stranded-left 2` passes for the
example. Already-unmatched rows do not consume the allowance. Right-side stranding
and pair removal are reported but do not independently fail this guard.

| Exit | Meaning |
| --- | --- |
| 0 | Complete audit; guard disabled or satisfied; or help |
| 1 | Complete audit; newly stranded left count exceeds the supplied limit |
| 2 | Usage, input or resource-limit failure; no partial report |

## Input limits and API

Each file must be a stable local regular UTF-8 CSV, at most 8 MiB, with 0–50,000
data records, 1–64 uniquely named nonempty headers (up to 128 characters each),
and fields up to 4096 characters. Every data record must have the header's width;
blank data records, duplicate/empty headers, BOM, NUL and invalid UTF-8 are rejected.
Header-only input is valid. Non-key payload columns still undergo width/size checks.

Uses Python's comma/double-quote CSV dialect with `strict=True`; it accepts CR/LF
record endings and quoted multiline fields. This is **not full RFC 4180 validation**;
some unquoted quote characters are literal. No dialect sniffing. Trusted input
paths must remain stable: checks do not secure arbitrary concurrent replacements
or provide an atomic snapshot of both files. Each side is read into a bounded
buffer before aggregation; this is not a streaming constant-memory parser.

```python
from join_key_delta import audit_csv

report = audit_csv("examples/left.csv", "examples/right.csv",
                   base=[("sku", "item")], added=[("region", "zone")],
                   top=5, max_stranded_left=0)
assert report["pairs"] == {"base": 11, "refined": 5, "removed": 6}
assert report["guard"]["exceeded"] is True
```

The API returns a new JSON-shaped dictionary. Invalid arguments/input raise
ValueError (including Unicode errors), csv.Error or OSError; the CLI converts
these into exit 2. Arguments are copied; files are not modified. There is no
network, subprocess or current-clock dependency in the runtime implementation.

## Verification and tradeoffs

Tests include a direct cartesian reference over 961 small models, real CLI exit
behavior, mapped composite keys, blank/Unicode distinctions, quoted multiline CSV,
resource boundaries and exact README output. A 50,000×50,000 duplicate-group case
checks the exact 2,500,000,000 pair count without allocating those pairs.

```sh
python3.13 -B -m unittest discover -s tests -v
python3 -m compileall -q join_key_delta tests scripts
```

Verified locally on CPython 3.13.5 and 3.15.0. No static checker or linter is
configured/installed; syntax compilation is not type checking. [CI](.github/workflows/ci.yml)
is configured for both versions; publication/observed CI status is recorded outside
the release folder. The release scan is a scoped check, not a security/privacy proof.

[Architecture](docs/architecture.md) explains formulas, bounded samples and storage.
Memory grows with input bytes and distinct key groups, not joined pairs. No
performance advantage or production-scale guarantee is claimed. Inner equality
joins only: no outer/fuzzy/range joins, engine integrations, automatic key discovery
or repair. [Related work](docs/related-work.md) acknowledges strong overlap with
stat-merge, joinwhy, joinspy and other tools; no global uniqueness claim.
Original code uses [MIT](LICENSE), with AI assistance disclosed and
[dependency attribution](THIRD_PARTY_NOTICES.md). See [AGENTS](AGENTS.md) for maintenance.
