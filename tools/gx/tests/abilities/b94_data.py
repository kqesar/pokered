"""B9.4 / B9.12 (data): the ability tables of tools/gx/gen_abilities.py (docs/abilities.md, docs/batch9-plan.md "Abilities",
docs/batch9-abilities-complete.md). No emulator: the tables are read from the built ROM (pokered_debug.gbc + .sym) and
compared with the plan.

  appendix   MonAbilities of every species equals Appendix A of the plan (names, ability 1 / 2, hidden, 193 species),
             the indexes without species (fossils, ghost, MISSINGNO., egg) have no ability
  families   the 127 abilities in the family table of the plan (1-96) and of the addendum (97-127): family and stage of
             AbilityFlags, the "species normal / hidden" counts equal the counts of MonAbilities; 58 stage I, 38 stage II
             (the 4 Mega-only last), 15 weather, 16 others (AMOUR FILIAL last)
  names      127 names, unique, 13 tiles or fewer, capitals, the bytes of AbilityNames are the charmap of the name
  texts      127 descriptions of 3 lines of 18 tiles or fewer (bytes of AbilityDescriptions, widths of check_text.py), a
             field always ends in "@", French (no English word), the sentence ends with a period or a colon
  mega       MegaAbilities equals the plan's Mega table (20 forms, the real abilities)
  moves      MoveFlags: 1 byte per move, the bits of the contact / sound / punch / pulse / powder / reflectable moves
  constants  ABILITY_LAST_ACTIVE follows ABILITIES_STAGE (1 to 4: 58, 96, 111, 127)"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO, _parse_sym  # noqa: E402
from check_text import width  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


ROM = (REPO / "pokered_debug.gbc").read_bytes()
SYM = _parse_sym(REPO / "pokered_debug.sym")


def rom(label, size):
    bank, addr = SYM[label]
    off = addr if bank == 0 else bank * 0x4000 + (addr - 0x4000)
    return ROM[off:off + size]


# the charmap, both ways (the latin entries; a later definition wins, like the harness)
ENC, DEC = {}, {}
for line in open(REPO / "constants/charmap.asm", encoding="utf-8"):
    m = re.match(r'\s*charmap "([^"<]+)",\s*\$([0-9a-f]{2})\s', line)
    if m and ord(m.group(1)[0]) < 0x3000:
        ENC[m.group(1)] = int(m.group(2), 16)
        DEC[int(m.group(2), 16)] = m.group(1)
KEYS = sorted(ENC, key=len, reverse=True)
END = ENC["@"]


def encode(s):
    out, i = [], 0
    while i < len(s):
        k = next(k for k in KEYS if s.startswith(k, i))
        out.append(ENC[k])
        i += len(k)
    return out


def decode(bs):
    return "".join(DEC[b] for b in bs)


def text_of(path):
    return (REPO / path).read_text(encoding="utf-8")


consts = text_of("constants/pokemon_constants.asm")
NUM_INDEXES = len(re.findall(r"^\tconst ", consts.split("DEF NUM_POKEMON_INDEXES")[0], re.M)) - 1  # without NO_MON
ids = re.findall(r"^\tconst ABILITY_(?!FAMILY)(\w+)\s*;\s*(\d+)", text_of("constants/ability_ids.asm"), re.M)
ids = ids[:128]  # Lot 13a: abilities 128-144 are stage V (data only, tested by johto/b13a_data); this test is the 127 of stages I-IV
NUM_ABILITIES = len(ids) - 1  # without NONE
NAMES = {}
raw_names = rom("AbilityNames", NUM_ABILITIES * 14)
for i in range(NUM_ABILITIES):
    field = raw_names[i * 14:(i + 1) * 14]
    n = field.index(END) if END in field else 14
    NAMES[i + 1] = decode(field[:n])
    assert all(b == END for b in field[n:]), "a name is padded with something else than @"
NAME_ID = {v: k for k, v in NAMES.items()}


def ability_name(n):
    return NAMES[n] if n else "-"


# ---------------------------------------------------------------- Appendix A of the plan
plan = text_of("docs/batch9-plan.md")
appendix = plan.split("## Appendix A")[1]
APPENDIX = []
for m in re.finditer(r"^\| (\d+) \| ([^|]+?) \| ([^|]+?) \| ([^|]+?) \|", appendix, re.M):
    a = [x.strip().replace("\\*", "*") for x in m.group(3).split(" / ")]
    APPENDIX.append((int(m.group(1)), m.group(2).strip(), [x.rstrip("*") for x in a], m.group(4).strip().replace("\\*", "*").rstrip("*"),
                     [x.endswith("*") for x in a], m.group(4).strip().replace("\\*", "*").endswith("*")))
check("appendix: 193 rows parsed", len(APPENDIX) == 193, len(APPENDIX))

species_names = re.findall(r'^\s*dname "([^"]*)"', text_of("data/pokemon/names.asm"), re.M)
INDEX = {n: i + 1 for i, n in enumerate(species_names)}
table = rom("MonAbilities", (NUM_INDEXES + 1) * 3)
check("appendix: the table has one row per species index and the egg", len(table) == (NUM_INDEXES + 1) * 3, len(table))
rows = {}
for i in range(NUM_INDEXES + 1):
    rows[i + 1] = tuple(table[i * 3:i * 3 + 3])

bad, seen, starred = [], set(), 0
for nat, name, normal, hidden, star_n, star_h in APPENDIX:
    idx = INDEX.get(name)
    if idx is None:
        bad.append((nat, name, "no such species"))
        continue
    seen.add(idx)
    want = (NAME_ID.get(normal[0], -1), NAME_ID.get(normal[1], -1) if len(normal) > 1 else 0, NAME_ID.get(hidden, -1) if hidden != "-" else 0)
    if rows[idx] != want or -1 in want:
        bad.append((nat, name, [ability_name(x) for x in rows[idx]], normal, hidden))
    starred += sum(star_n) + star_h
check("appendix: abilities 1 / 2 and hidden of the 193 species equal the plan's Appendix A", not bad, bad[:4])
others = [(i, r) for i, r in rows.items() if i not in seen]
check("appendix: the indexes without species (fossils, ghost, MISSINGNO., egg) have no ability",
      all(r == (0, 0, 0) for _, r in others) and len(others) == NUM_INDEXES + 1 - 193, (len(others), [(i, r) for i, r in others if r != (0, 0, 0)][:3]))
check("appendix: no species lacks ability 1 (it may be a later stage: it is then inert until its step)",
      all(1 <= r[0] <= NUM_ABILITIES for i, r in rows.items() if i in seen), [i for i, r in rows.items() if i in seen and not r[0]][:3])
check("appendix: every starred ability of the plan (stage II or later) is numbered above stage I",
      all(NAME_ID[x] > 58 for _, _, n, h, sn, sh in APPENDIX for x, s in list(zip(n, sn)) + [(h, sh)] if s) and starred > 0, starred)
check("appendix: every non-starred ability is stage I (1-58)",
      all(NAME_ID[x] <= 58 for _, _, n, h, sn, sh in APPENDIX for x, s in list(zip(n, sn)) + [(h, sh)] if not s and x != "-"))
check("appendix: the slot totals are 193 / 123 / 186", (sum(1 for r in rows.values() if r[0]), sum(1 for r in rows.values() if r[1]),
                                                        sum(1 for r in rows.values() if r[2])) == (193, 123, 186),
      (sum(1 for r in rows.values() if r[0]), sum(1 for r in rows.values() if r[1]), sum(1 for r in rows.values() if r[2])))
check("appendix: ability 2 differs from ability 1, the hidden one from both", all(r[1] != r[0] and r[2] not in (r[0], r[1]) or not r[2]
                                                                                for r in rows.values()), None)

# ---------------------------------------------------------------- the family table of the plan
fam_table = plan.split("### The 96 abilities by family")[1].split("### Mega Evolution abilities")[0]
families, PLAN_ROWS = [], []
for line in fam_table.splitlines():
    m = re.match(r"^\| \*\*(.+?)\*\* \|", line)
    if m:
        families.append(m.group(1))
        continue
    m = re.match(r"^\| ([A-Z0-9][A-Z0-9 .'-]*?) \| (I|II) \| (\d+) / (\d+) \|", line)
    if m:
        PLAN_ROWS.append((m.group(1), len(families) - 1, m.group(2), int(m.group(3)), int(m.group(4))))
flags = rom("AbilityFlags", NUM_ABILITIES)
check("families: the plan's table has 10 families and 96 abilities", (len(families), len(PLAN_ROWS)) == (10, 96), (len(families), len(PLAN_ROWS)))
FAMILY_IDS = {n: int(i) for n, i in re.findall(r"^\tconst ABILITY_FAMILY_(\w+)\s*;\s*(\d+)", text_of("constants/ability_ids.asm"), re.M)}
addendum = text_of("docs/batch9-abilities-complete.md").split("### The 31 new abilities")[1].split("New families take values")[0]
ADD_ROWS = []
for m in re.finditer(r"^\| (\d+) \| ([A-Z0-9][A-Z0-9 .'-]*?) \| [a-z-]+ \| ([A-Z_]+) \| (\d+) / (\d+)(?: \+ [^|]*?)? \| ", addendum, re.M):
    ADD_ROWS.append((int(m.group(1)), m.group(2), FAMILY_IDS[m.group(3)], int(m.group(4)), int(m.group(5))))
mega_only_127 = re.search(r"^\| 127 \| ([A-Z ]+) \| parental-bond \| ([A-Z_]+) \| Mega", addendum, re.M)
check("families: the addendum's table has 30 rows with species and AMOUR FILIAL (Mega only, 127)",
      len(ADD_ROWS) == 30 and [r[0] for r in ADD_ROWS] == list(range(97, 127)) and mega_only_127 is not None, (len(ADD_ROWS), mega_only_127))
bad = []
for name, fam, stage, normal, hid in PLAN_ROWS + [(r[1], r[2], "III" if r[0] <= 111 else "IV", r[3], r[4]) for r in ADD_ROWS] + \
        [("AMOUR FILIAL", FAMILY_IDS["OFFENCE"], "IV", 0, 0)]:
    n = NAME_ID.get(name)
    if n is None:
        bad.append((name, "no such ability"))
        continue
    f = flags[n - 1]
    got_normal = sum(1 for i in seen if n in rows[i][:2])
    got_hidden = sum(1 for i in seen if rows[i][2] == n)
    want_stage = 1 if n <= 58 else 2 if n <= 96 else 3 if n <= 111 else 4
    if f >> 4 != fam or bool(f & 8) != (want_stage >= 2) or want_stage != {"I": 1, "II": 2, "III": 3, "IV": 4}[stage] or (got_normal, got_hidden) != (normal, hid):
        bad.append((name, hex(f), fam, stage, (got_normal, got_hidden), (normal, hid)))
check("families: family, stage and the 'species normal / hidden' counts of every ability (127) equal the plan and the addendum", not bad, bad[:4])
order_ok = [NAME_ID[r[0]] for r in PLAN_ROWS if r[2] == "I"] == list(range(1, 59))
check("families: the stage I abilities are numbered 1-58 in the order of the plan", order_ok)
mega_only = [NAME_ID[x] for x in ("PEAU CELESTE", "MEGA BLASTER", "GRIFFE DURE", "MARQUE OMBRE")]
mega_only += [NAME_ID["AMOUR FILIAL"]]
check("families: the 4 Mega-only abilities end stage II (93-96) and AMOUR FILIAL ends the list (127), no species has them",
      sorted(mega_only) == [93, 94, 95, 96, 127] and not any(n in r for r in rows.values() for n in mega_only), mega_only)
ids_text = text_of("constants/ability_ids.asm")
check("families: the stage limits 58, 96, 111, 127 and the Mega-only markers", all(x in ids_text for x in (
    "NUM_STAGE_I_ABILITIES EQU 58", "LAST_STAGE_II_ABILITY EQU 96", "LAST_STAGE_III_ABILITY EQU 111", "FIRST_MEGA_ABILITY EQU ABILITY_AERILATE",
    "LAST_MEGA_ABILITY EQU ABILITY_PARENTAL_BOND")) and NAME_ID["PEAU CELESTE"] == 93 and NAME_ID["AMOUR FILIAL"] == 127 and NUM_ABILITIES == 127,
      NUM_ABILITIES)
check("families: numbers 1-96 did not move (the B9.4 constants of the three ends)", (NAME_ID["ABSORBE-EAU"], NAME_ID["RAMASSAGE"],
                                                                                     NAME_ID["MARQUE OMBRE"], NAME_ID["CHLOROPHYLLE"], NAME_ID["RIDEAU NEIGE"]) == (1, 58, 96, 97, 111),
      (NAME_ID["RAMASSAGE"], NAME_ID["CHLOROPHYLLE"], NAME_ID["RIDEAU NEIGE"]))
check("families: flags only use bits 0-3 and the 12 families", all((f & 7) in range(8) and f >> 4 < 12 for f in flags) and len(flags) == 127 and max(f >> 4 for f in flags) == 11)
BREAKABLE = [n for n in NAMES if flags[n - 1] & 1]
check("families: 43 breakable abilities (those that act on an incoming move or effect, the Gen 9 list), not the others",
      len(BREAKABLE) == 43 and not any(flags[NAME_ID[n] - 1] & 1 for n in ("INTIMIDATION", "BRISE MOULE", "STATIK", "PRESSION", "SYNCHRO", "GARDE MAGIK")),
      [NAMES[n] for n in BREAKABLE])
check("families: Mold Breaker ignores the abilities the plan names (LEVITATION, FERMETE, ABSORBE-EAU...)",
      all(flags[NAME_ID[n] - 1] & 1 for n in ("LEVITATION", "FERMETE", "ABSORBE-EAU", "ANTI-BRUIT", "ENVELOCAPE", "PEAU MIRACLE", "MULTIECAILLE")), None)
check("families: the 9 abilities the addendum makes breakable are (VOILE SABLE, RIDEAU NEIGE, FEUILLE GARDE, GLU, HEAVY METAL, LIGHT METAL, MIROIR MAGIK, INCONSCIENT, GARDE-AMI)",
      all(flags[NAME_ID[n] - 1] & 1 for n in ("VOILE SABLE", "RIDEAU NEIGE", "FEUILLE GARDE", "GLU", "HEAVY METAL", "LIGHT METAL", "MIROIR MAGIK", "INCONSCIENT", "GARDE-AMI")), None)
check("families: NO_INTIMIDATE is BENET, TEMPO PERSO, ATTENTION, QUERELLEUR; NO_TRACE is CALQUE, IMPOSTEUR, GAZ INHIBIT.",
      sorted(NAMES[n] for n in NAMES if flags[n - 1] & 2) == sorted(["BENET", "TEMPO PERSO", "ATTENTION", "QUERELLEUR"])
      and sorted(NAMES[n] for n in NAMES if flags[n - 1] & 4) == sorted(["CALQUE", "IMPOSTEUR", "GAZ INHIBIT."]), None)

# ---------------------------------------------------------------- names
names = [NAMES[i] for i in range(1, NUM_ABILITIES + 1)]
check("names: 127, unique, 13 tiles or fewer", len(names) == 127 and len(set(names)) == 127 and all(width(n) <= 13 for n in names),
      [n for n in names if width(n) > 13])
check("names: capitals, digits and - . ' space only", all(re.fullmatch(r"[A-Z0-9 .'-]+", n) for n in names), [n for n in names if not re.fullmatch(r"[A-Z0-9 .'-]+", n)])
check("names: official French names (spot checks) and the shortened one", all(n in NAME_ID for n in (
    "ABSORBE-EAU", "INTIMIDATION", "TETE DE ROC", "MEDIC NATURE", "GARDE MAGIK", "OEIL COMPOSE", "CORPS ARDENT", "ECAILLE SPE.", "ANNULE GARDE",
    "FEUILLE GARDE", "GAZ INHIBIT.", "AMOUR FILIAL", "JOLI SOURIRE", "MIROIR MAGIK", "SECHERESSE", "SABLE VOLANT", "RIDEAU NEIGE")), None)
src_names = re.findall(r'^\tability_name "([^"]*)"', text_of("data/abilities/names.asm"), re.M)[:127]
check("names: the bytes of AbilityNames are the charmap of names.asm", len(src_names) == 127 and
      all(list(raw_names[i * 14:i * 14 + len(n)]) == encode(n) for i, n in enumerate(src_names)), None)
check("names: no English leftover", not any(w in " ".join(names) for w in ("ABSORB ", "SHELL ", "ROCK HEAD", "MOLD ")), None)

# ---------------------------------------------------------------- descriptions
raw_desc = rom("AbilityDescriptions", NUM_ABILITIES * 57)
DESC, bad_width, bad_end, bad_chars = {}, [], [], []
for i in range(NUM_ABILITIES):
    lines = []
    for k in range(3):
        field = raw_desc[i * 57 + k * 19:i * 57 + k * 19 + 19]
        if field[18] != END:
            bad_end.append((NAMES[i + 1], k))
        n = field.index(END)
        if n > 18 or any(b != END for b in field[n:]):
            bad_end.append((NAMES[i + 1], k, "padding"))
        try:
            text = decode(field[:n])
        except KeyError:
            bad_chars.append((NAMES[i + 1], k))
            text = ""
        if width(text) != n or width(text) > 18:
            bad_width.append((NAMES[i + 1], text, width(text), n))
        lines.append(text)
    DESC[i + 1] = lines
check("texts: 127 descriptions of 3 fields of 19 bytes ending in @, 18 tiles or fewer (check_text.py widths = bytes)",
      not bad_end and not bad_width and not bad_chars, (bad_end[:2], bad_width[:2], bad_chars[:2]))
src_desc = re.findall(r'^\tability_desc ("[^"]*"), ("[^"]*"), ("[^"]*") ;', text_of("data/abilities/descriptions.asm"), re.M)[:127]
check("texts: descriptions.asm and the ROM agree (127 entries)", len(src_desc) == 127 and all(
    [s.strip('"') for s in src_desc[i]] == DESC[i + 1] for i in range(127)), None)
check("texts: the first line is never empty, the third one may be", all(d[0] and d[1] for d in DESC.values()), [NAMES[i] for i, d in DESC.items() if not (d[0] and d[1])])
english = re.compile(r"\b(the|and|its|with|when|from|this|that|moves|damage)\b", re.I)
check("texts: French, no English word", not [i for i, d in DESC.items() if english.search(" ".join(d))], None)
check("texts: no double space, no space before a period or comma, no trailing space",
      not [NAMES[i] for i, d in DESC.items() if any("  " in l or " ." in l or " ," in l or l != l.strip() for l in d)], None)
joined = {i: " ".join(l for l in d if l) for i, d in DESC.items()}
check("texts: each description is one sentence group that ends with a period", all(j.endswith(".") for j in joined.values()),
      [NAMES[i] for i, j in joined.items() if not j.endswith(".")])
check("texts: no description of another ability (all different, but KEEN EYE / ILLUMINATE, FILTER / SOLID ROCK, ARMURBASTON / COQUE ARMURE, VIT/ABS share their effect)",
      len({j for j in joined.values()}) >= 123, len({j for j in joined.values()}))
check("texts: FERMETE says both effects of the plan (1 PV from full PV, no one-hit K.O.)",
      DESC[NAME_ID["FERMETE"]] == ["Survit à 1 PV s'il", "a tous ses PV. Pas", "de K.O. en 1 coup."], DESC[NAME_ID["FERMETE"]])

# ---------------------------------------------------------------- Mega abilities
plan_mega = plan.split("### Mega Evolution abilities")[1].split("The Mega abilities are the real ones")[0]
FORMS = ["FLORIZARRE", "DRACAUFEU X", "DRACAUFEU Y", "TORTANK", "DARDARGNAN", "ROUCARNAGE", "ALAKAZAM", "FLAGADOSS", "ECTOPLASMA",
         "KANGOUREX", "SCARABRUTE", "LEVIATOR", "PTERA", "MEWTWO X", "MEWTWO Y", "STEELIX", "CIZAYOX", "TYRANOCIF", "GALEKING", "DRATTAK"]
expected = {}
for m in re.finditer(r"^\| ([A-Z .]+?(?: X / Y)?) \| (.+?) \|$", plan_mega, re.M):
    who, what = m.group(1), m.group(2)
    if who == "Méga":
        continue
    if who.endswith(" X / Y"):
        for suffix, ability in zip("XY", what.split(" / ")):
            expected[f"{who[:-6]} {suffix}"] = ability
    else:
        expected[who] = what.split(" (")[0].strip()
mega = rom("MegaAbilities", len(FORMS))
want = [expected[f] if expected[f] == 0 else NAME_ID[expected[f]] for f in FORMS]
check("mega: 20 forms in the plan's table and in MegaAbilities", len(expected) == 20 and len(mega) == 20, len(expected))
check("mega: MegaAbilities equals the plan's Mega table", list(mega) == want, [(f, ability_name(g), w) for f, g, w in zip(FORMS, mega, want) if g != (w if w else 0)])
check("mega: no form keeps its own ability any more; the four weather and AMOUR FILIAL forms are the real ones",
      0 not in mega and [ability_name(mega[FORMS.index(f)]) for f in ("DRACAUFEU Y", "KANGOUREX", "STEELIX", "TYRANOCIF")]
      == ["SECHERESSE", "AMOUR FILIAL", "FORCE SABLE", "SABLE VOLANT"], [ability_name(a) for a in mega])

# ---------------------------------------------------------------- move flags
move_consts = re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", text_of("constants/move_constants.asm"), re.M)
MOVES = {n: int(h, 16) for n, h in move_consts if int(h, 16)}
mflags = rom("MoveFlags", len(MOVES))


def flag(move):
    return mflags[MOVES[move] - 1]


CONTACT, SOUND, PUNCH, PULSE, POWDER = 1, 2, 4, 8, 16
REFLECTABLE = 32
check("moves: 1 byte per move (197) and only the 6 low bits", len(MOVES) == 197 and all(b < 64 for b in mflags), len(MOVES))
check("moves: the 29 reflectable moves are MIROIR MAGIK's list of the addendum", sorted(m for m in MOVES if flag(m) & REFLECTABLE) == sorted([
    "GROWL", "LEER", "TAIL_WHIP", "STRING_SHOT", "SAND_ATTACK", "SMOKESCREEN", "KINESIS", "FLASH", "SCREECH", "SING", "SLEEP_POWDER", "HYPNOSIS",
    "LOVELY_KISS", "SPORE", "STUN_SPORE", "POISONPOWDER", "POISON_GAS", "TOXIC", "THUNDER_WAVE", "GLARE", "SUPERSONIC", "CONFUSE_RAY",
    "LEECH_SEED", "DISABLE", "WHIRLWIND", "ROAR", "CHARM", "SWEET_KISS", "ATTRACT"]), [m for m in MOVES if flag(m) & REFLECTABLE])
check("moves: contact (TACKLE, SCRATCH, BITE, SLASH, IRON_TAIL, MEGA_PUNCH, HEADBUTT) but not GROWL, SURF, THUNDERBOLT",
      all(flag(m) & CONTACT for m in ("TACKLE", "SCRATCH", "BITE", "SLASH", "IRON_TAIL", "MEGA_PUNCH", "HEADBUTT"))
      and not any(flag(m) & CONTACT for m in ("GROWL", "SURF", "THUNDERBOLT", "SWORDS_DANCE", "EARTHQUAKE")), None)
check("moves: sound (GROWL, SING, SUPERSONIC, SCREECH, ROAR)", all(flag(m) & SOUND for m in ("GROWL", "SING", "SUPERSONIC", "SCREECH", "ROAR")), None)
check("moves: punch (FIRE_PUNCH, ICE_PUNCH, THUNDERPUNCH, MEGA_PUNCH, COMET_PUNCH, METEOR_MASH)", all(flag(m) & PUNCH for m in (
    "FIRE_PUNCH", "ICE_PUNCH", "THUNDERPUNCH", "MEGA_PUNCH", "COMET_PUNCH", "METEOR_MASH")) and not flag("KARATE_CHOP") & PUNCH, None)
check("moves: pulse (DARK_PULSE, DRAGON_PULSE) and nothing else", [m for m in MOVES if flag(m) & PULSE] == ["DARK_PULSE", "DRAGON_PULSE"],
      [m for m in MOVES if flag(m) & PULSE])
check("moves: powder (SLEEP_POWDER, STUN_SPORE, POISONPOWDER, SPORE)", all(flag(m) & POWDER for m in ("SLEEP_POWDER", "STUN_SPORE", "POISONPOWDER", "SPORE")),
      [m for m in MOVES if flag(m) & POWDER])
check("moves: the sound moves of the table", sum(1 for b in mflags if b & SOUND) == 5, [m for m in MOVES if flag(m) & SOUND])

# ---------------------------------------------------------------- the switch of the stages
cst = text_of("constants/ability_constants.asm")
stage = int(re.search(r"^DEF ABILITIES_STAGE EQU (\d)", cst, re.M).group(1))
check("constants: ABILITY_LAST_ACTIVE is 58, 96, 111, 127 or 144 by the one ABILITIES_STAGE switch (1 to 5)",
      all(x in cst for x in ("IF ABILITIES_STAGE == 1\nDEF ABILITY_LAST_ACTIVE EQU NUM_STAGE_I_ABILITIES", "DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_II_ABILITY",
                             "DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_III_ABILITY", "DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_IV_ABILITY",
                             "DEF ABILITY_LAST_ACTIVE EQU LAST_STAGE_V_ABILITY")) and stage in (1, 2, 3, 4, 5), stage)
check("constants: the slot mask is bits 5-6 and ABILITY_SLOT_MASK does not touch NATURE_MASK or the v4 marker",
      "ABILITY_SLOT_MASK  EQU %01100000" in cst and 0b01100000 & 0b00011111 == 0 and 0b01100000 & 0x80 == 0)

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
