"""B6.6: breeding and the save (release ROM, the version 2 save of the build before B6.3).

fixtures/v2_205ed4d4.sav has four mons in the party and one in the gentleman's slot. After CONTINUE:
  - version 4, the breeding state (egg ready, draw running, steps, compatibility) is zero in both copies;
  - two compatible mons kept by the two keepers (a PIDGEY and a PIDGEOTTO from the party, DVs of a male and a
    female): the draw runs; START > SAVE writes it (the file's saved copy = the play copy, checksum right);
  - the file loaded again: flags, steps, compatibility and both slots as saved;
  - the egg is ready (3 steps with `Random` forced), START > SAVE with the egg pending, file loaded: still pending;
  - the old man gives it, the game is reset WITHOUT saving: the egg is not in the party and is ready again (the
    saved state: never the egg twice, never none), then it is given again, saved, and the file loaded has the
    egg in the party (EGG in the list, the real species in the struct, the hatch counter, OEUF) and the draw
    running again."""
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import breeding_tools as B
import daycare_tools as D
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b66_old_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def load(name, sav, rtc):
    gx = GX(name, debug=False, sav=sav, rtc=rtc, feature="breeding")
    gx.encounters = False
    assert gx.continue_game()
    gx.settle(stable=20)
    D.watch(gx)
    return gx


def into_room(gx):
    x, y = gx.warp_door(0, "DAYCARE", 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)


def block(gx, copy="Play"):
    return gx.sram(1, S.A(f"sGXExt{copy}"), 128)


def breed_bytes(raw):
    """(flags, steps, compatibility) of one copy of the block."""
    return tuple(raw[56:59])


male, female = (0xFF, 0xFF), (0x00, 0x00)
gx = load("b66_old_save", FIX / "v2_205ed4d4.sav", FIX / "v2_205ed4d4.rtc")
C = gx.const
check("version 7 (the migrations of Batch 7, B9.3 Lot 11.1 and Lot 15d on a version 2 file)", gx.r8("wGXSaveVersion") & 0x7F == gx.const("GX_SAVE_VERSION") == 7)
check("the breeding state is zero in both copies (the block was made empty)", breed_bytes(block(gx)) == (0, 0, 0)
      and breed_bytes(block(gx, "Saved")) == (0, 0, 0), (block(gx)[56:59].hex(), block(gx, "Saved")[56:59].hex()))
check("no egg in the party, none pending", all(gx.r8("wPartySpecies", i) != C("EGG") for i in range(gx.r8("wPartyCount"))) and not B.flags(gx)[0])
party0 = D.party_names(gx)
print("party:", party0)
gx.snap("loaded")

# ---------------------------------------------------------------- a pair through the real scripts
into_room(gx)
D.set_money(gx, 99999)
s1 = D.slot1(gx)
if s1["in_use"]:        # the gentleman's old mon goes back to the party to free his slot
    D.converse(gx, "gentleman", ["yes"])
    check("the gentleman's old mon is back (his slot is free)", D.slot1(gx)["in_use"] == 0)
n = gx.r8("wPartyCount")
assert n <= 5, party0


def make_mon(i, species, dvs):
    base = gx.addr("wPartyMon1") + i * 44
    gx.w8("wPartySpecies", C(species), i)
    gx.set_mem(base, C(species))
    gx.set_mem(base + C("MON_DVS"), dvs[0])
    gx.set_mem(base + C("MON_DVS") + 1, dvs[1])
    gx.set_mem(base + C("MON_MOVES"), C("TACKLE"))
    for k in range(1, 4):
        gx.set_mem(base + C("MON_MOVES") + k, 0)
    gx.set_mem(base + C("MON_PP"), 35)


make_mon(n - 1, "PIDGEY", male)
make_mon(n - 2, "PIDGEOTTO", female)
D.converse(gx, "gentleman", ["yes", n - 1])
D.converse(gx, "granny", ["yes", n - 2])
check("PIDGEY with the gentleman, PIDGEOTTO with the old woman", D.slot1(gx)["species"] == C("PIDGEY") and D.slot2(gx)["species"] == C("PIDGEOTTO"))
egg, comp, steps, c = B.flags(gx)
check("the pair breeds: the draw runs (150-255 steps), 51 cached (the same trainer made both)", comp and not egg and 150 <= steps <= 255 and c == 51, B.flags(gx))

# ---------------------------------------------------------------- save, file, reload
play = block(gx)
check("START > SAVE", gx.save_game())
check("the saved copy is the play copy, breeding state included, checksum right", block(gx, "Saved") == play == block(gx)
      and gx.sram(1, S.A("sGXExtChecksum"))[0] == S.checksum(block(gx, "Saved")) and breed_bytes(play)[0] == 0x02, play[56:59].hex())
