"""B6.4 review fixes, Bill's PC.

  - the PC lists (RETIRER, STOCKER, RELACHER) print no level for an egg, as the party menu
    does; a mon's level is still there;
  - RELACHER refuses an egg ("On ne relâche pas un OEUF!", as Crystal does) and lists the
    box again; a mon is still released (the egg stays in the box);
  - deposit / withdraw loops (MoveMon + RemovePokemon, as the PC does them): eggs and
    twins (the same struct as a real mon of that species) go into the box and come back
    through every slot; an egg comes back as EGG in the list with the same struct as its twin
    (level and stats computed from the species, 0 HP), the names and trainers kept;
  - a full party refuses a withdrawal and a full box a deposit (carry), changing nothing.

GX_ROM_DIR (another build, e.g. the commit before the fixes) runs it against that ROM: the
captures are named "before"."""
import os, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

TAG = "before" if os.environ.get("GX_ROM_DIR") else "after"
gx = GX("b64fix", video=False, feature="breeding")
gx.boot_debug()
gx.encounters = False
C = gx.const
EGG = C("EGG")
M = "HandleMenuInput"
gx.watch(M)
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def carry(r):
    return bool(r["F"] & 0x10)


def party_sp(i):
    return gx.mem(gx.addr("wPartySpecies") + i)


def box_sp(i):
    return gx.mem(gx.addr("wBoxSpecies") + i)


def box_put(i, slot, level):
    """Copy party mon `slot` (struct, list entry, name, OT) to box slot i."""
    for k in range(33):
        gx.set_mem(gx.addr("wBoxMon1") + i * 33 + k, gx.mem(gx.addr("wPartyMon1") + slot * 44 + k))
    gx.set_mem(gx.addr("wBoxSpecies") + i, party_sp(slot))
    for k in range(11):
        gx.set_mem(gx.addr("wBoxMonOT") + i * 11 + k, gx.mem(gx.addr("wPartyMonOT") + slot * 11 + k))
        gx.set_mem(gx.addr("wBoxMonNicks") + i * 11 + k, gx.mem(gx.addr("wPartyMonNicks") + slot * 11 + k))
    gx.w8("wBoxMon1BoxLevel", level, i * 33)


def row(r, c=0, n=20):
    return gx.screen_text(c, r, n)


def open_pc():
    gx.set_event("EVENT_GOT_BOX_LINK", True)
    gx.start_menu("PC")
    gx.until_called(M, None, max_frames=900)
    gx.tick(20)
    gx.press("a", after=30)
    gx.a_until(lambda: gx.on_screen("STOCKER"), 20, gap=40)
    gx.tick(20)


def list_of(entry):
    """From the PC menu: open the list of RETIRER (0), STOCKER (1) or RELACHER (2)."""
    gx.menu_select(entry)
    gx.press("a", after=1)
    gx.until_called(M, None, max_frames=300)
    gx.tick(30)


def say(until, presses=400, shot=None):
    """The distinct lines of the text box seen, A pressed every 40 frames, until one has `until`.
    shot: a capture name, taken when the first text is complete."""
    seen = []
    for k in range(presses):
        gx.tick()
        line = " ".join(gx.screen_text(1, y, 18).strip() for y in range(13, 17)).strip()
        if line and line not in seen:
            seen.append(line)
            if shot and len(seen) == 1:
                gx.tick(60)
                gx.snap(shot)
                shot = None
        if any(until in s for s in seen):
            break
        if k % 40 == 39:
            gx.press("a", after=0)
    return " | ".join(seen)


# ---------------------------------------------------------------- the lists and RELACHER
# party: Mewtwo, an egg (Pikachu, struct level 7), Kadabra, Mew, Roucool (5 mons: one place
# is free for RETIRER); box: Kadabra (level 20), an egg of Eevee (box level 5)
party_level = [gx.r8("wPartyMon1Level", i * 44) for i in range(5)]
gx.make_egg(1, cycles=3, species="PIKACHU")
gx.w8("wPartyMon1Level", 7, 44)
gx.w8("wPartyCount", 5)
gx.set_mem(gx.addr("wPartySpecies") + 5, 0xFF)
box_put(0, 3, 20)
gx.make_egg(1, cycles=40, species="EEVEE", where="box")
gx.w8("wBoxMon1BoxLevel", 5, 33)
gx.set_mem(gx.addr("wBoxSpecies") + 2, 0xFF)
gx.w8("wBoxCount", 2)
open_pc()

list_of(0)  # RETIRER: box = [Kadabra, egg]
gx.snap(f"pc_withdraw_list_{TAG}")
check("RETIRER: a mon's level is printed", "20" in row(5, 9, 10), row(5))
check("RETIRER: the egg's row has its name and no level",
      "OEUF" in row(6) and row(7, 9, 10).strip() == "", (row(6), row(7)))
