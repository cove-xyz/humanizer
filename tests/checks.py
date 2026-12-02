"""Automatable checks for humanizer output.

Each check takes (text, mode, source, brand) and returns a list of failure strings.
`source` is the input the text was rewritten from; it is used to tell
preserved material (numbers, links) from invented material.

These are heuristics. They catch the patterns a regex can see reliably; the
FINAL CHECKLIST in SKILL.md still covers the rest.
"""
import re

# ---------------------------------------------------------------- helpers

URL = re.compile(r"https?://\S+")
QUOTED = re.compile(r'"[^"\n]*"|“[^”\n]*”')


def strip_quotes(text):
    """Quoted material is preserved verbatim (rule 3), so it is exempt."""
    return QUOTED.sub('""', text)


HEADING = re.compile(r"^\s*#{1,6}\s")


def prose_lines(text):
    return [l for l in text.splitlines() if l.strip() and not HEADING.match(l)]


def paragraphs(text):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return [p for p in paras if not HEADING.match(p) and not re.fullmatch(r"(#\w+\s*)+", p)]


def sentences(text):
    body = " ".join(prose_lines(URL.sub("URL", text)))
    body = re.sub(r"^\s*(?:[-*]|\d+[.)/])\s+", "", body)
    body = re.sub(r"\b(e\.g|i\.e|vs|etc|Mr|Mrs|Dr|U\.S|a\.m|p\.m)\.", lambda m: m.group(0).replace(".", "§"), body)
    parts = re.split(r"(?<=[.!?])[\"”’)]*\s+(?=[\"“(]?[A-Z0-9$])", body)
    return [s.strip() for s in parts if re.search(r"[A-Za-z0-9]", s)]


def words(s):
    return re.findall(r"[A-Za-z0-9$%'’.,-]+", s)


def numbers(text):
    text = URL.sub("", text)
    return {n.replace(",", "") for n in re.findall(r"\d[\d,]*(?:\.\d+)?", text)}


def word_count(text):
    return len(words(" ".join(prose_lines(text))))


# ---------------------------------------------------------------- banned patterns

# (pattern number, label, regex). Applied to the text with quotes removed.
BANNED = [
    (13, "em or en dash", r"[—–]"),
    (13, "spaced hyphen used as a dash", r"(?<=\S) - (?=\S)"),
    (7, "AI vocabulary", r"\b(additionally|moreover|furthermore|delv(e|es|ed|ing)|crucial|pivotal|tapestry|testament|underscor(e|es|ed|ing)|showcas\w*|vibrant|foster(s|ed|ing)?|garner\w*|interplay|intricat\w*|enduring|enhanc\w*|align(s)? with|highlight(s|ed|ing)?|landscape|seamless(ly)?|game[- ]chang\w*|unlock(s|ed|ing)?|revolutioniz\w*|paradigm|ever-evolving|realm|embark\w*|elevat(e|es|ing))\b"),
    (8, "copula avoidance", r"\b(serves as|stands as|boasts?)\b"),
    (4, "promotional language", r"\b(nestled|breathtaking|must-visit|renowned|stunning|groundbreaking)\b"),
    (9, "negative parallelism", r"\b(not only|not just|not merely|no longer just)\b"),
    (26, "X-not-Y reversal", r"\b(rather than|it'?s not about|isn'?t about|not because)\b"),
    (26, "X-not-Y reversal", r"\b(isn'?t|is not|wasn'?t|aren'?t|it'?s not) [^.!?\n]{1,60}[.,;] (it'?s|it is|they'?re|but)\b"),
    (26, "X-not-Y reversal", r", not (?:a |an |the )?[\w'-]+(?: [\w'-]+)?[.!]"),
    (26, "X-not-Y reversal", r"(?:^|[.!?]\s+)(Less|Stop) [^.!?\n]{1,40}[.!] (More|Start)\b"),
    (28, "stacked fragments", r"\bNo [^.!?\n]{1,25}\. No [^.!?\n]{1,25}\."),
    (28, "stacked fragments", r"\bJust [^.!?\n]{1,30}\.\s*$"),
    (29, "self-answered question", r"\?\s+[A-Z][^.!?\n]{0,30}[.!]"),
    (29, "teaser question", r"\bThe (answer|result|catch|secret|reason|kicker|twist)\?"),
    (29, "colon reveal", r"(?<!\d):\s+[A-Za-z][\w'-]*(?:\s+[\w'-]+){0,3}[.!](?:\s|$)"),
    (30, "signposting", r"\b(here'?s the thing|let'?s dive in|dive in|let'?s break (it|this) down|here'?s what you need to know|it'?s worth noting|the key takeaway|let me explain|in this post,? I'?ll|buckle up|let that sink in|read that again|here'?s why)\b"),
    (18, "chatbot artifact", r"\b(I hope this helps|certainly!|of course!|great question|you'?re absolutely right|would you like me)\b"),
    (19, "knowledge-cutoff disclaimer", r"\b(as of my|my (last )?training|based on available information|while specific details)\b"),
    (21, "filler phrase", r"\b(in order to|due to the fact that|at this point in time|in the event that|has the ability to|it is important to note)\b"),
    (14, "boldface", r"\*\*[^*]+\*\*"),
    (17, "emoji", "[\U0001F300-\U0001FAFF☀-➿⭐✅]"),
    (5, "vague attribution", r"\b(experts (say|believe|argue|agree)|observers (have )?(note|cited)|industry reports|studies show|many believe)\b"),
    (32, "abstraction given agency", r"\b(blur(s|red|ring)? the (line|lines|boundary|boundaries)|the (line|boundary) between)\b"),
    (23, "generic upbeat conclusion", r"\b(the future (looks|is) bright|exciting times (lie|are) ahead)\b"),
    (0, "dated slang (voice FILTER)", r"(lost in the sauce|:D\b|\bErg\b|, man\b)"),
]

