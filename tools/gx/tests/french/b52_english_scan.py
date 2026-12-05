"""B5.2: no English left. Scans every game string of the sources (text/, data/, engine/,
home/, scripts/, color/) for common English words (upper-case names included), except
an allowlist of strings that are the same in French, and checks the charmap no longer has the
English contractions or the feet / inches tiles. Prints the offending lines."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO
from johto_english import english_lines

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ENGLISH = re.compile(r"\b(the|you|your|you're|are|is|was|were|will|can't|don't|have|has|had|with|that|this|"
                     r"from|for|and|what|which|would|could|should|there|here|they|them|their|his|her|"
                     r"its|it's|i'm|i'll|i've|let's|about|into|just|than|then|when|where|who|why|how|did|"
                     r"does|get|got|going|come|came|want|wants|need|take|give|gave|thank|thanks|please|"
                     r"welcome|okay|yes|nice|good|great|new|very|much|many|some|more|most|only|over|out|"
                     r"now|one|two|too|also|well|if|of|at|by|be|my|we|us|up|he|she)\b", re.I)
# strings that are the same in French although they contain an English word: the official French
# credits keep "SPECIAL THANKS", FOR is the French abbreviation of FORCE (also the first row of JStatNames, 13c, padded to 8 bytes), "over!" is a ROM-header string
OFFICIAL = {"over!", "Game Over!", "FOR", "FOR@", "SI FOR@", "FOR@@@@@", "SPECIAL THANKS@",
            "be pour délimiter",
            # French lines of the converted Johto maps (Lot 12.4) that hold an English-looking word: HE! (the interjection), ARE- (ARENE cut
            # at the end of a line), for- (forts, cut)
            "HE! TOI!", "MORTIMER de l'ARE-", "Les combats for-"}  # HOUNDOUR's official Pokédex line cut as "l'au-" / "be" (aube), Lot 13a
STRING = re.compile(r'"([^"]*)"')
DIRS = ("text", "data", "engine", "home", "scripts", "color")

EN = english_lines(REPO)  # the Johto blocks without official French (unused, phone, Pokecom): Crystal's English stays
bad, scanned = [], 0
for d in DIRS:
    for f in sorted((REPO / d).rglob("*.asm")):
        rel = str(f.relative_to(REPO))
        for n, line in enumerate(open(f, encoding="utf-8"), 1):
            code = line.split(";")[0]
            if not code.strip() or (rel, n) in EN:
                continue
            for s in STRING.findall(code):
                if (re.search(r"[A-Za-z]", s) and ENGLISH.search(s) and s not in OFFICIAL and not re.search(r"[{`]", s)
                        and not re.match(r"\s*(assert|ASSERT|FATAL|WARN)", code)
                        and "INCBIN" not in code):  # (a file path, e.g. gfx/sprites/johto/will.2bpp, is not game text)
                    bad.append(f"{rel}:{n}: {s}")
                scanned += 1
check("no English word in the game text (upper-case names included)", not bad, f"{scanned} strings scanned")
print("\n".join(bad[:60]))

charmap = open(REPO / "constants/charmap.asm", encoding="utf-8").read()
for token in ("'l", "'t", "'v", "'r", "'m", "'d", "′", "″"):
    check(f"charmap has no {token}", f'charmap "{token}"' not in charmap)
check("charmap keeps 's and the French tokens", all(f'charmap "{t}"' in charmap for t in ("'s", "é", "à", "ç", "l'", "¥")))
print("ALL OK" if ok else "FAILURES")
