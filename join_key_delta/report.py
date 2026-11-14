"""Text output contains counts and record numbers, never raw key values."""


def render(report):
    p = report['pairs']
    lines = ['join-key-delta: blank key components never match',
             f"pairs: base={p['base']} refined={p['refined']} removed={p['removed']}"]
    for side in ('left', 'right'):
        s = report[side]
        lines.append(f"{side}: rows={s['rows']} already_unmatched={s['already_unmatched']} kept_unchanged={s['kept_unchanged']} kept_reduced={s['kept_reduced']} stranded={s['stranded']}")
    b = report['matched_buckets']
    lines.append(f"matched buckets: unchanged={b['unchanged']} reduced={b['reduced']} eliminated={b['eliminated']}")
    for item in report['evidence']['ranked_buckets']:
        lines.append(f"bucket L{item['left_first_record']}/R{item['right_first_record']}: {item['state']} pairs={item['base_pairs']}->{item['refined_pairs']} removed={item['removed_pairs']}")
        for side in ('left', 'right'):
            samples = item[side]['record_samples']
            parts = []
            for name in ('kept_unchanged', 'kept_reduced', 'stranded'):
                refs = ','.join(map(str, samples[name])) or 'none'
                parts.append(f"{name}={item[side][name]} records=[{refs}]")
            lines.append(f"  {side}: " + '; '.join(parts))
    lines.append(f"evidence: omitted_buckets={report['evidence']['omitted_buckets']} sample_limit=3")
    g = report['guard']
    lines.append('left-stranding guard: disabled' if g['max_stranded_left'] is None else
                 f"left-stranding guard: limit={g['max_stranded_left']} exceeded={'yes' if g['exceeded'] else 'no'}")
    return '\n'.join(lines) + '\n'
