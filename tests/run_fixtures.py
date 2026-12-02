#!/usr/bin/env python3
"""Run the humanizer skill on every fixture and check the output.

    python3 tests/run_fixtures.py              # run the skill via `claude -p` on each before.md
    python3 tests/run_fixtures.py --golden     # check the hand-written after.md files only (no model)
    python3 tests/run_fixtures.py --only 05    # one fixture (prefix match)
    python3 tests/run_fixtures.py --model sonnet
    python3 tests/run_fixtures.py --recheck    # re-score saved tests/out replies after editing checks.py

Fails (exit 1) if, in any output:
  - a banned pattern survives (tests/checks.py BANNED, CTA/slogan endings, headings by mode)
  - there is a bracketed marker or placeholder
  - anything political appears (references/beliefs.md)
  - a living-aloha piece uses "I", has a subheading or runs past 500 words
  - more than three consecutive sentences fall within 3 words of each other in length
  - a number, link or quotation appears that is not in the input

Live outputs are saved to tests/out/<fixture>.md (gitignored).
"""
import argparse
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parent.parent
FIX = ROOT / "tests" / "fixtures"
OUT = ROOT / "tests" / "out"
sys.path.insert(0, str(ROOT / "tests"))
import checks  # noqa: E402


def system_prompt(brand):
    """SKILL.md plus the files it loads, since the headless run has no file tools."""
    skill = (ROOT / "SKILL.md").read_text()
    files = ["references/beliefs.md", f"references/voice-{brand}.md"]
    out = "You are running the humanizer skill below. Follow it exactly.\n\n" f"<skill>\n{skill}\n</skill>\n"
    for f in files:
        out += f"\n<file path=\"{f}\">\n{(ROOT / f).read_text()}\n</file>\n"
    return out


def run_skill(before, mode, brand, model):
    prompt = f"Brand: {brand}\nMode: {mode}\n\nRewrite this text:\n\n{before}"
    cmd = ["claude", "-p", "--system-prompt", system_prompt(brand), "--tools", "",
           "--strict-mcp-config", "--no-session-persistence", "--output-format", "text"]
    if model:
        cmd += ["--model", model]
    # Run outside any repo so project hooks and CLAUDE.md files don't apply.
    with tempfile.TemporaryDirectory() as tmp:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, cwd=tmp, timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"claude exited {r.returncode}: {r.stderr[-500:]}")
    return r.stdout


def extract_text(reply):
    m = re.search(r"^##\s*Rewritten text\s*$(.*?)(?=^##\s*Changes made\s*$)", reply, re.M | re.S | re.I)
    if not m:
        raise ValueError("reply has no '## Rewritten text' ... '## Changes made' section")
    return m.group(1).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--golden", action="store_true", help="check after.md files, no model calls")
    ap.add_argument("--only", help="run fixtures whose name starts with this")
    ap.add_argument("--model", help="model for claude -p")
    ap.add_argument("--recheck", action="store_true", help="re-score saved tests/out replies, no model calls")
    args = ap.parse_args()

    index = json.loads((FIX / "index.json").read_text())
    total_fail = 0
    OUT.mkdir(exist_ok=True)
    for name, meta in index.items():
        if args.only and not name.startswith(args.only):
            continue
        before = (FIX / name / "before.md").read_text().strip()
        mode = meta["mode"]
        brand = meta.get("brand", "capital-control")
        if args.golden:
            text = (FIX / name / "after.md").read_text().strip()
        else:
            try:
                saved = OUT / f"{name}.md"
                if args.recheck:
                    if not saved.exists():
                        raise FileNotFoundError(f"no saved reply at {saved}")
                    reply = saved.read_text()
                else:
                    reply = run_skill(before, mode, brand, args.model)
                    saved.write_text(reply)
                text = extract_text(reply)
            except Exception as e:  # noqa: BLE001
                print(f"FAIL {name}: {e}")
                total_fail += 1
                continue
        fails = checks.run_all(text, mode, before, brand)
        status = "PASS" if not fails else "FAIL"
        print(f"{status} {name} ({brand}, {mode})")
        for f in fails:
            print(f"     - {f}")
        total_fail += bool(fails)
    print(f"\n{total_fail} failing fixture(s)")
    sys.exit(1 if total_fail else 0)


if __name__ == "__main__":
    main()
