"""B9.12 level-up entries of the five new moves (data/pokemon/evos_moves.asm, docs/batch9-abilities-complete.md "How the
player learns them") and what they change:

  table      exactly the 36 entries of the addendum (18 DANSE PLUIE, 5 ZENITH, 9 TEMPETESABLE, 4 CHUTE NEIGE, 0 ATTRACTION) at
             the levels it lists, on no other species; every learnset of the game stays in increasing level order (the
             Move Reminder stops at the first level above the Pokémon's)
  reminder   MoveReminderBuildList (emulator): CARAPUCE offers DANSE PLUIE from level 21, not at 20; TARPAUD (level 1 entry)
             offers it at level 5; a Pokémon that knows it is not offered it again
  changed    no emulator: WriteMonMoves replayed on every wild slot and scripted gift / static Pokémon with and without the new
             entries; the list of those whose moves change is printed (the reviewer reads it). Review decision
             (docs/batch9-plan.md "B9.12 as built"): **trainers keep their 8.0 movesets**, WriteMonMoves skips $C1-$C5 for an
             enemy party under construction; wild and static Pokémon follow the new learnsets
  trainers   emulator: ReadTrainer for every trainer of the game gives the same species, levels and moves in this build as in
             the real 8.0 build (link_tools.ref80_dir); the post-game random trainers know none of the five; a wild Pokémon
             (LoadEnemyMonData) follows the new learnset"""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def text(path):
    return (REPO / path).read_text(encoding="utf-8")


NEW = ["RAIN_DANCE", "SUNNY_DAY", "SANDSTORM", "SNOWSCAPE", "ATTRACT"]
move_consts = {n: int(h, 16) for n, h in re.findall(r"^\tconst (\w+)\s*; ([0-9a-f]{2})$", text("constants/move_constants.asm"), re.M)}
species_names = re.findall(r'^\s*dname "([^"]*)"', text("data/pokemon/names.asm"), re.M)
species_consts = [n for n, _ in re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]{2})$", text("constants/pokemon_constants.asm"), re.M)]
NAME_TO_CONST = {}
for const in species_consts:
    pass
# French names are in the same order as the species indexes (index 1 = the first dname); the constants list is by index too
idx_const = {int(h, 16): n for n, h in re.findall(r"^\tconst (\w+)\s*; \$([0-9A-F]{2})$", text("constants/pokemon_constants.asm"), re.M)}
for i, fr in enumerate(species_names, 1):
    if i in idx_const:
        NAME_TO_CONST[fr] = idx_const[i]


def camel(const):
    return "".join(w.capitalize() for w in const.split("_"))


# ---------------------------------------------------------------- learnsets of the source
LEARNSET = {}   # species constant -> [(level, move constant)]
BLOCK = re.compile(r"^(\w+)EvosMoves:\n(.*?)(?=^\w+EvosMoves:|\Z)", re.M | re.S)
labels = {camel(c): c for c in idx_const.values()}
for m in BLOCK.finditer(text("data/pokemon/evos_moves.asm")):
    label, body = m.group(1), m.group(2)
    if label not in labels:
        continue
    learnset = body.split("; Learnset")[1]
    LEARNSET[labels[label]] = [(int(a), b) for a, b in re.findall(r"^\tdb (\d+), (\w+)$", learnset, re.M)]
check("every species has a learnset block in the source", len(LEARNSET) >= 193, len(LEARNSET))

# ---------------------------------------------------------------- the addendum's table
addendum = text("docs/batch9-abilities-complete.md").split("**Level-up**")[1].split("A wild or static Pokémon")[0]
DOC = {}
MOVE_FR = {"DANSE PLUIE": "RAIN_DANCE", "ZENITH": "SUNNY_DAY", "TEMPETESABLE": "SANDSTORM", "CHUTE NEIGE": "SNOWSCAPE", "ATTRACTION": "ATTRACT"}
for m in re.finditer(r"^\| ([A-Z ]+) \| (.+) \|$", addendum, re.M):
    if m.group(1) not in MOVE_FR:
        continue
    entries = []
    for item in m.group(2).split(", "):
        if item.strip() == "none (TM and egg only in the latest games)":
            continue
        name, level = item.rsplit(" ", 1)
        entries.append((NAME_TO_CONST[name.strip()], int(level)))
    DOC[MOVE_FR[m.group(1)]] = sorted(entries)
check("the addendum lists the five moves with 18 / 5 / 9 / 4 / 0 entries", [len(DOC.get(n, [])) for n in NEW] == [18, 5, 9, 4, 0],
      [len(DOC.get(n, [])) for n in NEW])