sav, rtc = TMP / "a.sav", TMP / "a.rtc"
state = (B.flags(gx), D.slot1(gx)["raw"], D.slot2(gx)["raw"])
gx.stop_save(sav, rtc)
gx.close()
f = sav.read_bytes()
check("file: both checksums right, the block holds the draw", S.main_sum_ok(f) and S.ext_sum_ok(f) and breed_bytes(S.ext_saved(f)) == (0x02, state[0][2], 51),
      S.ext_saved(f)[56:59].hex())

gx = load("b66_old_save_2", sav, rtc)
C = gx.const
check("reload: flags, steps, compatibility and both slots as saved", B.flags(gx) == state[0] and D.slot1(gx)["raw"] == state[1] and D.slot2(gx)["raw"] == state[2],
      (B.flags(gx), state[0]))

# ---------------------------------------------------------------- the egg is ready, saved pending
into_room(gx)
B.set_flags(gx, compatible=True, steps=3, compat=51)
rng = B.ForcedRandom(gx, [3])
rng.__enter__()
rng.on = True
x, y = gx.pos()
for i in range(3):
    gx.walk_to(x + (1 if i % 2 == 0 and x < 4 else -1 if i % 2 == 0 else 0), y)
rng.on = False
rng.__exit__()
check("3 steps: the egg is ready", B.flags(gx)[:2] == (True, False), B.flags(gx))
check("START > SAVE with the egg pending", gx.save_game())
sav2, rtc2 = TMP / "b.sav", TMP / "b.rtc"
gx.stop_save(sav2, rtc2)
gx.close()
f = sav2.read_bytes()
check("file: the block holds 'egg ready' (bit 0), no draw (bit 5: the old man has given the PIERRE STASE, B7.7)",
      S.ext_sum_ok(f) and breed_bytes(S.ext_saved(f))[0] == 0x21, S.ext_saved(f)[56:59].hex())

gx = load("b66_old_save_3", sav2, rtc2)
C = gx.const
check("reload: the egg is still pending, both parents in their slots", B.flags(gx)[:2] == (True, False) and D.slot1(gx)["in_use"] == D.slot2(gx)["in_use"] == 1, B.flags(gx))
party_saved = [gx.r8("wPartySpecies", i) for i in range(gx.r8("wPartyCount"))]

# ---------------------------------------------------------------- the old man gives it; a reset without saving; again; saved
into_room(gx)
D.go_outside(gx)
t = D.joined(D.converse(gx, "oldman", ["yes"], learn_wait=False))
check("the old man gives the egg", gx.r8("wPartySpecies", gx.r8("wPartyCount") - 1) == C("EGG") and "Prends-en" in t, t[-80:])
check("the draw runs again", B.flags(gx)[:2] == (False, True), B.flags(gx))
gx.reboot()
assert gx.continue_game()
gx.settle(stable=20)
C = gx.const
check("after a reset without saving: no egg in the party (the saved state), and it is ready again", [gx.r8("wPartySpecies", i) for i in range(gx.r8("wPartyCount"))] == party_saved
      and B.flags(gx)[:2] == (True, False), (B.flags(gx), gx.r8("wPartyCount")))
D.go_outside(gx) if gx.cur_map() != C("ROUTE_5") else None
if gx.cur_map() != C("ROUTE_5"):
    into_room(gx)
    D.go_outside(gx)
D.converse(gx, "oldman", ["yes"], learn_wait=False)
n = gx.r8("wPartyCount")
check("given again", gx.r8("wPartySpecies", n - 1) == C("EGG"))
egg_struct = B.party_mon(gx, n - 1)
check("START > SAVE", gx.save_game())
sav3, rtc3 = TMP / "c.sav", TMP / "c.rtc"
gx.stop_save(sav3, rtc3)
gx.close()
gx = load("b66_old_save_4", sav3, rtc3)
C = gx.const
n2 = gx.r8("wPartyCount")
nick = bytes(gx.mem(gx.addr("wPartyMonNicks") + (n2 - 1) * 11 + i) for i in range(5))
check("file loaded: the egg is in the party (EGG in the list, PIDGEY in the struct, 15 cycles, 0 HP, OEUF), byte for byte as saved",
      n2 == n and gx.r8("wPartySpecies", n2 - 1) == C("EGG") and B.party_mon(gx, n2 - 1) == egg_struct and egg_struct[0] == C("PIDGEY")
      and egg_struct[C("MON_HAPPINESS")] == 15 and egg_struct[1:3] == b"\0\0" and nick == bytes([0x8E, 0x84, 0x94, 0x85, 0x50]), (egg_struct.hex(), nick.hex()))
check("the draw runs, the parents are in their slots", B.flags(gx)[:2] == (False, True) and 150 <= B.flags(gx)[2] <= 255 and D.slot1(gx)["in_use"] == D.slot2(gx)["in_use"] == 1,
      B.flags(gx))
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
