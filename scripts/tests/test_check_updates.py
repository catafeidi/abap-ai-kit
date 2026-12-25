"""Tests for check-updates.py, without network. Run: python scripts/tests/test_check_updates.py"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('check_updates', os.path.join(HERE, '..', 'check-updates.py'))
cu = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cu)

SAMPLE = '''
"args": ["-y", "arc-1@1.11.0"]
npx --yes @abaplint/cli@2.120.67 abaplint.json
UI5_MCP = '@ui5/mcp-server@0.3.2'
GITLEAKS_VERSION=8.30.1
curl -L "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/x.tar.gz"
curl -L https://github.com/owner/tool/releases/download/v2.0.0/tool.tar.gz
      - uses: actions/checkout@v4
1. Install: `/plugin install abap --marketplace albertmink/claude-code-abap` (checked with 0.1.0).
`/plugin install other --marketplace owner/repo` without a version
mail johndoe@example.com, python 3.11, node@22, version 1.2.3, see arc-1@latest
'''

fails = 0


def check(name, got, expected):
    global fails
    fails += got != expected
    print('ok  ' if got == expected else 'FAIL', name, '->', got)


with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, 'sample.sh')
    open(path, 'w', encoding='utf-8').write(SAMPLE)
    pins = {k: sorted(v) for k, v in cu.find_pins([path]).items()}

check('pins found', sorted(pins), [
    ('action', 'actions/checkout'), ('npm', '@abaplint/cli'), ('npm', '@ui5/mcp-server'),
    ('npm', 'arc-1'), ('plugin', 'albertmink/claude-code-abap:abap'), ('release', 'gitleaks/gitleaks'),
    ('release', 'owner/tool')])
check('plugin version', pins[('plugin', 'albertmink/claude-code-abap:abap')], ['0.1.0'])
check('npm version', pins[('npm', 'arc-1')], ['1.11.0'])
check('version from variable', pins[('release', 'gitleaks/gitleaks')], ['8.30.1'])
check('action major', pins[('action', 'actions/checkout')], ['4'])
check('test folders not scanned', any('/tests/' in f.replace(os.sep, '/') for f in cu.kit_files()), False)
check('version order', cu.key('2.120.135') > cu.key('2.120.67'), True)
check('version order equal', cu.key('1.11.0') > cu.key('1.11.0'), False)

# The whole report with the network replaced
cu.npm_latest = lambda name: {'arc-1': ('1.12.0', 'https://example.invalid/arc-1')}.get(name, ('0.0.1', 'x'))
cu.github_latest = lambda repo: ('7.0.0', 'https://example.invalid/' + repo)
cu.plugin_latest = lambda name: ('0.2.0', 'https://example.invalid/commits')
with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, 'sample.sh')
    open(path, 'w', encoding='utf-8').write(SAMPLE)
    cu.kit_files = lambda: [path]
    out = os.path.join(folder, 'report.md')
    sys.argv = ['check-updates.py', '--skip-vendored', '--output', out]
    with contextlib.redirect_stdout(io.StringIO()):
        cu.main()
    report = open(out, encoding='utf-8').read()
check('npm behind reported', '| npm | `arc-1` | 1.11.0 | 1.12.0 |' in report, True)
check('npm current not reported', '`@ui5/mcp-server`' in report, False)
check('action behind reported', '| action | `actions/checkout` | v4 | 7.0.0 |' in report, True)
check('release behind reported', '| release | `gitleaks/gitleaks` | 8.30.1 | 7.0.0 |' in report, False)
check('plugin behind reported', '| plugin | `albertmink/claude-code-abap:abap` | 0.1.0 | 0.2.0 |' in report, True)
check('count', '**4 update(s).**' in report, True)

print('failures:', fails)
raise SystemExit(1 if fails else 0)
