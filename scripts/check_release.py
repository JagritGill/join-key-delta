"""Inspect this small release inventory; not a comprehensive security scanner."""
import ast
from pathlib import Path
import re
import sys

FILES = {
    '.gitignore', '.github/workflows/ci.yml', 'AGENTS.md', 'README.md', 'LICENSE',
    'THIRD_PARTY_NOTICES.md', 'docs/architecture.md', 'docs/related-work.md',
    'examples/left.csv', 'examples/right.csv', 'join_key_delta/__init__.py',
    'join_key_delta/__main__.py', 'join_key_delta/input.py', 'join_key_delta/audit.py',
    'join_key_delta/report.py', 'scripts/check_release.py', 'tests/test_audit.py',
    'tests/test_cli.py', 'tests/test_input.py', 'tests/test_release.py',
}
RUNTIME_IMPORTS = {'argparse', 'csv', 'dataclasses', 'io', 'json', 'os', 'pathlib', 'stat', 'sys'}
FORBIDDEN = re.compile(
    r'-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{20,}\b|'
    r'\bgithub_pat_[A-Za-z0-9_]{30,}\b|\b(?:AKIA|ASIA)[A-Z0-9]{16}\b|'
    r'\bxox[baprs]-[A-Za-z0-9-]{20,}\b|/(?:Users|home)/[^/\s]+/'
)


def inspect_release(root):
    root = Path(root).resolve()
    found = set()
    pending = [root]
    while pending:
        directory = pending.pop()
        for entry in directory.iterdir():
            if entry.name == '__pycache__' or (directory == root and entry.name in {'.git', 'out', '.DS_Store'}):
                continue
            if entry.is_symlink():
                raise ValueError('symlink in release scope')
            if entry.is_dir():
                pending.append(entry)
            elif entry.is_file():
                found.add(entry.relative_to(root).as_posix())
            else:
                raise ValueError('nonregular release entry')
    if found != FILES:
        raise ValueError('unexpected or missing release file')
    link_count = 0
    for name in sorted(FILES):
        source = (root / name).read_text(encoding='utf-8')
        if '\0' in source or FORBIDDEN.search(source):
            raise ValueError('binary or secret/private-path pattern in ' + name)
        if name.endswith('.md'):
            for target in re.findall(r'\[[^\]]+\]\(([^)\s]+)\)', source):
                if target.startswith(('https://', 'http://', '#')):
                    continue
                path = ((root / name).parent / target.split('#')[0]).resolve()
                if not path.is_relative_to(root) or path.relative_to(root).as_posix() not in FILES:
                    raise ValueError('invalid or out-of-scope local documentation link')
                link_count += 1
        if name.endswith('.py'):
            tree = ast.parse(source, filename=name)
            if name.startswith('join_key_delta/'):
                for node in ast.walk(tree):
                    modules = []
                    if isinstance(node, ast.Import):
                        modules = [alias.name.split('.')[0] for alias in node.names]
                    elif isinstance(node, ast.ImportFrom) and node.level == 0:
                        modules = [(node.module or '').split('.')[0]]
                    if any(module not in RUNTIME_IMPORTS for module in modules):
                        raise ValueError('runtime import needs scope review')
    if not (root / 'LICENSE').read_text().startswith('MIT License\n'):
        raise ValueError('missing expected license')
    return len(FILES), link_count


if __name__ == '__main__':
    try:
        count, links = inspect_release(Path(__file__).resolve().parents[1])
        print(f'PASS: {count} release files; {links} local links; patterns and runtime imports checked')
    except (OSError, ValueError, SyntaxError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
