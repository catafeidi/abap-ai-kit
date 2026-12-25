"""Report which third-party material and pinned versions of the kit are behind their upstream.

Usage:
    python scripts/check-updates.py                    # Markdown report on stdout
    python scripts/check-updates.py --output report.md

Nothing is changed. Checks:
  1. Vendored material (SOURCES.json: Clean ABAP, cheat sheets, skills, UI5 docs): runs
     scripts/update-references.py in report mode. Take changes with `update-references.py --apply`.
  2. npm packages pinned as `<package>@<x.y.z>` (MCP servers, abaplint CLI, ...) in the kit's own
     files, compared with the `latest` tag on registry.npmjs.org.
  3. Tools downloaded from GitHub releases (`github.com/<owner>/<repo>/releases/download/v<x.y.z>`,
     or `v${NAME_VERSION}` with `NAME_VERSION=<x.y.z>` in the same file), compared with the latest
     release.
  4. GitHub Actions (`uses: <owner>/<repo>@v<N>`), compared with the major version of the latest
     release.
  5. Claude Code plugins installed from a GitHub marketplace
     (`plugin install <name> --marketplace <owner>/<repo>`, with `checked with <x.y.z>` on the same
     line), compared with the version in the plugin's `.claude-plugin/plugin.json` on the default
     branch. Plugins have no version pin: the marker is the version the kit was checked with.

Change a pin only after reading the release notes. The weekly workflow
.github/workflows/check-updates.yml runs this and keeps one issue open while something is behind.
In GitHub Actions, set GITHUB_TOKEN for the GitHub API (higher rate limit); the number of updates
is then also written to $GITHUB_OUTPUT as `updates=<N>`.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import urllib.parse
import urllib.request

KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# The kit's own files. skills/ is left out: it holds vendored material (check 1) whose examples
# carry version numbers of their own. Test folders hold sample pins.
SCAN = ['AGENTS.md', 'README.md', 'guidelines', 'rules', 'templates', 'scripts', 'hooks',
        '.devcontainer', '.github', 'claude', 'agents']
EXTENSIONS = ('.md', '.json', '.py', '.sh', '.ps1', '.cmd', '.yml', '.yaml', '')
SEMVER = r'\d+\.\d+\.\d+'
NPM_PIN = re.compile(r'(?<![\w./@-])((?:@[a-z0-9][\w.-]*/)?[a-z0-9][\w.-]*)@(' + SEMVER + r')(?![\w.-])')
RELEASE_URL = re.compile(r'github\.com/([\w.-]+)/([\w.-]+)/releases/download/v?(' + SEMVER + r'|\$\{(\w+)\})')
VERSION_VAR = re.compile(r'^\s*(?:export\s+)?(\w+_VERSION)\s*=\s*["\']?(' + SEMVER + r')', re.M)
ACTION = re.compile(r'uses:\s*([\w.-]+)/([\w.-]+)@v(\d+)\b')
PLUGIN = re.compile(r'plugin install ([\w.-]+) --marketplace ([\w.-]+/[\w.-]+)\b.*?checked with (' + SEMVER + r')')
TIMEOUT = 30


def kit_files():
    for entry in SCAN:
        path = os.path.join(KIT, entry)
        if os.path.isfile(path):
            yield path
        for root, dirs, files in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ('node_modules', '__pycache__', '.git', 'tests')]
            for name in files:
                if os.path.splitext(name)[1] in EXTENSIONS:
                    yield os.path.join(root, name)


def rel(path):
    return os.path.relpath(path, KIT).replace(os.sep, '/')


def find_pins(files):
    """Return {('npm'|'release'|'action'|'plugin', name): {version: [file:line, ...]}}.

    A plugin's name is `<marketplace owner>/<repo>:<plugin>`."""
    pins = {}

    def add(kind, name, version, where):
        pins.setdefault((kind, name), {}).setdefault(version, []).append(where)

    for path in files:
        try:
            text = open(path, encoding='utf-8').read()
        except (UnicodeDecodeError, OSError):
            continue
        variables = dict(VERSION_VAR.findall(text))
        for number, line in enumerate(text.splitlines(), 1):
            where = f'{rel(path)}:{number}'
            for match in RELEASE_URL.finditer(line):
                owner, repo, version, var = match.groups()
                version = variables.get(var) if var else version
                if version:
                    add('release', f'{owner}/{repo}', version, where)
            for owner, repo, major in ACTION.findall(line):
                add('action', f'{owner}/{repo}', major, where)
            for plugin, marketplace, version in PLUGIN.findall(line):
                add('plugin', f'{marketplace}:{plugin}', version, where)
            if 'releases/download' in line or 'uses:' in line:
                continue
            for name, version in NPM_PIN.findall(line):
                add('npm', name, version, where)
    return pins


