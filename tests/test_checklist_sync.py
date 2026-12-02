#!/usr/bin/env python3
"""Fail if any numbered pattern in SKILL.md has no matching FINAL CHECKLIST line.

A pattern is a heading like `### 26. "X, Not Y" Reversals in Any Form`.
A checklist line is `- [ ] (26) ...` under `## FINAL CHECKLIST`.
Also fails on checklist lines that point at a pattern that doesn't exist,
and on duplicate pattern numbers.

    python3 tests/test_checklist_sync.py
"""
import collections
import pathlib
import re
import sys

SKILL = pathlib.Path(__file__).resolve().parent.parent / "SKILL.md"


def main():
    text = SKILL.read_text()
    if "## FINAL CHECKLIST" not in text:
        print("FAIL: SKILL.md has no '## FINAL CHECKLIST' section")
        return 1
    body, checklist = text.split("## FINAL CHECKLIST", 1)
    checklist = checklist.split("\n## ", 1)[0]

    patterns = [int(n) for n in re.findall(r"^### (\d+)\. ", body, re.M)]
    lines = [int(n) for n in re.findall(r"^- \[ \] \((\d+)\) ", checklist, re.M)]

    errors = []
    dupes = [n for n, c in collections.Counter(patterns).items() if c > 1]
    if dupes:
        errors.append(f"duplicate pattern numbers: {dupes}")
    missing = sorted(set(patterns) - set(lines))
    if missing:
        errors.append(f"patterns with no checklist line: {missing}")
    orphans = sorted(set(lines) - set(patterns))
    if orphans:
        errors.append(f"checklist lines for patterns that don't exist: {orphans}")

    if errors:
        for e in errors:
            print("FAIL:", e)
        return 1
    print(f"PASS: {len(patterns)} patterns, each with a checklist line")
    return 0


if __name__ == "__main__":
    sys.exit(main())