got = {n: sorted((sp, lv) for sp, ls in LEARNSET.items() for lv, mv in ls if mv == n) for n in NEW}
check("the learnsets hold exactly the 36 entries of the addendum, at its levels, on no other species",
      all(got[n] == DOC[n] for n in NEW) and sum(len(v) for v in got.values()) == 36,
      [(n, sorted(set(got[n]) ^ set(DOC[n]))) for n in NEW if got[n] != DOC[n]])
unsorted = [sp for sp, ls in LEARNSET.items() if [lv for lv, _ in ls] != sorted(lv for lv, _ in ls)]
check("every learnset is in increasing level order (the Move Reminder relies on it)", not unsorted, unsorted)
dup = [(sp, mv) for sp, ls in LEARNSET.items() for mv in {m for _, m in ls} if sum(1 for _, m in ls if m == mv) > 1]
check("no move is listed twice in a learnset", not dup, dup[:3])

# ---------------------------------------------------------------- WriteMonMoves replayed
BASE = {}
for path in (REPO / "data/pokemon/base_stats").glob("*.asm"):
    m = re.search(r"^\tdb ((?:\w+, ){3}\w+) ; level 1 learnset", path.read_text(encoding="utf-8"), re.M)
    if m:
        BASE[path.stem.upper()] = m.group(1).split(", ")
        d = re.search(r"^\tdb DEX_(\w+) ; pokedex id", path.read_text(encoding="utf-8"), re.M)
        if d:
            BASE["DEX_" + d.group(1)] = BASE[path.stem.upper()]
check("level-1 moves read for the species", len(BASE) > 190, len(BASE))


def base_moves(sp):
    key = sp.replace("_", "")
    cands = [sp, key]
    for c in cands:
        if c in BASE:
            return list(BASE[c])
    raise KeyError(sp)


def write_moves(sp, level, learnset):
    moves = base_moves(sp)
    for lv, mv in learnset:
        if lv > level:
            break
        if mv in moves:
            continue
        if "NO_MOVE" in moves:
            moves[moves.index("NO_MOVE")] = mv
        else:
            moves = moves[1:] + [mv]
    return moves


def old_learnset(sp):
    return [(lv, mv) for lv, mv in LEARNSET[sp] if mv not in NEW]


# the species used in data are written with the same constants (NIDORAN_M ...)
pairs = {}   # (species, level) -> [where]
TRAINER_PAIRS = set()


def add(sp, level, where):
    if sp in LEARNSET:
        pairs.setdefault((sp, level), []).append(where)


# trainers
sys.path.insert(0, str(REPO / "tools/gx"))
import trainer_tools as TT  # noqa: E402
for party in TT.parse_parties(text("data/trainers/parties.asm")):  # Lot 11.2 party format
    for mon in party["mons"]:
        add(mon["species"], mon["level"], f"trainer {party['label']}")
        if mon["species"] in LEARNSET:  # (the debug ROM's Jessie / James party has Johto species: no 9.12 learnset to compare)
            TRAINER_PAIRS.add((mon["species"], mon["level"]))
# wild: grass / water (level, species), rods
for path in sorted((REPO / "data/wild/maps").glob("*.asm")) + [REPO / "data/wild/good_rod.asm", REPO / "data/wild/super_rod.asm"]:
    for lv, sp in re.findall(r"^\tdb\s+(\d+),\s*(\w+)\s*$", path.read_text(encoding="utf-8"), re.M):
        add(sp, int(lv), f"wild {path.stem}")
# scripted gifts and static encounters: lb bc, SPECIES, LEVEL
for path in sorted((REPO / "scripts").glob("*.asm")) + sorted((REPO / "engine").rglob("*.asm")) + [REPO / "data/events/trades.asm"]:
    for sp, lv in re.findall(r"^\s*lb bc, ([A-Z][A-Z_0-9]+), (\d+)\b", path.read_text(encoding="utf-8"), re.M):
        add(sp, int(lv), f"gift or static ({path.stem})")

changed = []
for (sp, lv), where in sorted(pairs.items()):
    wild = [w for w in where if not w.startswith("trainer")]
    if not wild:
        continue
    new, old = write_moves(sp, lv, LEARNSET[sp]), write_moves(sp, lv, old_learnset(sp))
    if new != old:
        changed.append((sp, lv, old, new, wild))
trainer_would_change = sorted((sp, lv) for (sp, lv) in TRAINER_PAIRS if write_moves(sp, lv, LEARNSET[sp]) != write_moves(sp, lv, old_learnset(sp)))
print(f"{len(pairs)} (species, level) pairs in trainers, wild slots, gifts and statics: {len(changed)} wild / static pairs change moveset; "
      f"{len(trainer_would_change)} trainer pairs would have, and are pinned to their 8.0 moves")
