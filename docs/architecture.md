# Architecture and tradeoffs

| File | Responsibility |
| --- | --- |
| [input.py](../join_key_delta/input.py) | Validate mapped columns; read each bounded input once; count composite subgroups and record samples |
| [audit.py](../join_key_delta/audit.py) | Calculate pair changes, per-source-row outcomes, ranked evidence and guard |
| [report.py](../join_key_delta/report.py) | Render text without raw keys or payloads |
| [CLI](../join_key_delta/__main__.py) | Arguments, full report or sanitized input error, exit status |
| [oracle tests](../tests/test_audit.py) | Direct cartesian reference on small inputs and larger aggregate-only case |
| [release check](../scripts/check_release.py) | Exact inventory, local links, syntax/import scope and secret/private-path patterns |

## Count model

For a nonblank base tuple b, let L_b and R_b count its rows. Base inner-join pairs
are the sum of L_b × R_b over shared tuples. Within b, group by the added tuple e.
Refined pairs are the sum of L_(b,e) × R_(b,e) for nonblank e shared by both sides.
The extension only adds predicates, so the refined pair set is a subset of the
original. Empty components never match; no null sentinel is treated as an equal key.

A source row in a shared base bucket originally has the opposite bucket's count
as its partner count. Its refined partner count is the opposite added-subgroup's
count, or zero if its extension contains a blank or is absent. Zero means newly
stranded; a smaller positive count means kept with reduced fanout; equal means
kept unchanged. A row with a blank base key or no opposite base bucket was already
unmatched. These four categories partition each side independently. Two rows on
opposite sides losing their shared pair count as one removed pair, not two.

Bucket state is unchanged if no pairs disappear, reduced if some but not all
disappear, eliminated if all disappear. The left-stranding guard uses only newly
stranded left rows and passes at equality with its limit. It is independent of
the display limit and does not govern already-unmatched rows or right-side losses.

## Storage and ordering

Read each input path once per side into a byte buffer of at most 8 MiB (+1 byte
to detect overflow). Decode UTF-8, parse using Python csv.reader(strict=True),
validate rectangular records and aggregate. Only key tuples, counts and at most
three earliest record numbers per subgroup survive the read; payload columns and
full row lists are not retained in the resulting tables. Parsing still temporarily
holds the bounded raw bytes/text and current CSV record. There is no join-pair list.

Record numbers count data records after the header, so quoted multiline fields do
not increase them. Samples for a category merge each subgroup's earliest three and
keep the three smallest; later members cannot precede those candidates. Evidence
ranking is removed pairs descending, first left record ascending, then first
right record ascending. Keep at most top (0–20) candidates while accumulating exact
global counts; omitted buckets never alter totals or guard results.

Memory is proportional to bounded input bytes and distinct key tuples, with bounded
samples. Aggregation is expected linear in parsed input using Python dictionaries;
evidence selection sorts at most top+1 candidates per matched bucket. Dictionary
hashing and memory overhead are not constant or a hard process-memory guarantee.
Python integers keep pair counts exact, including results above signed 32-bit range.
No performance or production-scale benchmark claim is made.

## Boundaries

The parser accepts Python's comma/double-quote dialect with strict error handling;
this is not full RFC 4180 validation. Unquoted quote characters may be literal.
No dialect sniffing, repair or type inference occurs. CR/LF record endings and
quoted multiline fields follow Python csv behavior. Header-only files are valid;
empty/blank data records, ragged rows, duplicate/empty headers, leading BOM, invalid
UTF-8, NUL and configured resource-limit violations are rejected.

Inputs must be trusted, stable local regular files. Pre-open/file-descriptor checks
do not protect against arbitrary concurrent path replacements or provide an atomic
two-file snapshot. Do not use this as a filesystem sandbox or parser security proof.
Reports omit raw data keys/payloads and file paths, but include mappings, counts and
record references. They can disclose structure and are not anonymous.

No joining, SQL/pandas null emulation, auto-discovery/repair, numeric coercion,
normalization, fuzzy/range matching, outer joins, database/service access or input
rewrites are supported. See [README](../README.md) for commands and exact contracts,
[related work](related-work.md) for comparison limits, and [AGENTS](../AGENTS.md)
for safe maintenance. Syntax compilation is not a static type check.
