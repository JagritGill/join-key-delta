import csv
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from join_key_delta import audit_csv
from join_key_delta.input import read_table, validate_mappings


class InputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name)/'data.csv'

    def read(self,data):
        self.path.write_bytes(data)
        return read_table(self.path,['key'],['extra'])

    def test_header_only_and_quoted_multiline_record_number(self):
        self.assertEqual(self.read(b'key,extra\n').rows,0)
        t=self.read(b'key,extra,note\r\n"a\nb",x,"two\r\nlines"\r\n"a\nb",y,"comma,quote"\r\n')
        b=t.buckets[('a\nb',)]
        self.assertEqual((t.rows,b.count,b.first),(2,2,1))
        self.assertEqual(b.groups[('y',)].records,[2])

    def test_utf8_bom_nul_headers_and_rectangular_input(self):
        cases=[b'',b'key,key\na,b\n',b',extra\na,b\n',b'key,missing\na,b\n',
               b'key,extra\na\n',b'key,extra\na,b,c\n',b'key,extra\n\n',
               b'\xef\xbb\xbfkey,extra\n',b'key,extra\n\xff,x\n',b'key,extra\na,\x00\n',
               b'key,extra\n"unfinished,x\n',b'key,extra\n"x"oops,y\n']
        for data in cases:
            with self.subTest(data=data), self.assertRaises((ValueError,csv.Error)):
                self.read(data)

    def test_resource_boundaries(self):
        with patch('join_key_delta.input.MAX_ROWS',2):
            self.assertEqual(self.read(b'key,extra\na,x\na,x\n').rows,2)
            with self.assertRaisesRegex(ValueError,'records'): self.read(b'key,extra\na,x\na,x\na,x\n')
        data=b'key,extra\na,x\n'
        with patch('join_key_delta.input.MAX_BYTES',len(data)):
            self.assertEqual(self.read(data).rows,1)
            with self.assertRaisesRegex(ValueError,'MiB'): self.read(data+b'\n')
        self.assertEqual(self.read(b'key,extra\n'+b'a'*4096+b',x\n').rows,1)
        with self.assertRaisesRegex(ValueError,'4096'): self.read(b'key,extra\n'+b'a'*4097+b',x\n')
        with self.assertRaisesRegex(ValueError,'header'): self.read((('x'*129)+',extra\n').encode())
        with self.assertRaisesRegex(ValueError,'header'): self.read((','.join('h'+str(i) for i in range(65))+'\n').encode())

    def test_mapping_validation(self):
        for base,added in [([], [('x','y')]),([('a','b')],[]),(['ab'],[('x','y')]),
                           ([('a','b')],[('a','y')]),([('a','b')],[('x','b')]),
                           ([('','b')],[('x','y')]),([('a',None)],[('x','y')]),
                           ('ab',[('x','y')]),([('a','b')], [('x'+str(i),'y'+str(i)) for i in range(8)])]:
            with self.subTest(base=base,added=added),self.assertRaises(ValueError): validate_mappings(base,added)
        base=[['a','b']]; added=[['c','d']]; result=validate_mappings(base,added)
        base[0][0]='changed'; self.assertEqual(result, ((('a','b'),),(('c','d'),)))

    def test_options_rejected_before_io(self):
        for kwargs in ({'top':True},{'top':21},{'top':-1},{'top':1.5},
                       {'max_stranded_left':False},{'max_stranded_left':-1},{'max_stranded_left':0.5}):
            with self.subTest(kwargs=kwargs),self.assertRaises(ValueError):
                audit_csv('not-read','not-read',base=[('a','b')],added=[('c','d')],**kwargs)

    def test_missing_or_nonregular_file(self):
        with self.assertRaises(ValueError): read_table(self.path,['key'],['extra'])
        with self.assertRaises(ValueError): read_table(Path(self.temp.name),['key'],['extra'])