for sp, lv, old, new, where in changed:
    gained = [m for m in new if m not in old]
    print(f"  {sp} level {lv}: gains {', '.join(gained)} (loses {', '.join(m for m in old if m not in new) or '-'}) <- {', '.join(sorted(set(where)))}")
check("the model: trainer pairs that the new learnsets would have changed exist, and the rule pins them (the real ReadTrainer is checked below)",
      len(trainer_would_change) > 0, len(trainer_would_change))
check("the rule of the addendum holds for a wild DUGTRIO: at 31 it knows TEMPETESABLE, at 29 it does not",
      "SANDSTORM" in write_moves("DUGTRIO", 31, LEARNSET["DUGTRIO"]) and "SANDSTORM" not in write_moves("DUGTRIO", 29, LEARNSET["DUGTRIO"]),
      write_moves("DUGTRIO", 31, LEARNSET["DUGTRIO"]))
check("the changed wild / static Pokémon are all species of the 36 entries", all(sp in {s for n in NEW for s, _ in DOC[n]} for sp, *_ in changed))

# ---------------------------------------------------------------- the Move Reminder (emulator)
if "--static" in sys.argv:
    print("ALL OK" if ok else "SOME FAILED")
    sys.exit(0 if ok else 1)

from harness import GX  # noqa: E402