gx.press("b", after=40)
gx.until_called(M, None, max_frames=300)
gx.tick(20)

list_of(1)  # STOCKER: party = [Mewtwo, egg, ...]
gx.snap(f"pc_deposit_list_{TAG}")
check("STOCKER: a mon's level is printed", any(ch.isdigit() for ch in row(5, 8, 11)), row(5))
check("STOCKER: the egg's row has its name and no level",
      "OEUF" in row(6) and row(7, 9, 10).strip() == "", (row(6), row(7)))
gx.press("b", after=40)
gx.until_called(M, None, max_frames=300)
gx.tick(20)

list_of(2)  # RELACHER: box = [Kadabra, egg]
gx.menu_select(1)  # the egg
gx.press("a", after=1)
text = say("relâche pas", 200, shot=f"pc_release_egg_{TAG}")
check("RELACHER: an egg is refused with its text", "relâche pas" in text and "OEUF" in text, text)
refused = "relâche pas" in text
check("... nothing was released", gx.r8("wBoxCount") == 2 and box_sp(1) == EGG, gx.r8("wBoxCount"))
if refused:
    gx.press("a", after=60)
    gx.until_called(M, None, max_frames=300)
    gx.tick(20)
    check("... the list is back", gx.on_screen("OEUF") and gx.on_screen("RETOUR"), row(6))
    gx.menu_select(0)  # Kadabra: released as before
    gx.press("a", after=1)
    gx.a_until(lambda: gx.r8("wBoxCount") == 1, 12, gap=40)
    check("RELACHER: a mon is still released, the egg stays", gx.r8("wBoxCount") == 1 and box_sp(0) == EGG,
          (gx.r8("wBoxCount"), hex(box_sp(0))))
gx.close()

# ---------------------------------------------------------------- deposit / withdraw loops
gx = GX("b64fix_loop", video=False, feature="breeding")
gx.boot_debug()
C = gx.const
EGG = C("EGG")
BOX_TO_PARTY, PARTY_TO_BOX = C("BOX_TO_PARTY"), C("PARTY_TO_BOX")


def deposit(i):
    gx.w8("wWhichPokemon", i)
    gx.w8("wCurPartySpecies", party_sp(i))
    gx.w8("wMoveMonType", PARTY_TO_BOX)
    r = gx.call("MoveMon")
    if not carry(r):
        gx.w8("wRemoveMonFromBox", 0)
        gx.w8("wWhichPokemon", i)
        gx.call("RemovePokemon")
    return carry(r)


def withdraw(i):
    gx.w8("wWhichPokemon", i)
    gx.w8("wCurPartySpecies", box_sp(i))
    gx.w8("wMoveMonType", BOX_TO_PARTY)
    r = gx.call("MoveMon")
    if not carry(r):
        gx.w8("wRemoveMonFromBox", 1)
        gx.w8("wWhichPokemon", i)
        gx.call("RemovePokemon")
    return carry(r)


def struct(i):
    return bytes(gx.mem(gx.addr("wPartyMon1") + i * 44 + k) for k in range(44))


def text(label, i, n=11):
    return bytes(gx.mem(gx.addr(label) + i * n + k) for k in range(n))


def lists():
    return (gx.r8("wPartyCount"), bytes(party_sp(i) for i in range(7)), gx.r8("wBoxCount"),
            bytes(box_sp(i) for i in range(21)))


# party: Mewtwo, egg of Pikachu, egg of Eevee, twin of the Pikachu egg, twin of the Eevee egg,
# Roucool. A twin has the struct of the egg and the real species in the list.
gx.make_egg(1, cycles=11, species="PIKACHU")
gx.make_egg(2, cycles=22, species="EEVEE")
for i, egg in ((3, 1), (4, 2)):
    for k in range(44):
        gx.set_mem(gx.addr("wPartyMon1") + i * 44 + k, gx.mem(gx.addr("wPartyMon1") + egg * 44 + k))
    for k in range(11):
        gx.set_mem(gx.addr("wPartyMonOT") + i * 11 + k, gx.mem(gx.addr("wPartyMonOT") + egg * 11 + k))
        gx.set_mem(gx.addr("wPartyMonNicks") + i * 11 + k, gx.mem(gx.addr("wPartyMonNicks") + egg * 11 + k))
    gx.set_mem(gx.addr("wPartySpecies") + i, gx.mem(gx.addr("wPartyMon1") + egg * 44))
