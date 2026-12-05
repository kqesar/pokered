"""Helpers of the Lot 14w tests (tools/gx/tests/johto/b14w_*.py, docs/johto-wild-engine.md), on the DEBUG ROM.

Everything the tests compare the ROM with is parsed here from pokecrystal's OWN files (data/wild/*.asm), not from the converter's
output, so a converter bug shows as a failure; and small Python models of Crystal's rules (the fishing roll, the tree score and the
tree and rock encounters) that the ROM routines are checked against with scripted random numbers.
"""
import re
from pathlib import Path

CRYSTAL = Path("~/wd/pokecrystal").expanduser()
SPECIES_ALIAS = {"FARFETCH_D": "FARFETCHD", "MR__MIME": "MR_MIME"}


def species(C, name):
    return C(SPECIES_ALIAS.get(name, name))


def pct(expr):
    m = re.match(r"(\d+) percent(?: \+ (\d+))?$", expr.strip())
    return int(m.group(1)) * 0xFF // 100 + int(m.group(2) or 0)


# ---------------------------------------------------------------------------------------------- Crystal's fishing (data/wild/fish.asm)
def crystal_fish(root=CRYSTAL):
    """({group index 0..12: (chance, {rod: [(threshold, species or None, level, time group)]})}, [time rows (day, night)])."""
    text = (root / "data/wild/fish.asm").read_text()
    body = text.split("FishGroups:", 1)[1]
    groups = []
    for m in re.finditer(r"^\tfishgroup (.+?), \.(\w+),\s+\.(\w+),\s+\.(\w+)", body, re.M):
        groups.append((pct(m.group(1)), m.group(2), m.group(3), m.group(4)))
    tables, labels, rows = {}, [], None
    for raw in body.split("TimeFishGroups:")[0].splitlines():
        line = raw.split(";")[0].rstrip()
        m = re.match(r"^\.(\w+):$", line)
        if m:
            if rows is None or rows:
                labels, rows = [], []
            labels.append(m.group(1))
            tables[m.group(1)] = rows
            continue
        m = re.match(r"^\tdb\s+(.+?),\s+(time_group\s+\d+|\w+),?\s*(\d+)?$", line)
        if m and rows is not None:
            rows.append((pct(m.group(1)), m.group(2), m.group(3)))
    out = []
    for chance, o, g, su in groups:
        rods = {}
        for rod, name in enumerate((o, g, su)):
            rods[rod] = [(t, None, None, int(sp.split()[1])) if sp.startswith("time_group") else (t, sp, int(lv), None)
                         for t, sp, lv in tables[name]]
        out.append((chance, rods))
    time_rows = [((d, int(dl)), (n, int(nl))) for d, dl, n, nl, _ in
                 re.findall(r"^\tdb (\w+),\s+(\d+),\s+(\w+),\s+(\d+) ; (\d+)$", text.split("TimeFishGroups:")[1], re.M)]
    return out, time_rows


def fish_model(groups, time_rows, group, rod, tod, roll_bite, roll_pick):
    """Crystal's Fish with the two random numbers given: ('nobite',) or ('bite', species name, level)."""
    chance, rods = groups[group]
    if not roll_bite < chance:
        return ("nobite",)
    for threshold, sp, lv, tg in rods[rod]:
        if roll_pick <= threshold:
            if sp is None:
                (d, dl), (n, nl) = time_rows[tg]
                return ("bite",) + ((n, nl) if tod == 2 else (d, dl))
            return ("bite", sp, lv)
    raise AssertionError("no row")


