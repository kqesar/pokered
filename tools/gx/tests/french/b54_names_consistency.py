"""B5.4: the text uses the item, move and species names exactly as the name tables spell them
(data/items/names.asm, data/moves/names.asm, data/pokemon/names.asm). The tables are limited to
13 / 13 / 10 tiles (B8.2), so abbreviations such as POUV.LUNAIRE exist, and a dialogue
that spelled an abbreviated name in full would name an item or a move the player cannot find. For every name, every
place the text spells the same letters with other spaces, dots, dashes or apostrophes is reported.
Also checks that no dialogue still uses the English names the tables had before B5.2.
Data level, no emulator."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def table(path, kind):
    return re.findall(r'^\s*%s\s+"((?:[^"\\]|\\.)*)"' % kind, (REPO / path).read_text(encoding="utf-8"), re.M)


names = set(table("data/pokemon/names.asm", "dname") + table("data/items/names.asm", "li") + table("data/moves/names.asm", "li"))

# Text blocks: the strings of consecutive text lines joined with a space, so that a name broken
# over two lines ("PIERRE" / "FEU") is seen whole.
STRING = re.compile(r'"([^"]*)"')
LINE = re.compile(r"\s*(text|line|cont|para|next|page|db|dw|li|dname)\b")
blocks = []
for d in ("text", "data", "engine", "home", "scripts", "color"):
    for f in sorted((REPO / d).rglob("*.asm")):
        cur = []
        for n, line in enumerate(open(f, encoding="utf-8"), 1):
            code = line.split(";")[0]
            found = STRING.findall(code)
            if found and LINE.match(code):
                cur += [s.rstrip("@") for s in found]
            elif cur:
                blocks.append((f"{f.relative_to(REPO)}:{n}", " ".join(cur)))
                cur = []

# official French spellings that differ from the table by a space, a dot or a ♂/♀ sign
# (vanilla pokered-fr text, not GX): the letters match, the table name is just longer
OFFICIAL = {"CHERCH' OBJET",  # the official line break of Ecruteak's Itemfinder house (CHERCH' / OBJET), joined by the scan
            "BADGEFOUDRE", "CARTE MAGN", "CLE ASC", "MIME JR", "MISSINGNO", "MULTI. EXP", "NIDORAN"}
SEP = r"[ .'\-]*"
bad, searched = [], 0
for name in sorted(names):
    letters = re.sub(r"[^A-Z0-9]", "", name)
    if len(letters) < 6 or re.search(r"[+♂♀]", name):
        continue
    searched += 1
    rx = re.compile(r"(?<![A-Za-z0-9])" + SEP.join(re.escape(c) for c in letters) + (r"\." if name.endswith(".") else "") + r"(?![A-Z0-9])")  # (a name that ends with its abbreviation dot: GLAS TRANSP., Lot 14i)
    for where, text in blocks:
        for m in rx.finditer(text):
            if m.group(0) != name and m.group(0) not in OFFICIAL:
                bad.append(f"{where}: '{m.group(0)}' should be '{name}'")
check("every item, move and species name is spelled as in its table", not bad, f"{searched} names searched in {len(blocks)} text blocks")
print("\n".join(bad[:40]))

# the English item names the tables had before B5.2: no French text may use them any more
# (CABLE LINK is the French name too)
ENGLISH_ITEMS = ("SHINY CHARM", "KEY STONE", "TM CASE", "MEGA STONE", "SUN STONE", "ICE STONE", "SHINY STONE",
                 "OVAL STONE", "KING'S ROCK", "DRAGON SCALE", "METAL COAT", "DUBIOUS DISC", "UP-GRADE", "PROTECTOR",
                 "ELECTIRIZER", "MAGMARIZER", "VENUSAURITE", "CHARIZITE", "BLASTOISITE", "GENGARITE",
                 "GYARADOSITE", "SALAMENCITE", "TYRANITARITE", "SCIZORITE", "AGGRONITE")
left = [f"{w}: {e}" for w, t in blocks for e in ENGLISH_ITEMS if e in t]
check("no English item name left in the text", not left, left[:10])

# the Shiny Charm and its 13-tile name (B8.2: it used to be the one word CHARMECHROMA)
items = table("data/items/names.asm", "li")
check("the Shiny Charm is spelled CHARME CHROMA everywhere", "CHARME CHROMA" in items
      and not [w for w, t in blocks if re.search(r"CHARME ?-?CHROMA", t) and "CHARME CHROMA" not in t])
print("ALL OK" if ok else "FAILURES")
