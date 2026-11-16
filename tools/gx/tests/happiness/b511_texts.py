"""B5.11 static check (no emulator) of the French texts of the rater, the haircut
brothers, Daisy's grooming and the follower's remarks: every character is a glyph of
the charmap (an unmapped one, like a capital Ç, would print as another letter: the
first build printed "Ha te tente?"), the vocabulary is consistent (#MON never spelled
out, "tu" never "vous"), no space before ? ! , . and no double space, every text ends
with done / prompt / text_end, the text width linter is clean, and each tier text of
the rater and of the follower exists once."""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
FILES = [ROOT / "engine/events/happiness_events.asm", ROOT / "data/text/field_move_prompts.asm"]
ok = True
n = 0


def check(name, cond, detail=""):
    global ok, n
    ok &= bool(cond)
    n += 1
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


tokens = set()
for line in open(ROOT / "constants/charmap.asm", encoding="utf-8"):
    m = re.match(r'\s*charmap "([^"]+)"', line)
    if m:
        tokens.add(m.group(1))
singles = {t for t in tokens if len(t) == 1}


def chars_unmapped(s):
    """Characters of a text string that no charmap entry covers (control words in <> skipped)."""
    s = re.sub(r"<[A-Z_]+>", "", s)
    bad = []
    i = 0
    while i < len(s):
        for t in sorted(tokens, key=len, reverse=True):
            if s.startswith(t, i):
                i += len(t)
                break
        else:
            bad.append(s[i])
            i += 1
    return bad


texts = []   # (file, line no, string)
labels = {}
for f in FILES:
    cur = None
    for no, line in enumerate(open(f, encoding="utf-8"), 1):
        m = re.match(r"^(_?\w+)::?\s*$", line)
        if m:
            cur = m.group(1)
            labels[cur] = []
        for s in re.findall(r'^\s*(?:text|line|cont|para)\s+"([^"]*)"', line):
            if f.name == "happiness_events.asm" or (cur or "").startswith("_FollowerTalkTier"):
                texts.append((f.name, no, s))
            if cur:
                labels[cur].append(s)

check("found the French texts", len(texts) > 90, len(texts))
assert all(t[0] in ("happiness_events.asm", "field_move_prompts.asm") for t in texts)
bad = [(f, no, s, chars_unmapped(s)) for f, no, s in texts if chars_unmapped(s)]
check("every character of every string is in the charmap", not bad, bad[:5])
joined = " ".join(s for *_, s in texts)
check("no 'vous' / 'votre' (the game says tu)", not re.search(r"\bvous\b|\bvotre\b|\bvos\b", joined, re.I))
check("#MON is the code, never spelled out", not re.search(r"POK[eé]MON|Pokémon", joined))
check("no space before ? ! , . ;", not [t for t in texts if re.search(r" [?!,.;]", t[2])], [t for t in texts if re.search(r" [?!,.;]", t[2])][:3])
check("no double spaces inside a string", not [t for t in texts if "  " in t[2]], [t for t in texts if "  " in t[2]][:3])
check("no English left", not re.search(r"\b(the|you|your|and|haircut|happy|walk)\b", joined),
      re.findall(r".{10}\b(?:the|you|your|and|haircut|happy|walk)\b.{6}", joined)[:3])
check("no trailing space on a line", not [t for t in texts if t[2].endswith(" ") and not t[2].startswith(" ")],
      [t for t in texts if t[2].endswith(" ")][:3])

# every text label ends with done, prompt or text_end
for f in FILES:
    body = f.read_text(encoding="utf-8")
    blocks = re.split(r"\n(?=_?\w+::?\n)", body)
    unfinished = []
    for b in blocks:
        if re.search(r'^\s*text(_ram)?\s', b, re.M) and not re.search(r"^\s*(done|prompt|text_end)\s*$", b, re.M):
            unfinished.append(b.split("\n")[0])
    check(f"{f.name}: every text ends with done / prompt / text_end", not unfinished, unfinished)

# one text per tier
for prefix, count in (("HappinessRaterTier", 6), ("_FollowerTalkTier", 6)):
    found = sorted(l for l in labels if l.startswith(prefix) and l.endswith("Text"))
    check(f"{prefix}0..5Text exist once", found == [f"{prefix}{i}Text" for i in range(count)], found)
tier_texts = ["".join(labels[f"HappinessRaterTier{i}Text"]) for i in range(6)]
check("the six rater texts differ", len(set(tier_texts)) == 6)
follower = ["".join(labels[f"_FollowerTalkTier{i}Text"]) for i in range(6)]
check("the six follower texts differ", len(set(follower)) == 6)

# the width linter, on these files
res = subprocess.run([sys.executable, str(ROOT / "tools/gx/check_text.py")] + [str(f) for f in FILES],
                     capture_output=True, text=True)
check("check_text.py: no line too wide", res.returncode == 0, res.stdout.strip().splitlines()[-1:])

print(f"{n} checks")
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