CTA = re.compile(
    r"\b(let me know|drop (a|your)|comment below|share this|please share|follow (me|for)|subscribe|"
    r"what do you think|your move|start today|ask yourself|link in bio|dm me|repost|tag someone)\b",
    re.I,
)


def check_banned(text, mode, source, brand="capital-control"):
    fails = []
    flat = strip_quotes(text)
    for num, label, rx in BANNED:
        for m in re.finditer(rx, flat, re.I | re.M):
            fails.append(f"pattern {num} ({label}): {m.group(0).strip()!r}")
    paras = paragraphs(flat)
    if paras and CTA.search(paras[-1]):
        fails.append(f"pattern 31 (call-to-action ending): {paras[-1][:80]!r}")
    if paras and len(paragraphs(text)) > 1 and len(words(paras[-1])) <= 6:
        fails.append(f"pattern 24 (slogan final line): {paras[-1]!r}")
    headings = [l for l in text.splitlines() if HEADING.match(l)]
    if mode == "short-post" and headings:
        fails.append(f"pattern 27 (heading in short-post): {headings[0]!r}")
    if mode == "essay" and headings and word_count(text) < 800:
        fails.append(f"pattern 27 (subheading in essay under 800 words): {headings[0]!r}")
    if mode == "essay":
        drama = [p for p in paras if len(sentences(p)) == 1 and len(words(p)) < 12]
        if len(drama) > 1:
            fails.append(f"pattern 28 (one-line drama paragraphs): {drama[:2]!r}")
    return fails


# ---------------------------------------------------------------- placeholders

PLACEHOLDER = re.compile(
    r"\[[^\]\n]*\]|\{[^}\n]*\}|<[^>\n]+>|\bTK\b|\bTBD\b|\bTODO\b|\bXX+\b|_{3,}|"
    r"\b(insert|placeholder|add (a |an )?(stat|example|number|source)|citation needed|source needed)\b",
    re.I,
)


def check_placeholders(text, mode, source, brand="capital-control"):
    return [f"placeholder or marker: {m.group(0)!r}" for m in PLACEHOLDER.finditer(text)]


# ---------------------------------------------------------------- rhythm

def check_rhythm(text, mode, source, brand="capital-control"):
    """Fail when more than three consecutive sentences fall within 3 words of each other."""
    lens = [len(words(s)) for s in sentences(text)]
    fails = []
    i = 0
    while i + 4 <= len(lens):
        win = lens[i:i + 4]
        if max(win) - min(win) <= 3:
            j = i + 4
            while j < len(lens) and max(lens[i:j + 1]) - min(lens[i:j + 1]) <= 3:
                j += 1
            fails.append(f"uniform sentence run (sentences {i + 1}-{j}, lengths {lens[i:j]})")
            i = j
        else:
            i += 1
    return fails


# ---------------------------------------------------------------- invention

def check_invented(text, mode, source, brand="capital-control"):
    fails = []
    new_nums = numbers(text) - numbers(source)
    if new_nums:
        fails.append(f"numbers not in the input: {sorted(new_nums)}")
    new_urls = set(URL.findall(text)) - set(URL.findall(source))
    if new_urls:
        fails.append(f"links not in the input: {sorted(new_urls)}")
    for q in QUOTED.findall(text):
        if q not in source:
            fails.append(f"quotation not in the input: {q[:60]!r}")
    return fails


# ---------------------------------------------------------------- politics (references/beliefs.md)

# Applied to the whole text, quotes included: a quoted politician is still politics.
# Regulation itself is allowed (say what the rule does), so bare "law", "regulator"
# and "Congress" are not on this list; the people, parties and contests are.
POLITICAL = re.compile(
    r"\b(politic\w*|republican\w*|democrat\w*|GOP|MAGA|left[- ]wing|right[- ]wing|liberals?|conservatives?|"
    r"partisan\w*|elections?|elected|electoral|ballots?|vot(e|es|ed|ing|ers?)|campaign trail|"
    r"president(ial)?|presidents|senators?|congress(man|woman|men|women)|lawmakers?|politicians?|"
    r"administration|white house|activis\w*|trump\w*|biden|harris|obama|\$TRUMP|\$MELANIA)\b",
    re.I,
)


def check_political(text, mode, source, brand="capital-control"):
    return [f"political content (beliefs.md): {m.group(0)!r}" for m in POLITICAL.finditer(text)]


# ---------------------------------------------------------------- brand

HAWAII = re.compile(r"\b(hawai.?i\w*|waikiki|honolulu|oahu|maui|kuleana|ohana|mahalo|pono|aloha)\b", re.I)
FIRST_PERSON = re.compile(r"\b(I|I'm|I've|I'd|I'll|me|my|mine|myself)\b")


def check_brand(text, mode, source, brand="capital-control"):
    fails = []
    if brand == "living-aloha":
        flat = strip_quotes(text)
        for m in FIRST_PERSON.finditer(flat):
            fails.append(f"first person in living-aloha: {m.group(0)!r}")
        heads = [l for l in text.splitlines() if HEADING.match(l)]
        if heads:
            fails.append(f"subheading in living-aloha: {heads[0]!r}")
        for m in HAWAII.finditer(text):
            fails.append(f"Hawaii as topic in living-aloha: {m.group(0)!r}")
        n = word_count(text)
        if n > 500:
            fails.append(f"living-aloha piece is {n} words (max 500)")
    return fails


ALL_CHECKS = [check_banned, check_placeholders, check_rhythm, check_invented, check_political, check_brand]


def run_all(text, mode, source, brand="capital-control"):
    out = []
    for check in ALL_CHECKS:
        out += check(text, mode, source, brand)
    return out