gx = GX("b912_learnsets", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
STRUCT = gx.addr("wPartyMon1")
MON_MOVES, MON_LEVEL = C("MON_MOVES", "MON_LEVEL")
list_addr = gx.addr("wBuffer") + 1  # wTutorMoveList


def reminder(species, level, known=(0, 0, 0, 0)):
    gx.w8("wPartyMon1Species", species)
    gx.w8("wPartySpecies", species)
    gx.w8("wCurPartySpecies", species)
    gx.set_mem(STRUCT + MON_LEVEL, level)
    for i, mv in enumerate(known):
        gx.set_mem(STRUCT + MON_MOVES + i, mv)
    gx.w8("wWhichPokemon", 0)
    gx.call("MoveReminderBuildList")
    n = gx.mem(list_addr)
    return [gx.mem(list_addr + 1 + i) for i in range(n)]


RAIN = C("RAIN_DANCE")
sq = C("SQUIRTLE")
check("reminder: CARAPUCE (SQUIRTLE) level 21 is offered DANSE PLUIE", RAIN in reminder(sq, 21))
check("reminder: ... level 20 is not", RAIN not in reminder(sq, 20))
check("reminder: ... a Pokémon that already knows it is not offered it again", RAIN not in reminder(sq, 30, (RAIN, 0, 0, 0)))
check("reminder: TARPAUD (POLITOED, a level 1 entry) is offered it at level 5", RAIN in reminder(C("POLITOED"), 5))
check("reminder: a species with no entry (PIDGEY) is never offered one of the five", not set(reminder(C("PIDGEY"), 100)) & {C(n) for n in NEW})

# ---------------------------------------------------------------- trainers keep their 8.0 movesets (real ReadTrainer, both builds)
import os  # noqa: E402
import link_tools as L  # noqa: E402

ENEMY = gx.addr("wEnemyMons")
STRUCT_LEN = 44
classes = [f"{c}Data" for c, _ in TT.party_counts(text("data/trainers/parties.asm"), True)]
counts = [n for _, n in TT.party_counts(text("data/trainers/parties.asm"), True)]
check("trainer classes read from parties.asm", len(classes) >= 40 and sum(counts) > 300, (len(classes), sum(counts)))


def party_moves(g, cls, no, old=False):
    def setup():  # set at the instant of the call and cleared at its return: with wCurOpponent set during the game's own
        # frames, the overworld starts the battle by itself (whether it does depends on the frame count, so the party
        # moves of a trainer changed with any shift of the debug ROM's cycles)
        if old:  # a build before 11.2 (the 8.0 reference): the class + OPP_ID_OFFSET in wCurOpponent
            g.w8("wCurOpponent", 200 + cls)
        else:
            g.set_opponent_trainer(cls)
        g.w8("wTrainerNo", no)
        if cls == C("RIVAL3"):  # the Champion's starter move follows the starter: the party number says which
            g.w8("wRivalStarter", [C("STARTER2"), C("STARTER3"), C("STARTER1")][(no - 1) % 3])
        g.w8("wLoneAttackNo", 0)
        g.w8("wLinkState", 0)
        g.w8("wIsInBattle", 0)  # InitBattleCommon calls ReadTrainer before it sets TRAINER_BATTLE

    g.call("ReadTrainer", max_frames=900, on_start=setup, on_return=lambda: g.w8("wCurOpponent", 0))
    return [(g.r8("wEnemyPartySpecies", i), tuple(g.mem(ENEMY + i * STRUCT_LEN + MON_MOVES + k) for k in range(4)),
             g.mem(ENEMY + i * STRUCT_LEN + MON_LEVEL)) for i in range(g.r8("wEnemyPartyCount"))]


AFTER_80 = {"JessieJamesData", "YellowData"}  # classes added after 8.0: B10.3 Jessie and James, 11.x Yellow (the straw-hat healer)
AFTER_80_PARTIES = {("GiovanniData", 5)}  # parties added after 8.0 (debug ROM only): Lot 15c, Giovanni in the Radio Tower
ref = L.ref80_dir() if os.environ.get("GX_WORKDIR") else None
if ref is None:  # CI checks out without tags
    print("SKIP the comparison with the real 8.0 build: the gx-8.0 tag cannot be had here (missing, build failed or SHA1 not 8.0's)")
else:
    g80 = GX("b912_learnsets_80", rom_dir=ref, video=False)
    g80.boot_debug()
    diff, n_trainers, gained = [], 0, 0
    for cls, count in enumerate(counts, 1):
        for no in range(1, count + 1):
            a = party_moves(gx, cls, no)
            if classes[cls - 1] in AFTER_80 or (classes[cls - 1], no) in AFTER_80_PARTIES:  # a class or party the 8.0 build does not have: only the "no new move" count applies
                gained += sum(1 for _, mv, _ in a for m in mv if C("RAIN_DANCE") <= m <= C("ATTRACT"))
                continue
            b = party_moves(g80, cls, no, old=True)
            n_trainers += 1
            if a != b:
                diff.append((classes[cls - 1], no, [(x[0], x[1], y[1]) for x, y in zip(a, b) if x != y][:2]))
            gained += sum(1 for _, mv, _ in a for m in mv if C("RAIN_DANCE") <= m <= C("ATTRACT"))
    check(f"all {n_trainers} trainers (bosses, rematches, every class): the same species, levels and moves as the real 8.0 build",
          not diff and n_trainers > 300, diff[:3])
    check("... and no enemy Pokémon of any trainer knows one of the five new moves", gained == 0, gained)
    g80.close()
# post-game generated trainers: 20 draws, none knows a new move
bad = 0
for _ in range(20):
    def setup():  # at the instant of the call, cleared at its return: a wCurOpponent left set across frames starts a battle
        gx.set_opponent_trainer(1)
        gx.w8("wTrainerNo", C("RANDOM_TRAINER_NO"))
        gx.w8("wIsInBattle", 0)
        gx.w8("wPartyCount", 6)
        for i in range(6):
            gx.w8("wPartyMon1Level", 100, i * STRUCT_LEN)
    gx.call("ReadTrainer", max_frames=900, on_start=setup, on_return=lambda: gx.w8("wCurOpponent", 0))
    bad += sum(1 for i in range(gx.r8("wEnemyPartyCount")) for j in range(4)
               if C("RAIN_DANCE") <= gx.mem(ENEMY + i * STRUCT_LEN + MON_MOVES + j) <= C("ATTRACT"))
check("the post-game random trainers (20 teams of 6, level 100) know none of the five", bad == 0, bad)

MOVE_NAME = {0: "NO_MOVE"}
MOVE_NAME.update({v: k for k, v in move_consts.items()})


def wild_moves(sp_name, level):
    """The real wild path: LoadEnemyMonData with wIsInBattle 1 (InitWildBattle) writes the moves with WriteMonMoves."""
    gx.w8("wIsInBattle", 1)
    gx.w8("wMonDataLocation", 0)
    gx.w8("wEnemyMonSpecies2", C(sp_name))
    gx.w8("wCurPartySpecies", C(sp_name))
    gx.w8("wCurEnemyLevel", level)
    gx.call("LoadEnemyMonData", max_frames=900)
    return [MOVE_NAME[gx.r8("wEnemyMonMoves", k)] for k in range(4)]


for sp_name, lv in (("DUGTRIO", 31), ("TYRANITAR", 82), ("SQUIRTLE", 21), ("ZAPDOS", 74)):
    new, old = write_moves(sp_name, lv, LEARNSET[sp_name]), write_moves(sp_name, lv, old_learnset(sp_name))
    wild = wild_moves(sp_name, lv)
    check(f"a wild {sp_name} level {lv} follows the new learnset (LoadEnemyMonData): {wild}", wild == new and new != old, (wild, new, old))
gx.close()
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
