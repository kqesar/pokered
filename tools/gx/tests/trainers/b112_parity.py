"""11.2: parity of the trainer parties. ReadTrainer of the base (the tree 11.2 was cut from, built from git) and of the
current ROM build the same enemy party for every Kanto trainer: count, species, every struct byte (levels, moves and
PP, held items, natures, DVs, stats), nicknames, prize money. Also under HARD (the level bonus), with every gym lone
move on the parties that took one, with the Champion's starter in step with its party, for the mirror match, and
for the random trainer (the pool, the level range, no item)."""
import re
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import trainer_tools as T

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


base_dir = T.build_base()
old = GX("b112_parity_old", video=False, rom_dir=base_dir)
new = GX("b112_parity_new", video=False)
for g in (old, new):
    g.boot_debug()
    g.encounters = False
    # the player's ID is rolled at boot (Random, frame-timed) and is the OT ID of every trainer mon: the same in both builds
    g.w8("wPlayerID", 0x12)
    g.w8("wPlayerID", 0x34, 1)

old_text = T.old_source()
new_text = (REPO / "data/trainers/parties.asm").read_text()
new_text = re.sub(r"^IF DEF\(_DEBUG\).*?^ENDC\n", "", new_text, flags=re.M | re.S)  # (debug-only Johto parties: Jessie / James' fifth, 14a; the Kanto ones are compared)
oc, nc = T.party_counts(old_text, False), T.party_counts(new_text, True)
nc = nc[:len(oc)]  # (classes added since the base, Yellow after Jessie and James, have no old party to compare)
# Lot 16: Johto's parties are in the release, appended after the Kanto ones of their class (Giovanni's answer to the Radio Tower, Jessie and James'
# Johto teams, Yellow's second): the Kanto parties 1..n are the ones compared, a class may have more
check("source: the same classes, in the same order, with at least the same parties (Johto's follow them)",
      [a[0] for a in oc] == [b[0] for b in nc] and all(b[1] >= a[1] for a, b in zip(oc, nc)),
      [(a, b) for a, b in zip(oc, nc) if a[0] != b[0] or b[1] < a[1]][:3])
total = sum(n for _, n in oc)
check("source: 410 parties in 48 classes", total == 410 and len(oc) == 48, (total, len(oc)))

special = set(T.old_special_classes(old_text))
# wLoneAttackNo is set only by the 8 gym scripts and zeroed on every map entry. Before 11.2 ReadTrainer also gave the lone
# move to the other "$FF" parties (the Elite Four, the rivals, Oak, Giovanni's first two) when it was not 0: unreachable,
# and with the Elite Four's moves now in their records the two would stack, so only the leaders are run with it.
LONE_CLASSES = {"Brock", "Misty", "LtSurge", "Erika", "Koga", "Sabrina", "Blaine", "Giovanni"}
labels = [c for c, _ in oc]
cls_id = {lab: i + 1 for i, lab in enumerate(labels)}
rival3 = cls_id["Rival3"]
starters = [new.const("STARTER2"), new.const("STARTER3"), new.const("STARTER1")]  # parties 1, 2, 3 (and the rematches)

bad = []
n_runs = 0
for lab, count in oc:
    cid = cls_id[lab]
    for no in range(1, count + 1):
        starter = starters[(no - 1) % 3] if cid == rival3 else 0
        combos = [(0, False), (0, True)]
        if lab in LONE_CLASSES:
            combos += [(lone, False) for lone in range(1, 9)]
        for lone, hard in combos:
            a = T.dump_party(old, False, cid, no, lone, starter, hard)
            b = T.dump_party(new, True, cid, no, lone, starter, hard)
            n_runs += 1
            if a != b:
                bad.append((lab, no, lone, hard))
check(f"parity: {n_runs} dumps of the 410 parties (normal, HARD, every lone move on the special classes)",
      not bad, bad[:5])

# the Elite Four's and the Champion's moves came from code: the dumps above cover them, name the facts too
SKY, BLIZ = new.const("SKY_ATTACK"), new.const("BLIZZARD")
moves = new.const("MON_MOVES")
T.dump_party(new, True, rival3, 1, 0, starters[0], False)
base1 = new.addr("wEnemyMon1")
check("champion: Pidgeot has Sky Attack in slot 3, Blastoise Blizzard", new.mem(base1 + moves + 2) == SKY
      and new.mem(base1 + 5 * 44 + moves + 2) == BLIZ, (new.mem(base1 + moves + 2), new.mem(base1 + 5 * 44 + moves + 2)))
T.dump_party(new, True, cls_id["Lorelei"], 1, 0, 0, False)
check("lorelei: Lapras has Blizzard in slot 3", new.mem(base1 + 4 * 44 + moves + 2) == BLIZ)

# ---------------------------------------------------------------- the generated parties
oak = cls_id["ProfOak"]
MIRROR = new.const("MIRROR_TRAINER_NO")
RANDOM = new.const("RANDOM_TRAINER_NO")
# the debug party is drawn at boot (natures, ability slots): give the base the same one
for name, n in (("wPartyCount", 8), ("wPartyMons", 6 * 44), ("wPartyMonNicks", 6 * 11)):
    for i in range(n):
        old.w8(name, new.r8(name, i), i)
a = T.dump_party(old, False, oak, MIRROR)
b = T.dump_party(new, True, oak, MIRROR)
check("mirror match: the player's party copied the same way", a == b and a[0] > 0, a[0])
pool = set(re.findall(r"[A-Z][A-Z0-9_]+", " ".join(l for l in (REPO / "data/trainers/random_pool.asm").read_text().split("\n") if l.startswith(("\tdb", "\tdw")))))
LEVEL, ITEM = new.const("MON_LEVEL"), new.const("MON_ITEM")
for g, isnew in ((old, False), (new, True)):
    d = T.dump_party(g, isnew, cls_id["CooltrainerM"], RANDOM)
    n = d[0]
    species = [g.species.get(d[1 + i]) for i in range(n)]
    lv = [d[8 + i * 44 + LEVEL] for i in range(n)]
    best = max(g.r8("wPartyMon1Level", i * 44) for i in range(g.r8("wPartyCount")))
    tag = "11.2" if isnew else "base"
    check(f"random trainer ({tag}): 6 different species of the pool, levels best-3..best",
          n == 6 and len(set(species)) == 6 and all(s in pool for s in species)
          and all(best - 3 <= x <= best or x == 5 for x in lv), (species, lv, best))
    items = [d[8 + i * 44 + ITEM] for i in range(n)]
    check(f"random trainer ({tag}): no held item", all(i == 0 for i in items), items)

for g in (old, new):
    g.close()
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
