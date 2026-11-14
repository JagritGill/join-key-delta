"""Exact grouped pair counts and source-row outcomes; no join materialization."""
from .input import SAMPLE, read_table, validate_mappings

CATEGORIES = ('kept_unchanged', 'kept_reduced', 'stranded')


def _side(bucket, other):
    counts = dict.fromkeys(CATEGORIES, 0)
    records = {name: [] for name in CATEGORIES}
    for key, group in bucket.groups.items():
        partners = other.groups[key].count if key is not None and key in other.groups else 0
        category = 'stranded' if partners == 0 else ('kept_unchanged' if partners == other.count else 'kept_reduced')
        counts[category] += group.count
        records[category] = sorted(records[category] + group.records)[:SAMPLE]
    return {**counts, 'record_samples': records}


def audit_csv(left_path, right_path, *, base, added, top=5, max_stranded_left=None):
    """Read each path once, compare explicit key tuples, and return a JSON-shaped report.

    Empty fields never match in an applicable key. No type coercion or key values
    in output. Inputs must remain unchanged during the audit.
    """
    base, added = validate_mappings(base, added)
    if type(top) is not int or not 0 <= top <= 20:
        raise ValueError('top must be integer 0–20')
    if max_stranded_left is not None and (type(max_stranded_left) is not int or max_stranded_left < 0):
        raise ValueError('max_stranded_left must be a nonnegative integer or None')
    left = read_table(left_path, [p[0] for p in base], [p[0] for p in added])
    right = read_table(right_path, [p[1] for p in base], [p[1] for p in added])
    totals = {side: {'rows': table.rows, 'already_unmatched': table.rows, **dict.fromkeys(CATEGORIES, 0)}
              for side, table in (('left', left), ('right', right))}
    before = after = 0
    states = dict.fromkeys(('unchanged', 'reduced', 'eliminated'), 0)
    ranked = []
    for key, lb in left.buckets.items():
        rb = right.buckets.get(key)
        if rb is None:
            continue
        coarse = lb.count * rb.count
        refined = sum(group.count * rb.groups[k].count for k, group in lb.groups.items()
                      if k is not None and k in rb.groups)
        removed = coarse - refined
        before += coarse; after += refined
        state = 'unchanged' if removed == 0 else ('eliminated' if refined == 0 else 'reduced')
        states[state] += 1
        sides = {'left': _side(lb, rb), 'right': _side(rb, lb)}
        for side, bucket in (('left', lb), ('right', rb)):
            totals[side]['already_unmatched'] -= bucket.count
            for name in CATEGORIES:
                totals[side][name] += sides[side][name]
        item = {'left_first_record': lb.first, 'right_first_record': rb.first,
                'state': state, 'base_pairs': coarse, 'refined_pairs': refined,
                'removed_pairs': removed, **sides}
        # Keep only the requested evidence, with globally exact totals above.
        ranked.append(item)
        ranked.sort(key=lambda x: (-x['removed_pairs'], x['left_first_record'], x['right_first_record']))
        del ranked[top:]
    matched_buckets = sum(states.values())
    exceeded = max_stranded_left is not None and totals['left']['stranded'] > max_stranded_left
    return {'version': 1, 'blank_rule': 'empty_component_never_matches',
            'base_mappings': [list(pair) for pair in base], 'added_mappings': [list(pair) for pair in added],
            'pairs': {'base': before, 'refined': after, 'removed': before - after},
            'left': totals['left'], 'right': totals['right'], 'matched_buckets': states,
            'evidence': {'ranked_buckets': ranked, 'omitted_buckets': matched_buckets - len(ranked),
                         'record_sample_limit': SAMPLE},
            'guard': {'max_stranded_left': max_stranded_left, 'exceeded': exceeded}}
