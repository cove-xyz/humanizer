# humanizer

A Claude skill for writing and editing text so it reads as written by a person.
The repo root is the skill folder: `SKILL.md` plus anything it loads.

## Using it

Install by linking the repo as a Claude skill:

    git clone https://github.com/cove-xyz/humanizer ~/.claude/skills/humanizer

Give it text, a brand (`capital-control`, the default, or `living-aloha`) and a
mode (`essay`, `short-post` or `reference`). It works while drafting, where the
rules, patterns and voice apply from the first sentence, and as a final pass,
where it runs the FINAL CHECKLIST on its output until the checklist passes
clean.

- `references/beliefs.md`: background beliefs and values. Nothing the skill
  writes may contradict them, and nothing political appears. In this public
  copy the ranked beliefs list is a template; fill in your own.
- `references/voice-capital-control.md`: Sean's own voice, from four named
  Substack posts.
- `references/voice-living-aloha.md`: the Living Aloha house voice.

## What this version adds

The upstream skill is a list of AI-writing patterns to remove. Version 3.0.0
turns it into a writing system:

- **Drafting mode, not only cleanup.** The rules apply from the first sentence,
  then a FINAL CHECKLIST pass runs until it comes back clean.
- **Brands and modes.** Per-brand voice files built from real published writing,
  and `essay`, `short-post` and `reference` modes with their own rules.
- **Hard rules.** No invented numbers, links or quotes, no politics, no buy/sell
  calls; a values file shapes the argument without being quoted.
- **Fixture tests.** Eleven before/after pairs, a golden check that needs no
  model, a live run through `claude -p`, and a sync test that keeps every pattern
  paired with its checklist line.

## Tests

    python3 tests/test_checklist_sync.py   # every numbered pattern has a FINAL CHECKLIST line
    python3 tests/run_fixtures.py --golden # check the hand-written after.md files (no model)
    python3 tests/run_fixtures.py          # run the skill via `claude -p` on each before.md

`run_fixtures.py` fails when a banned pattern survives, when the output has a
bracketed marker or placeholder, when anything political appears, when a
Living Aloha piece breaks its format, when more than three consecutive sentences
fall within 3 words of each other in length, or when a number, link or
quotation appears that isn't in the input. Live outputs land in `tests/out/`
(gitignored).

**Rule:** any pattern added to SKILL.md gets its FINAL CHECKLIST line in the
same commit. The sync test enforces it.

## Credits and license

- Original skill by Siqi Chen ([@blader](https://github.com/blader)):
  https://github.com/blader/humanizer (MIT, see `LICENSE.blader`).
- This copy starts from the version in softaworks/agent-toolkit by Leonardo
  Flores: https://github.com/softaworks/agent-toolkit/tree/main/skills/humanizer
  (MIT, see `LICENSE`), commit 2c67cc5.
- Both are based on Wikipedia's
  [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing),
  maintained by WikiProject AI Cleanup.

Modifications in this repo are released under the same MIT terms.
