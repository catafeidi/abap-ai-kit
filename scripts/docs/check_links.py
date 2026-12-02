#!/usr/bin/env python3
"""Finds broken relative links in Markdown files: missing files and missing heading anchors.

    python scripts/docs/check_links.py [ROOT] [--skip PREFIX ...]
        ROOT     default: the current folder
        --skip   path prefixes (relative to ROOT) not to check, e.g. vendored third-party content

A documented folder or file that does not exist is the most common way documentation goes wrong
without anyone noticing; this check makes it visible. It checks Markdown links and paths written as
inline code (`guidelines/abap/rap.md`) whose first folder exists at ROOT or next to the file; such
a path counts from either place. Placeholders (<...>, *, {...}, $VAR, ~) are not checked. External
links (http, mailto) are not fetched. Skipped: .git, node_modules, and files ignored by Git when ROOT is a Git repository.
Exit code 1 when a link is broken, so CI can use it.
"""
import re
import subprocess
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")
FENCE = re.compile(r"^[ \t]*(```|~~~).*?^[ \t]*\1", re.M | re.S)
CODE_PATH = re.compile(r"`([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]*\.[A-Za-z0-9]{1,5})`")
SKIP_PARTS = {".git", "node_modules"}
_anchor_cache = {}


def markdown_files(root):
    try:
        out = subprocess.run(["git", "-C", str(root), "ls-files", "-co", "--exclude-standard", "*.md"],
                             capture_output=True, text=True, check=True, encoding="utf-8").stdout
        return sorted(root / line for line in out.splitlines() if line)
    except (OSError, subprocess.CalledProcessError):
        return sorted(p for p in root.rglob("*.md") if not SKIP_PARTS & set(p.parts))


def anchors(path):
    """Heading slugs (GitHub style) and explicit id attributes of a Markdown file."""
    if path not in _anchor_cache:
        text = FENCE.sub("", path.read_text(encoding="utf-8"))
        found = set(re.findall(r'id="([^"]+)"', text))
        seen = {}
        for heading in re.findall(r"^#{1,6}\s+(.+?)\s*#*\s*$", text, re.M):
            slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
            count = seen.get(slug, 0)
            seen[slug] = count + 1
            found.add(slug if count == 0 else f"{slug}-{count}")
        _anchor_cache[path] = found
    return _anchor_cache[path]


def main(argv):
    skip = []
    if "--skip" in argv:
        index = argv.index("--skip")
        argv, skip = argv[:index], argv[index + 1:]
    root = Path(argv[0] if argv else ".").resolve()
    broken, checked = [], 0
    for source in markdown_files(root):
        if not source.is_file() or source.relative_to(root).as_posix().startswith(tuple(skip)):
            continue
        text = FENCE.sub("", source.read_text(encoding="utf-8"))
        relative = source.relative_to(root).as_posix()
        for code_path in sorted(set(CODE_PATH.findall(text))):
            first = code_path.split("/", 1)[0]
            if first in (".", "..") or not ((root / first).is_dir() or (source.parent / first).is_dir()):
                continue
            checked += 1
            if not ((root / code_path).exists() or (source.parent / code_path).exists()):
                broken.append(f"{relative} -> `{code_path}`  (path in inline code)")
        text = re.sub(r"`[^`\n]*`", "", text)
        for target in LINK.findall(text):
            if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or "<" in target:
                continue
            path_part, _, fragment = target.partition("#")
            checked += 1
            resolved = (source.parent / path_part).resolve() if path_part else source
            if not resolved.exists():
                broken.append(f"{relative} -> {target}")
            elif fragment and resolved.suffix == ".md" and resolved.is_file() \
                    and fragment.lower() not in anchors(resolved):
                broken.append(f"{relative} -> {target}  (anchor does not exist)")
    print(f"Link check: {checked} relative links checked, {len(broken)} broken")
    for line in broken:
        print(f"  BROKEN  {line}")
    return 1 if broken else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
