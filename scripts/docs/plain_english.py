#!/usr/bin/env python3
"""Plain-English check for Markdown prose (guidelines/writing-style.md). Reports, never blocks.

    python scripts/docs/plain_english.py FILE ...          long sentences and words to avoid
    python scripts/docs/plain_english.py --max 25 FILE     sentence limit (default 30 words)

Ignored: YAML front matter, code blocks, inline code (counts as one word), tables, headings, HTML
lines and link targets. Text in double quotes is not checked against the word list (quotes and SAP
message texts stay as they are). A sentence ends at `.`, `?`, `!` or `:` followed by a space.
"""
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

AVOID = {
    "shall": "must / must not / may",
    "is to be": "must be",
    "are to be": "must be",
    "whereby": "split the sentence",
    "thereof": "of it / of them",
    "therein": "in it",
    "herein": "here",
    "prior to": "before",
    "in order to": "to",
    "with regard to": "about",
    "with respect to": "about",
    "utilise": "use",
    "utilize": "use",
    "aforementioned": "this / these",
    "henceforth": "from now on",
    "notwithstanding": "even if / despite",
    "commence": "start",
    "subsequently": "then / later",
    "in the event that": "if",
    "rule of thumb": "simple test",
    "carry out": "do",
}
LIST_ITEM = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")


def paragraphs(text):
    """(first line number, joined prose) for each paragraph or list item."""
    in_front_matter = text.startswith("---\n")
    in_fence = False
    current, start = [], None
    for number, line in enumerate(text.split("\n"), 1):
        stripped = line.strip()
        if in_front_matter:
            if number > 1 and stripped == "---":
                in_front_matter = False
            continue
        if stripped.startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        skip = in_fence or stripped.startswith(("|", "#", "<", ">"))
        if not stripped or skip or (LIST_ITEM.match(line) and current):
            if current:
                yield start, " ".join(current)
            current, start = [], None
            if not stripped or skip:
                continue
        if start is None:
            start = number
        prose = re.sub(r"`[^`]*`", "X", stripped)
        prose = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", prose)
        current.append(LIST_ITEM.sub("", prose).replace("**", ""))
    if current:
        yield start, " ".join(current)


def check(path, max_words):
    findings = []
    for number, paragraph in paragraphs(path.read_text(encoding="utf-8")):
        for sentence in re.split(r"(?<=[.?!:])\s+", paragraph):
            words = re.findall(r"[^\W_][\w'’-]*", sentence)
            if len(words) > max_words:
                findings.append(f"{path}:{number}: {len(words)} words, split it: {sentence[:90]}...")
        unquoted = " " + re.sub(r'"[^"]*"|“[^”]*”', "Q", paragraph).lower() + " "
        for word, instead in AVOID.items():
            if re.search(rf"\b{re.escape(word)}\b", unquoted):
                findings.append(f"{path}:{number}: avoid '{word}', use {instead}")
    return findings


def main(argv):
    max_words = 30
    if "--max" in argv:
        index = argv.index("--max")
        max_words = int(argv[index + 1])
        argv = argv[:index] + argv[index + 2:]
    if not argv:
        print(__doc__)
        return 2
    findings = [f for name in argv for f in check(Path(name), max_words)]
    print("\n".join(findings + [f"Plain English: {len(findings)} finding(s) in {len(argv)} file(s)"]))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