for i in (1, 2, 3, 4):
    gx.w8("wPartyMon1Level", 1, i * 44)  # a level that withdrawing must recompute (from the exp)
    for k in range(3):
        gx.w8("wPartyMon1Exp", (0, 1, 0x2C)[k], i * 44 + k)  # 300 exp: level 6 (Medium Fast)
orig = {i: struct(i) for i in (1, 2)}
names = {i: (text("wPartyMonNicks", i), text("wPartyMonOT", i)) for i in (1, 2)}
first, last = party_sp(0), party_sp(5)
check("setup: two eggs, two twins", [party_sp(i) for i in (1, 2, 3, 4)] ==
      [EGG, EGG, C("PIKACHU"), C("EEVEE")], [hex(party_sp(i)) for i in range(6)])

for _ in range(4):  # slot 1 four times: egg, egg, twin, twin
    check("deposit", not deposit(1))
check("deposited: the party keeps two mons, the box has the four in order",
      gx.r8("wPartyCount") == 2 and gx.r8("wBoxCount") == 4
      and [box_sp(i) for i in range(4)] == [EGG, EGG, C("PIKACHU"), C("EEVEE")],
      [hex(box_sp(i)) for i in range(5)])
check("... the box eggs keep species, counter, name, trainer",
      all(bytes(gx.mem(gx.addr("wBoxMon1") + (i - 1) * 33 + k) for k in (*range(3), *range(4, 33)))
          == orig[i][:3] + orig[i][4:33]  # (the box level, 3, is the party level)
          and text("wBoxMonNicks", i - 1) == names[i][0] and text("wBoxMonOT", i - 1) == names[i][1]
          for i in (1, 2)))
for _ in range(4):  # slot 0 four times: back in the same order
    check("withdraw", not withdraw(0))
check("withdrawn: 6 in the party, the box empty, the list EGG EGG then the two species",
      gx.r8("wPartyCount") == 6 and gx.r8("wBoxCount") == 0
      and [party_sp(i) for i in range(6)] == [first, last, EGG, EGG, C("PIKACHU"), C("EEVEE")],
      [hex(party_sp(i)) for i in range(7)])
for egg, twin, was in ((2, 4, 1), (3, 5, 2)):
    e, t = struct(egg), struct(twin)
    level, maxhp = gx.r8("wPartyMon1Level", egg * 44), gx.r16("wPartyMon1MaxHP", egg * 44)
    check(f"withdrawn egg (slot {egg}) = its twin (slot {twin}): the same struct, so the level (6, from the "
          f"exp) and the stats come from the species; 0 HP",
          e[:5] + e[7:] == t[:5] + t[7:] and level == 6 and maxhp > 0 and gx.r16("wPartyMon1HP", egg * 44) == 0,
          f"level {level}, MaxHP {maxhp}, {'equal' if e[:5] + e[7:] == t[:5] + t[7:] else 'different: ' + e.hex() + ' / ' + t.hex()}")
    # B10.6c: bytes 5-6, the types: the twin gets the species' since the withdrawal copies the header's, the egg keeps what the
    # box held (an egg is never refreshed; the fixture's are arbitrary)
    check("... the egg keeps its types as stored, its twin gets the species' (B10.6c)",
          e[5:7] == orig[was][5:7] and t[5:7] != orig[was][5:7], (e[5:7].hex(), t[5:7].hex(), orig[was][5:7].hex()))
    check("... and what the box keeps: species, counter, moves, ID, exp, DVs, PP",
          e[:3] + e[4:5] + e[7:33] == orig[was][:3] + orig[was][4:5] + orig[was][7:33], (e.hex(), orig[was].hex()))
    check("... name and trainer", (text("wPartyMonNicks", egg), text("wPartyMonOT", egg)) == names[was])

# ---------------------------------------------------------------- full party, full box
box_put(0, 2, 6)  # an egg in the box, the party is full
gx.w8("wBoxCount", 1)
gx.set_mem(gx.addr("wBoxSpecies") + 1, 0xFF)
before, structs = lists(), [struct(i) for i in range(6)]
r = withdraw(0)
check("a full party refuses a withdrawal (carry), nothing changes",
      r and lists() == before and [struct(i) for i in range(6)] == structs, lists())
for k in range(19):  # the box up to 19 entries
    box_put(k, 2, 6)
gx.set_mem(gx.addr("wBoxSpecies") + 19, 0xFF)
gx.w8("wBoxCount", 19)
check("the 20th goes into the box", not deposit(3) and gx.r8("wBoxCount") == 20 and gx.r8("wPartyCount") == 5,
      (gx.r8("wBoxCount"), gx.r8("wPartyCount")))
before = lists()
r = deposit(3)
check("a full box refuses a deposit (carry), nothing changes", r and lists() == before, lists())
gx.close()
print("all OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