# ---------------------------------------------------------------------------------------------- Crystal's trees (treemons.asm)
def crystal_trees(root=CRYSTAL):
    """(sets {name: [common rows, rare rows]} (the rock set: [rows]), {map const: (tree set, rock set)})."""
    tm = (root / "data/wild/treemons.asm").read_text()
    sets, cur = {}, None
    for raw in tm.splitlines():
        line = raw.strip()
        m = re.match(r"TreeMonSet_(\w+):", line)
        if m:
            cur = m.group(1).upper()
            sets[cur] = [[]]
            continue
        if cur is None:
            continue
        m = re.match(r"db\s+(-?\d+),?\s*(\w+)?,?\s*(\d+)?", line)
        if m:
            if m.group(1) == "-1":
                sets[cur].append([])
            else:
                sets[cur][-1].append((int(m.group(1)), m.group(2), int(m.group(3))))
    for k in sets:
        sets[k] = [t for t in sets[k] if t]
    maps = {}
    tmm = (root / "data/wild/treemon_maps.asm").read_text()
    for part, idx in (("TreeMonMaps:", 0), ("RockMonMaps:", 1)):
        seg = tmm.split(part)[1].split("db -1")[0]
        for m in re.finditer(r"treemon_map (\w+),\s+TREEMON_SET_(\w+)", seg):
            maps.setdefault(m.group(1), ["NONE", "NONE"])[idx] = m.group(2)
    return sets, {k: tuple(v) for k, v in maps.items()}


def tree_score(x, y, player_id):
    """Crystal's GetTreeScore: 0 bad, 1 good, 2 rare, for the tree at (x, y) (Crystal's coordinates: the map cell + 4)."""
    coord = ((x * y + x + y) // 5) % 10
    otid = player_id % 10
    d = coord - otid
    if d == 0:
        return 2
    if d < 0:
        d += 10
    return 1 if d < 5 else 0


def random_range(rolls, n):
    """The ROM's RandomRange: draws from `rolls` (an iterator) until one is below 256 - 256 % n, returns it mod n."""
    limit = 256 - 256 % n
    while True:
        r = next(rolls)
        if r < limit:
            return r % n


def select_tree_mon(rolls, table):
    a = random_range(rolls, 100)
    for p, sp, lv in table:
        if a < p:
            return sp, lv
        a -= p
    return None


def tree_model(rolls, sets, tree_set, score, rock=False):
    """Crystal's TreeMonEncounter / RockMonEncounter -> (species name, level) or None. `rolls` is an iterator."""
    if tree_set == "NONE":
        return None
    tables = sets[tree_set]
    if rock:
        if not random_range(rolls, 10) < 4:
            return None
        return select_tree_mon(rolls, tables[0])
    r = random_range(rolls, 10)
    if score == 0:
        return select_tree_mon(rolls, tables[0]) if r == 0 else None
    if score == 1:
        return select_tree_mon(rolls, tables[0]) if r < 5 else None
    return select_tree_mon(rolls, tables[1]) if r < 8 else None


# ---------------------------------------------------------------------------------------------- the random number generator
# the routines of engine/overworld/johto_wild.asm that draw random numbers, as (first label, label after the last one)
WILD_RANDOM_USERS = (("JohtoWaterLevelBuff", "JohtoNextTileWater"), ("JohtoFish", "JWRandomRange"), ("JWRandomRange", "JWTreeSet"))


def script_random(gx, queue, fallback=None, users=WILD_RANDOM_USERS):
    """Hook `Random`: a call from one of `users` (ranges of code, the wild routines) returns the next number of `queue` (consumed from
    the front); every other call (the VBlank handler, the NPCs, the animations a rod starts) is a no-op that returns `fallback` (default:
    hRandomAdd as it is). Returns an uninstall function."""
    rf, mem = gx.pb.register_file, gx.pb.memory
    bank, addr = gx.sym["Random"]
    ranges = [(gx.sym[a][0], gx.sym[a][1], gx.sym[b][1]) for a, b in users]
    bank_addr = gx.addr("hLoadedROMBank")
    hadd = gx.addr("hRandomAdd")

    def hook(_):
        sp = rf.SP
        ret = mem[sp] | mem[sp + 1] << 8
        rf.PC = ret
        rf.SP = sp + 2
        mine = any(mem[bank_addr] == b and lo <= ret < hi for b, lo, hi in ranges)
        if mine and queue:
            v = queue.pop(0)
            rf.A = v
        else:
            rf.A = mem[hadd] if fallback is None else fallback

    gx.pb.hook_register(bank, addr, hook, None)

    def uninstall():
        gx.pb.hook_deregister(bank, addr)
    return uninstall
