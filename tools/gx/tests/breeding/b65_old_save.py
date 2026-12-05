"""B6.5: a save of the build before B6.3 (version 2: no slot 2) with the two Day Care slots (release ROM).

fixtures/v2_205ed4d4.sav has a mon in the gentleman's slot and four mons in the party. After CONTINUE:
  - version 4 (3 when it was written), both copies of the extension block empty (the old woman's slot is empty), the gentleman's
    mon still there;
  - the gentleman gives it back (fee = (levels + 1) x 100), the old woman keeps BULBASAUR, the gentleman PIKACHU;
  - 4 steps: both slots gain 1 + badges exp per step;
  - START > SAVE: the file has the block (checksum right, saved copy = play copy = what the old woman keeps)
    and the main data (the gentleman's slot);
  - the file is loaded again: both slots, their exp and the party are as saved;
  - the old woman gives BULBASAUR back and the game is reset without saving: CONTINUE brings back the
    saved state, the mon in her slot and not in the party (never in both, never in neither)."""
import os
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import daycare_tools as D
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b65_old_", dir=os.environ.get("GX_WORKDIR")))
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


old = (FIX / "v2_205ed4d4.sav").read_bytes()
gx = load("b65_old_save", FIX / "v2_205ed4d4.sav", FIX / "v2_205ed4d4.rtc")
C = gx.const
check("version 7 (the migrations of Batch 7, B9.3 Lot 11.1 and Lot 15d on a version 2 file)", gx.r8("wGXSaveVersion") & 0x7F == gx.const("GX_SAVE_VERSION") == 7)
check("both copies of the block are empty", not any(gx.sram(1, S.A("sGXExtPlay"), 128)) and not any(gx.sram(1, S.A("sGXExtSaved"), 128)))
s1 = D.slot1(gx)
check("the gentleman's mon of the old save is there, the old woman's slot is empty",
      s1["in_use"] == 1 and s1["species"] != 0 and D.slot2(gx)["in_use"] == 0, (gx.species.get(s1["species"]), s1["level"]))
party = D.party_names(gx)
print("party:", party)
into_room(gx)

# ---------------------------------------------------------------- the old slot 1 mon comes back
money0 = D.money(gx)
n = gx.r8("wPartyCount")
t = D.joined(D.converse(gx, "gentleman", ["yes"]))
lv = gx.r8("wPartyMon1Level", n * 44)
fee = (lv - s1["level"] + 1) * 100
check(f"the old mon comes back: level {lv} (kept at {s1['level']}), fee ¥{fee}",
      D.slot1(gx)["in_use"] == 0 and gx.r8("wPartyCount") == n + 1 and gx.r8("wPartySpecies", n) == s1["species"]
      and money0 - D.money(gx) == fee and f"{fee}¥" in t, (money0 - D.money(gx), t[-100:]))

# ---------------------------------------------------------------- both slots
D.converse(gx, "granny", ["yes", D.party_names(gx).index("BULBASAUR")])
D.converse(gx, "gentleman", ["yes", D.party_names(gx).index("PIKACHU")])
b, p = D.slot2(gx), D.slot1(gx)
check("the old woman keeps BULBASAUR, the gentleman PIKACHU", b["in_use"] == 1 and b["species"] == C("BULBASAUR")
      and p["in_use"] == 1 and p["species"] == C("PIKACHU"), (b["species"], p["species"]))
badges = bin(gx.r8("wObtainedBadges")).count("1")
e1, e2 = D.slot1(gx)["exp"], D.slot2(gx)["exp"]
gx.walk_to(3, 2)
gx.walk_to(2, 2)
gx.walk_to(3, 2)
gx.walk_to(2, 2)
check(f"4 steps: both slots +{1 + badges} each", D.slot1(gx)["exp"] - e1 == D.slot2(gx)["exp"] - e2 == 4 * (1 + badges),
      (D.slot1(gx)["exp"] - e1, D.slot2(gx)["exp"] - e2))
gx.snap("two_slots")

# ---------------------------------------------------------------- save, file, reload
play = gx.sram(1, S.A("sGXExtPlay"), 128)
check("START > SAVE", gx.save_game())
d1, d2 = D.slot1(gx), D.slot2(gx)
saved = gx.sram(1, S.A("sGXExtSaved"), 128)
check("the saved copy is the play copy, checksum right", saved == play == gx.sram(1, S.A("sGXExtPlay"), 128)
      and gx.sram(1, S.A("sGXExtChecksum"))[0] == S.checksum(saved))
sav, rtc = TMP / "saved.sav", TMP / "saved.rtc"
party_saved = D.party_names(gx)
gx.stop_save(sav, rtc)
gx.close()
f = sav.read_bytes()
check("file: both checksums right, the block holds BULBASAUR in use", S.main_sum_ok(f) and S.ext_sum_ok(f) and S.ext_saved(f)[0] == 1
      and S.ext_saved(f)[23] == C("BULBASAUR"), S.ext_saved(f)[:2].hex())

gx = load("b65_old_save_2", sav, rtc)
C = gx.const
r1, r2 = D.slot1(gx), D.slot2(gx)
check("reload: the gentleman's slot (main data) is as saved", r1["raw"] == d1["raw"] and r1["species"] == C("PIKACHU"))
check("reload: the old woman's slot (extension block) is as saved, exp included", r2["raw"] == d2["raw"] and r2["species"] == C("BULBASAUR"),
      (r2["exp"], d2["exp"]))
check("reload: the party is the saved one", D.party_names(gx) == party_saved, D.party_names(gx))
into_room(gx)

# ---------------------------------------------------------------- withdraw, reset without saving
D.converse(gx, "granny", ["yes"])
check("the old woman gave BULBASAUR back (it grew: IVYSAUR)", D.slot2(gx)["in_use"] == 0
      and len(D.party_names(gx)) == len(party_saved) + 1 and D.party_names(gx)[-1] in ("BULBASAUR", "IVYSAUR"), D.party_names(gx))
gx.reboot()
assert gx.continue_game()
gx.settle(stable=20)
check("after a reset without saving: BULBASAUR is in her slot and not in the party",
      D.slot2(gx)["raw"] == d2["raw"] and D.slot2(gx)["in_use"] == 1 and D.party_names(gx) == party_saved
      and not {"BULBASAUR", "IVYSAUR"} & set(D.party_names(gx)), D.party_names(gx))
gx.close()
print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
