"""B5.2: no English left. Scans every game string of the sources (text/, data/, engine/,
home/, scripts/, color/) for common English words, except the strings listed in
tools/gx/fr_todo.txt (GX text, translated by B5.3), and checks the charmap no longer has the
English contractions or the feet / inches tiles. Prints the offending lines."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO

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
# official French text that happens to contain an English word, and build-time messages
OFFICIAL = {"over!", "Game Over!"}
STRING = re.compile(r'"([^"]*)"')
DIRS = ("text", "data", "engine", "home", "scripts", "color")

# strings still waiting for B5.3 (path + the source line)
todo = set()
for line in open(REPO / "tools/gx/fr_todo.txt", encoding="utf-8"):
    if not line.startswith("#") and line.strip():
        path, _, text = line.rstrip("\n").split("\t", 2)
        todo.add((path.rsplit(":", 1)[0], text.strip()))

bad, scanned = [], 0
for d in DIRS:
    for f in sorted((REPO / d).rglob("*.asm")):
        rel = str(f.relative_to(REPO))
        for n, line in enumerate(open(f, encoding="utf-8"), 1):
            code = line.split(";")[0]
            if (rel, line.strip()) in todo or not code.strip():
                continue
            for s in STRING.findall(code):
                if (re.search(r"[a-z]", s) and ENGLISH.search(s) and s not in OFFICIAL and not re.search(r"[{`]", s)
                        and not re.match(r"\s*(assert|ASSERT|FATAL|WARN)", code)):
                    bad.append(f"{rel}:{n}: {s}")
                scanned += 1
check("no English word in the game text (outside the B5.3 list)", not bad, f"{scanned} strings scanned")
print("\n".join(bad[:60]))

charmap = open(REPO / "constants/charmap.asm", encoding="utf-8").read()
for token in ("'l", "'t", "'v", "'r", "'m", "'d", "′", "″"):
    check(f"charmap has no {token}", f'charmap "{token}"' not in charmap)
check("charmap keeps 's and the French tokens", all(f'charmap "{t}"' in charmap for t in ("'s", "é", "à", "ç", "l'", "¥")))
print("ALL OK" if ok else "FAILURES")
