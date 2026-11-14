import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('release','scripts/check_release.py')
release=importlib.util.module_from_spec(spec); spec.loader.exec_module(release)


class ReleaseTests(unittest.TestCase):
    def test_readme_text_and_api(self):
        readme=Path('README.md').read_text()
        expected=re.search(r'<!-- example-output:start -->\n```text\n(.*?)```\n<!-- example-output:end -->',readme,re.S).group(1)
        p=subprocess.run([sys.executable,'-B','-m','join_key_delta','examples/left.csv','examples/right.csv',
                          '--base','sku','item','--add','region','zone'],capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr); self.assertEqual(p.stdout,expected)
        api=re.findall(r'```python\n(.*?)```',readme,re.S); self.assertEqual(len(api),1)
        p=subprocess.run([sys.executable,'-B','-c',api[0]],capture_output=True,text=True,timeout=10)
        self.assertEqual(p.returncode,0,p.stderr)

    def test_inventory_and_links(self):
        files,links=release.inspect_release(Path.cwd())
        self.assertEqual(files,20); self.assertGreaterEqual(links,20)

    def test_release_rejects_unintended_files_patterns_and_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name in release.FILES:
                p=root/name; p.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(name,p)
            extra=root/'unexpected.csv'; extra.write_text('unintended')
            with self.assertRaisesRegex(ValueError,'release file'): release.inspect_release(root)
            extra.unlink()
            readme=(root/'README.md').read_bytes()
            for content in (b'\xff', b'\0', readme+b'\n[outside](../outside.md)',
                            readme+('\ngh'+'p_'+'A'*30).encode()):
                (root/'README.md').write_bytes(content)
                with self.assertRaises(ValueError): release.inspect_release(root)
            (root/'README.md').write_bytes(readme)
            p=root/'join_key_delta/audit.py'; original=p.read_text(); p.write_text(original+'\nimport socket\n')
            with self.assertRaisesRegex(ValueError,'import'): release.inspect_release(root)
            p.write_text(original)
            (root/'LICENSE').unlink(); (root/'LICENSE').symlink_to('README.md')
            with self.assertRaisesRegex(ValueError,'symlink'): release.inspect_release(root)
