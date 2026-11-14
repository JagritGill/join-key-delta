# Related work and provenance

Research date: November 14, 2026, before implementation. Searches covered public
repositories and the web for CSV join-cardinality forecasting, duplicate-key row
multiplication, composite-key comparisons, `join-key-delta`, and
`site:github.com/JagritGill`. No defensible exact-name duplicate was found; search
is not proof of name availability or global novelty. The portfolio's record-delta
reconciles JSONL records; this project audits a change to a CSV inner-join predicate.

## Existing tools and substantial overlap

| Primary source | Documented overlap | Deliberate scope here |
| --- | --- | --- |
| [joinwhy README](https://pypi.org/project/joinwhy/) / [repository](https://github.com/giovannyTorres/joinwhy) | Forecasts exact pandas join rows from key counts without joined payloads, diagnoses unmatched/duplicate keys, enforces relationship/expansion constraints; pandas nulls match | Two explicit mapped CSV key definitions, exact string equality and our stated blank rule; pair removal versus source rows losing their final partner |
| [joinspy documentation](https://gillescolling.com/joinspy/articles/joinspy.html) / [repository](https://github.com/gcol33/joinspy) | R pre-join diagnostics with exact full-data counts, high-fanout ranking, wrappers and post-hoc explanations | Offline standard-library CLI; no engine integration or join execution |
| [stat-merge README](https://pypi.org/project/stat-merge/) | Strongest overlap: compares a base key with a suggested composite key and reports row/duplicate-count changes | User supplies the extension; distinguish removed pairs, surviving rows with reduced fanout, newly stranded rows and already-unmatched rows |
| [duck-mcp documentation](https://github.com/lab1702/duck-mcp) | check_join uses grouped counts to forecast result/unmatched rows for a specified DuckDB join | No database/service connection; CSV-only, bounded record-number evidence |
| [pandas.merge documentation](https://pandas.pydata.org/docs/reference/api/pandas.merge.html) | Cardinality validation, match indicators and explicit warning that null keys match | No claim to emulate pandas or a SQL dialect; blank fields never match in an applicable key |

Grouped multiplication and comparison of composite keys are established ideas.
This is not a new join algorithm. The useful workflow is a focused predicate-change
audit with separate pair and source-row consequences and a left-stranding count
guard. The synthetic SKU example has NORTH×2/SOUTH×1 on the left and
NORTH×2/EAST×1 on the right: 9 base pairs become 4, removing 5 pairs while one row
on each side loses every partner. Other groups show unchanged and already-unmatched
rows. Tests compare the aggregate result with direct cartesian definitions.

The comparison is based on published primary descriptions, not an exhaustive
feature audit. Source implementations and fixtures were not read, cloned, run or
copied. Similar tools may provide overlapping behavior; no exclusive-feature or
worldwide-uniqueness claim is made. Selected PyPI descriptions were corroborated
before implementation. No comparator package or service was installed or invoked.

## Implementation and attribution

Original code, fixtures, tests and documentation are independently written with
AI assistance. [Python csv](https://docs.python.org/3/library/csv.html) supplies
parsing, not join analysis. CSV rows are strings; the project explicitly validates
headers, widths and resource bounds. No normalization or type inference is implied.
Routine release practices and previously verified CI action pins follow the
personal portfolio workflow; no old project implementation is copied.
See [third-party notices](../THIRD_PARTY_NOTICES.md) for dependency terms.
