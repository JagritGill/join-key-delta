import csv
import itertools
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from join_key_delta import audit_csv


def write(path, rows, header=('key', 'extra')):
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.writer(stream); writer.writerow(header); writer.writerows(rows)


def direct(left, right):
    before = {(i, j) for i, a in enumerate(left, 1) for j, b in enumerate(right, 1)
              if a[0] != '' and a[0] == b[0]}
    after = {(i, j) for i, j in before if left[i-1][1] != '' and left[i-1][1] == right[j-1][1]}
    sides = {}
    for side, rows, index in (('left', left, 0), ('right', right, 1)):
        counts = dict.fromkeys(('already_unmatched', 'kept_unchanged', 'kept_reduced', 'stranded'), 0)
        for number in range(1, len(rows) + 1):
            old = sum(pair[index] == number for pair in before)
            new = sum(pair[index] == number for pair in after)
            category = 'already_unmatched' if old == 0 else ('stranded' if new == 0 else
                       ('kept_unchanged' if new == old else 'kept_reduced'))
            counts[category] += 1
        sides[side] = {'rows': len(rows), **counts}
    return {'base': len(before), 'refined': len(after), 'removed': len(before - after)}, sides, before, after


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.left = Path(self.temp.name)/'left.csv'; self.right = Path(self.temp.name)/'right.csv'

    def run_case(self, left, right, **kwargs):
        write(self.left, left); write(self.right, right)
        return audit_csv(self.left, self.right, base=[('key','key')], added=[('extra','extra')], **kwargs)

    def test_demonstration_pairs_and_source_rows(self):
        r = audit_csv('examples/left.csv', 'examples/right.csv', base=[('sku','item')], added=[('region','zone')])
        self.assertEqual(r['pairs'], {'base':11,'refined':5,'removed':6})
        for side in ('left','right'):
            self.assertEqual(r[side], {'rows':6,'already_unmatched':1,'kept_unchanged':1,'kept_reduced':2,'stranded':2})
        widget, gone, steady = r['evidence']['ranked_buckets']
        self.assertEqual((widget['base_pairs'],widget['refined_pairs'],widget['removed_pairs']), (9,4,5))
        self.assertEqual(widget['left']['record_samples']['stranded'], [3])
        self.assertEqual(widget['right']['record_samples']['stranded'], [3])
        self.assertEqual((gone['state'], steady['state']), ('eliminated','unchanged'))

    def test_blank_extension_strands_but_blank_base_is_already_unmatched(self):
        r = self.run_case([('A',''),('','x'),('B','x')], [('A',''),('','x')])
        self.assertEqual(r['pairs'], {'base':1,'refined':0,'removed':1})
        self.assertEqual(r['left']['stranded'],1); self.assertEqual(r['left']['already_unmatched'],2)
        self.assertEqual(r['right']['stranded'],1); self.assertEqual(r['right']['already_unmatched'],1)

    def test_surviving_rows_can_have_unchanged_fanout_on_one_side_only(self):
        r = self.run_case([('A','x'),('A','y')], [('A','x')])
        self.assertEqual(r['left']['kept_unchanged'],1)
        self.assertEqual(r['right']['kept_reduced'],1)
        self.assertEqual(r['left']['stranded'],1)

    def test_count_guard_is_only_newly_stranded_and_is_inclusive(self):
        left=[('A','x'),('B','x')]; right=[('A','y')]
        self.assertTrue(self.run_case(left,right,max_stranded_left=0)['guard']['exceeded'])
        self.assertFalse(self.run_case(left,right,max_stranded_left=1)['guard']['exceeded'])
        self.assertFalse(self.run_case([('B','x')],right,max_stranded_left=0)['guard']['exceeded'])

    def test_ranking_ties_samples_and_omissions(self):
        left=[('B','x')]*7+[('A','x')]*7; right=[('A','y'),('B','y')]
        r = self.run_case(left,right,top=1)
        bucket = r['evidence']['ranked_buckets'][0]
        self.assertEqual((bucket['left_first_record'],bucket['right_first_record']), (1,2))
        self.assertEqual(bucket['left']['record_samples']['stranded'], [1,2,3])
        self.assertEqual(bucket['left']['stranded'],7)
        self.assertEqual(r['evidence']['omitted_buckets'],1)
        zero=self.run_case(left,right,top=0)
        self.assertEqual(zero['pairs'],r['pairs']); self.assertEqual(zero['left'],r['left'])
        self.assertEqual(zero['evidence']['ranked_buckets'],[])
        self.assertEqual(zero['evidence']['omitted_buckets'],2)

    def test_exact_strings_no_coercion_normalization_or_trim(self):
        r = self.run_case([('01','x'),('1','x'),('é','x'),('e\u0301','x'),(' ','x')],
                          [('1','x'),('e\u0301','x'),(' ','x')])
        self.assertEqual(r['pairs'], {'base':3,'refined':3,'removed':0})
        self.assertEqual(r['left']['already_unmatched'],2)

    def test_multiple_mapped_components_are_tuples(self):
        write(self.left,[('a|b','c','x','y'),('a','b|c','x','z')],('a','b','c','d'))
        write(self.right,[('a','b|c','x','z')],('w','x','y','z'))
        r=audit_csv(self.left,self.right,base=[('a','w'),('b','x')],added=[('c','y'),('d','z')])
        self.assertEqual(r['pairs'],{'base':1,'refined':1,'removed':0})
        self.assertEqual(r['left']['already_unmatched'],1)

    def test_each_file_opened_once_and_raw_keys_not_in_report(self):
        rows=[('SENSITIVE_SYNTHETIC_KEY','PRIVATE_SYNTHETIC_REGION')]*4
        write(self.left,rows); write(self.right,rows)
        original=Path.open; calls=[]
        def opened(path,*args,**kwargs):
            calls.append(path); return original(path,*args,**kwargs)
        with patch.object(Path,'open',opened):
            r=audit_csv(self.left,self.right,base=[('key','key')],added=[('extra','extra')])
        self.assertEqual(calls,[self.left,self.right])
        self.assertNotIn('SENSITIVE_SYNTHETIC',str(r)); self.assertNotIn('PRIVATE_SYNTHETIC',str(r))
        self.assertEqual(r['pairs']['base'],16)

    def test_large_duplicate_group_uses_exact_integer_counts(self):
        r=self.run_case([('A','x')]*50_000,[('A','x')]*50_000)
        self.assertEqual(r['pairs'],{'base':2_500_000_000,'refined':2_500_000_000,'removed':0})
        self.assertEqual(r['left']['kept_unchanged'],50_000)
        self.assertEqual(r['evidence']['ranked_buckets'][0]['left']['record_samples']['kept_unchanged'],[1,2,3])

    def test_cartesian_oracle_961_small_models(self):
        values=[('A','x'),('A','y'),('A',''),('B','x'),('','x')]
        sequences=[()] + list(itertools.product(values,repeat=1)) + list(itertools.product(values,repeat=2))
        checked=0
        for left in sequences:
            for right in sequences:
                r=self.run_case(left,right,top=20)
                pairs,sides,before,after=direct(left,right)
                self.assertEqual(r['pairs'],pairs,(left,right))
                for side in sides: self.assertEqual(r[side],sides[side],(left,right))
                states=dict.fromkeys(('unchanged','reduced','eliminated'),0)
                for bucket in r['evidence']['ranked_buckets']:
                    key=left[bucket['left_first_record']-1][0]
                    old={p for p in before if left[p[0]-1][0]==key}
                    new=old & after
                    self.assertEqual((bucket['base_pairs'],bucket['refined_pairs'],bucket['removed_pairs']),
                                     (len(old),len(new),len(old-new)))
                    state='unchanged' if old==new else ('eliminated' if not new else 'reduced')
                    self.assertEqual(bucket['state'],state); states[state]+=1
                    for side,index,rows in (('left',0,left),('right',1,right)):
                        for category in ('kept_unchanged','kept_reduced','stranded'):
                            expected=[]
                            for n,row in enumerate(rows,1):
                                if row[0]!=key: continue
                                a=sum(p[index]==n for p in old); b=sum(p[index]==n for p in new)
                                actual='stranded' if b==0 else ('kept_unchanged' if b==a else 'kept_reduced')
                                if actual==category: expected.append(n)
                            self.assertEqual(bucket[side][category],len(expected))
                            self.assertEqual(bucket[side]['record_samples'][category],expected[:3])
                self.assertEqual(r['matched_buckets'],states)
                checked+=1
        self.assertEqual(checked,961)


if __name__=='__main__': unittest.main()
