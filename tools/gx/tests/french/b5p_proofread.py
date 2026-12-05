"""Batch 5 polish: proofreading of the GX French text, so the fixed mistakes cannot come back.
The official 1999 text (pokered-fr) is the reference for vocabulary and style: city names
(CELADOPOLE, the city; CELADON only in MANOIR CELADON), "..." in dialogues (never "…"), no
English species name in a dialogue (ESPEON / UMBREON were left in the GX guide), "dresseur" in
lower case mid-sentence, GAME BOY spelled as a brand. Item names as in their table (MULTI EXP,
no final dot, in the OPTION page and the guide). No word cut before a pronoun ("dis-" / "tu?",
"Attrape-" / "les!"), no "peut peut-être". The happiness rater and Daisy speak the official
Or / Argent / Cristal French text quoted by Poképédia (pages "Bonheur", "Nina Chen"). Data level,
no emulator."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO
from johto_english import english_lines

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def table(path, kind):
    return re.findall(r'^\s*%s\s+"((?:[^"\\]|\\.)*)"' % kind, (REPO / path).read_text(encoding="utf-8"), re.M)


STRING = re.compile(r'"([^"]*)"')
DIALOG = re.compile(r"\s*(text|line|cont|para|next|page)\b")
SKIP = {"data/pokemon/names_english.asm"}          # the English names the old-save renamer reads

# text blocks: (place, [lines]) for consecutive dialogue lines
EN = english_lines(REPO)  # the Johto blocks without official French (unused, phone, Pokecom): Crystal's English stays
blocks = []
for d in ("text", "data", "engine", "home", "scripts"):
    for f in sorted((REPO / d).rglob("*.asm")):
        rel = str(f.relative_to(REPO))
        if rel in SKIP:
            continue
        cur, start = [], 0
        for n, line in enumerate(open(f, encoding="utf-8"), 1):
            code = line.split(";")[0]
            found = STRING.findall(code)
            if found and DIALOG.match(code) and (rel, n) not in EN:
                if not cur:
                    start = n
                cur += [s.rstrip("@") for s in found]
            elif cur:
                blocks.append((f"{rel}:{start}", cur))
                cur = []
joined = [(w, " ".join(lines)) for w, lines in blocks]

# ---- no English-only species name in a dialogue
english = set(re.findall(r'db "([^"@]+)@', (REPO / "data/pokemon/names_english.asm").read_text(encoding="utf-8")))
french = set(table("data/pokemon/names.asm", "dname"))
only_en = {n for n in english - french if len(n) >= 4}
left = [f"{w}: {n}" for w, t in joined for n in only_en if re.search(r"(?<![A-Z])%s(?![A-Z])" % re.escape(n), t)]
check(f"no English species name in a dialogue ({len(only_en)} names)", only_en and not left, left[:10])
check("the guide names Eevee's day / night evolutions MENTALI / NOCTALI",
      any("bonheur: MENTALI le jour, NOCTALI la nuit." in t for w, t in joined if "gx_guide" in w))

# ---- city names: Celadon is CELADOPOLE (MANOIR CELADON is the mansion's official name)
bad = [w for w, t in joined if re.search(r"CELADON(?!OPOLE)", t.replace("MANOIR CELADON", ""))]
check("CELADON only in MANOIR CELADON, the city is CELADOPOLE", not bad, bad)

# ---- "..." in dialogues, as the 434 official ones (pokered-fr has no "…" in its dialogues)
bad = [w for w, t in joined if "…" in t]
check("no '…' in a dialogue (official '...')", not bad, bad)

# ---- word cut before a pronoun at a line end, "peut peut-être"
PRONOUN = re.compile(r"^(tu|il|elle|je|nous|vous|ils|elles|les|le|la|moi|toi|lui|leur|en|y|on)\b")
OFFICIAL_CUTS = {("étages. Pourras-", "tu arriver"), ("Attends! Mouille-", "toi la nuque"),
                 ("une terrible dou-", "leur."),
                 # the official French breaks of the converted Johto maps (12.4 keeps the line breaks of pokecrystal-mobile-fra unless the line is too
                 # wide): compounds with a pronoun (change-le, désires-tu, veux-tu, parle-moi, apprends-leur, veulent-ils, est-il, est-elle) and
                 # words cut inside (combat-tu = combattu, meil-leur, fidè-les)
                 ("faible et change-", "le rapidement!"), ("Quel prix désires-", "tu?"), ("Quel #MON veux-", "tu me confier?"),
                 ("Tu as bien combat-", "tu au PUITS!"), ("INSECATEUR. Parle-", "moi plus tard."), ("Tiens! Apprends-", "leur FORCE!"),
                 ("Pourquoi veulent-", "ils contrôler la"), ("Le DIRECTEUR est-", "il en sécurité?"), ("Devenir le meil-", "leur dresseur"),
                 ("nous sommes fidè-", "les au poste."), ("La légende est-", "elle vraie?")}  # the latter: "douleur" cut inside the word, an official Pokédex line (Lot 13a)   # 1999 text
bad = [f"{w}: {a!r} / {b!r}" for w, lines in blocks for a, b in zip(lines, lines[1:])
       if a.endswith("-") and PRONOUN.match(b) and (a, b) not in OFFICIAL_CUTS]
check("no word cut before a pronoun at a line end", not bad, bad)
bad = [w for w, t in joined if re.search(r"\b(\w+) \1-", t)]
check("no doubled word with its compound ('peut peut-être')", not bad, bad)

# ---- spellings
bad = [w for w, t in joined if re.search(r"MULTI EXP\.", t)]
check("MULTI EXP spelled as the item (no final dot) in the guide", not bad, bad)
check("OPTION page 3 label MULTI EXP", '"MULTI EXP"' in (REPO / "engine/menus/options.asm").read_text(encoding="utf-8"))
bad = [w for w, t in joined if "gx" in w and re.search(r"(?<=[a-zé,] )Dresseur", t)]
check("'dresseur' in lower case mid-sentence in the GX Pokédex texts", not bad, bad)
dmg = (REPO / "color/dmg.asm").read_text(encoding="utf-8")
rows = re.findall(r'db "([^"]*)"', dmg.split("DmgText:")[1])[:4]
check("DMG error text: 'Game Boy Color', 4 rows of 20", "Gameboy" not in dmg and "Game Boy Color" in "".join(rows)
      and all(len(r) == 20 for r in rows), rows)
lobby = " ".join(t for w, t in joined if "IndigoPlateauLobby" in w)
check("Oak's mega hint is a full sentence (no 'Une fois/combat')", "Une fois/combat" not in lobby
      and "ATTAQ, appuie sur START. Une seule fois par combat!" in lobby)

# ---- official Or / Argent / Cristal wording (Poképédia)
happy = " ".join(t for w, t in joined if "happiness_events" in w)
OFFICIAL = ("Il a l'air très content! Il doit t'aimer énormément!",
            "J'ai le sentiment qu'il te fait vraiment, vraiment confiance.",
            "C'est trop chou.",
            "Tu devrais mieux le traiter, c'est pour ton bien.",
            "Il n'a pas l'air de t'aimer beaucoup.",
            "Salut! Ca tombe bien, j'allais faire du thé.", "Tu veux que j'en bichonne un?",
            "Lequel dois-je bichonner?", "OK, je vais le faire beau en deux secondes.",
            "Voilààà! C'est fini!", "Je me fais du thé toujours à cette heure.",
            "Tu ne veux pas que je m'en occupe? OK.", "Un peu de thé, alors...")
missing = [s for s in OFFICIAL if s not in happy]
check("rater and Daisy: official French wording", not missing, missing)
check("no 'toiletter' left (Daisy 'bichonne')", "toilett" not in happy)
check("haircut offer: 'Qu'en dis-tu?' on one line", "Qu'en dis-tu?" in happy and "qu'en dis- tu" not in happy)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
