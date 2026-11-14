import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

CMD=[sys.executable,'-B','-m','join_key_delta']
EXAMPLE=['examples/left.csv','examples/right.csv','--base','sku','item','--add','region','zone']


class CliTests(unittest.TestCase):
    def run_cli(self,*args):
        return subprocess.run(CMD+list(args),capture_output=True,text=True,timeout=10)

    def test_text_json_and_guard_status(self):
        text=self.run_cli(*EXAMPLE); self.assertEqual(text.returncode,0,text.stderr)
        self.assertIn('pairs: base=11 refined=5 removed=6',text.stdout)
        for limit,status in ((0,1),(1,1),(2,0)):
            p=self.run_cli(*EXAMPLE,'--format','json','--max-stranded-left',str(limit))
            self.assertEqual(p.returncode,status,p.stderr)
            r=json.loads(p.stdout); self.assertEqual(r['guard']['exceeded'],status==1)
        self.assertNotIn('WIDGET',text.stdout); self.assertNotIn('NORTH',text.stdout)

    def test_bad_input_no_partial_report_or_raw_value_echo(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'input.csv'
            for data in (b'\xff',b'sku,region\nSECRET_PRIVATE_VALUE\n',b'sku,region\n"unterminated,x\n'):
                path.write_bytes(data)
                p=self.run_cli(str(path),'examples/right.csv','--base','sku','item','--add','region','zone')
                self.assertEqual(p.returncode,2,p.stderr); self.assertEqual(p.stdout,'')
                self.assertNotIn('SECRET_PRIVATE_VALUE',p.stderr); self.assertNotIn(str(path),p.stderr)

    def test_help_usage_and_invalid_guard(self):
        self.assertEqual(self.run_cli('--help').returncode,0)
        for args in ([],EXAMPLE+['--top','21'],EXAMPLE+['--max-stranded-left','-1'],EXAMPLE+['--format','yaml']):
            p=self.run_cli(*args); self.assertEqual(p.returncode,2); self.assertEqual(p.stdout,'')

    def test_repeatable_mappings(self):
        with tempfile.TemporaryDirectory() as tmp:
            left=Path(tmp)/'left.csv'; right=Path(tmp)/'right.csv'
            left.write_text('a,b,c,d\n1,2,3,4\n'); right.write_text('w,x,y,z\n1,2,3,5\n')
            p=self.run_cli(str(left),str(right),'--base','a','w','--base','b','x',
                           '--add','c','y','--add','d','z','--format','json')
            self.assertEqual(p.returncode,0,p.stderr)
            self.assertEqual(json.loads(p.stdout)['pairs'],{'base':1,'refined':0,'removed':1})
