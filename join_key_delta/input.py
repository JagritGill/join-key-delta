"""Read one bounded CSV per side; retain only key counts and small record samples."""
import csv
from dataclasses import dataclass, field
import io
import os
from pathlib import Path
import stat

MAX_BYTES = 8 * 1024 * 1024
MAX_ROWS = 50_000
MAX_COLUMNS = 64
MAX_FIELD = 4096
SAMPLE = 3


@dataclass
class Group:
    count: int = 0
    records: list[int] = field(default_factory=list)

    def add(self, record):
        self.count += 1
        if len(self.records) < SAMPLE:
            self.records.append(record)


@dataclass
class Bucket:
    count: int
    first: int
    groups: dict


@dataclass
class Table:
    rows: int
    blank_base: int
    buckets: dict


def validate_mappings(base, added):
    if not isinstance(base, (list, tuple)) or not isinstance(added, (list, tuple)):
        raise ValueError('base and added mappings must be sequences')
    if not base or not added or len(base) + len(added) > 8:
        raise ValueError('require base and added mappings, at most 8 pairs combined')
    pairs = []
    for pair in [*base, *added]:
        if not isinstance(pair, (list, tuple)) or len(pair) != 2:
            raise ValueError('each mapping needs left and right header names')
        if any(not isinstance(x, str) or not 1 <= len(x) <= 128 for x in pair):
            raise ValueError('mapped header names must contain 1–128 characters')
        pairs.append(tuple(pair))
    for side in (0, 1):
        names = [pair[side] for pair in pairs]
        if len(names) != len(set(names)):
            raise ValueError('a column may appear only once per side across mappings')
    return tuple(pairs[:len(base)]), tuple(pairs[len(base):])


def read_table(path, base_names, added_names):
    path = Path(path)
    if not path.is_file():
        raise ValueError('input must be a regular CSV file')
    with path.open('rb') as stream:
        if not stat.S_ISREG(os.fstat(stream.fileno()).st_mode):
            raise ValueError('input must be a regular CSV file')
        data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError('CSV exceeds 8 MiB')
    text = data.decode('utf-8')
    if text.startswith('\ufeff') or '\0' in text:
        raise ValueError('CSV must not contain a leading BOM or NUL')
    reader = csv.reader(io.StringIO(text, newline=''), strict=True)
    header = next(reader, None)
    if not header or len(header) > MAX_COLUMNS or any(not h or len(h) > 128 for h in header):
        raise ValueError('require 1–64 nonempty header names, each at most 128 characters')
    if len(set(header)) != len(header):
        raise ValueError('CSV header names must be unique')
    if any(name not in header for name in (*base_names, *added_names)):
        raise ValueError('a mapped header is missing')
    base_index = [header.index(n) for n in base_names]
    added_index = [header.index(n) for n in added_names]
    table = Table(0, 0, {})
    for number, row in enumerate(reader, 1):
        if number > MAX_ROWS:
            raise ValueError('CSV exceeds 50000 data records')
        if len(row) != len(header):
            raise ValueError(f'CSV data record {number} has the wrong field count')
        if any(len(value) > MAX_FIELD for value in row):
            raise ValueError(f'CSV data record {number} has a field over 4096 characters')
        table.rows += 1
        base_key = tuple(row[i] for i in base_index)
        if '' in base_key:
            table.blank_base += 1
            continue
        added_key = tuple(row[i] for i in added_index)
        # None is a nonmatching extension, not an equality key for blank values.
        if '' in added_key:
            added_key = None
        bucket = table.buckets.get(base_key)
        if bucket is None:
            bucket = table.buckets[base_key] = Bucket(0, number, {})
        bucket.count += 1
        bucket.groups.setdefault(added_key, Group()).add(number)
    return table