def get_json(url, github=False):
    headers = {'Accept': 'application/json', 'User-Agent': 'ai-kit-check-updates'}
    token = os.environ.get('GITHUB_TOKEN')
    if github and token:
        headers['Authorization'] = f'Bearer {token}'
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=TIMEOUT) as r:
        return json.load(r)


def npm_latest(name):
    """Latest version and a link to read before updating; None if the name is not an npm package."""
    try:
        data = get_json(f'https://registry.npmjs.org/{urllib.parse.quote(name, safe="@")}/latest')
    except urllib.error.HTTPError as error:
        if error.code == 404:
            return None
        raise
    repo = data.get('repository') or {}
    repo = repo.get('url', '') if isinstance(repo, dict) else repo
    repo = re.sub(r'^git\+|\.git$', '', repo).replace('git://', 'https://').replace('ssh://git@', 'https://')
    link = repo if repo.startswith('https://') else f'https://www.npmjs.com/package/{name}'
    return data['version'], link


def github_latest(repo):
    data = get_json(f'https://api.github.com/repos/{repo}/releases/latest', github=True)
    return data['tag_name'].lstrip('v'), data.get('html_url') or f'https://github.com/{repo}/releases'


def plugin_latest(name):
    """Version of a plugin in its marketplace repository (default branch), and its commit history."""
    repo, plugin = name.split(':', 1)
    raw = f'https://raw.githubusercontent.com/{repo}/HEAD'
    path = '.'
    for entry in get_json(f'{raw}/.claude-plugin/marketplace.json').get('plugins', []):
        if entry.get('name') == plugin and isinstance(entry.get('source'), str):
            path = entry['source']
            break
    path = path.strip('/').removeprefix('./').strip('.')
    manifest = '/'.join(part for part in (raw, path, '.claude-plugin/plugin.json') if part)
    return get_json(manifest)['version'], f'https://github.com/{repo}/commits'


def key(version):
    return tuple(int(part) for part in re.findall(r'\d+', version)[:3])


def vendored():
    """Run update-references.py in report mode: (number of differences, its output)."""
    result = subprocess.run([sys.executable, os.path.join(KIT, 'scripts', 'update-references.py')],
                            capture_output=True, text=True, timeout=900)
    out = (result.stdout + result.stderr).strip()
    match = re.search(r'(\d+) difference\(s\)', out)
    if result.returncode != 0:
        return None, out
    return (int(match.group(1)) if match else 0), out


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--output', help='write the Markdown report to this file as well')
    parser.add_argument('--skip-vendored', action='store_true', help='skip check 1 (no git clones)')
    args = parser.parse_args()

    rows, errors = [], []
    for (kind, name), versions in sorted(find_pins(kit_files()).items()):
        try:
            if kind == 'npm':
                found = npm_latest(name)
                if found is None:
                    continue
            elif kind == 'plugin':
                found = plugin_latest(name)
            else:
                found = github_latest(name)
        except Exception as error:  # network, rate limit, no releases: report, do not fail
            errors.append(f'- `{name}` ({kind}): could not check ({error})')
            continue
        latest, link = found
        for version, places in sorted(versions.items()):
            behind = key(latest)[:1] > key(version)[:1] if kind == 'action' else key(latest) > key(version)
            if behind:
                shown = f'v{version}' if kind == 'action' else version
                rows.append(f'| {kind} | `{name}` | {shown} | {latest} | [release notes]({link}) | '
                            + ', '.join(f'`{p}`' for p in places[:6]) + (' ...' if len(places) > 6 else '') + ' |')

    report = ['# Upstream updates for the kit', '']
    if rows:
        report += ['## Pinned versions', '',
                   'Read the release notes before you change a pin; change every place listed. '
                   'For a plugin, update it, then change the `checked with` version.', '',
                   '| Kind | Name | Kit | Latest | Read first | Where |', '|---|---|---|---|---|---|', *rows, '']
    else:
        report += ['## Pinned versions', '', 'All pinned versions are current.', '']

    differences = 0
    if not args.skip_vendored:
        differences, out = vendored()
        report += ['## Vendored material (SOURCES.json)', '']
        if differences is None:
            errors.append('- `update-references.py` failed; its output is below.')
            differences = 0
        report.append(f'{differences} difference(s). Take them with `python scripts/update-references.py '
                      '--apply`, review `git diff`, then commit.' if differences else 'Up to date.')
        report += ['', '<details><summary>update-references.py</summary>', '', '```', out[-30000:], '```',
                   '', '</details>', '']
    if errors:
        report += ['## Not checked', '', *errors, '']

    updates = len(rows) + differences
    report.append(f'**{updates} update(s).**')
    text = '\n'.join(report) + '\n'
    print(text)
    if args.output:
        with open(args.output, 'w', encoding='utf-8') as handle:
            handle.write(text)
    if os.environ.get('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as handle:
            handle.write(f'updates={updates}\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
