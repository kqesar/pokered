#!/usr/bin/env python3
"""Regenerates the fixtures of Lot 11.1 (docs/save-v6-plan.md "Tests and fixtures"): saves WRITTEN BY RELEASE BUILDS, in
the v5 layout, for the v5 -> v6 step (W1 PC items, W4 Johto badge byte, the stamp). Each file is a real
START > SAUVER of the build named in its JSON, through that build's own code, so its bytes are the ones a player's cartridge
holds. The input is always an older fixture, CONTINUEd by the build.

  v5_gx100_base      10.0 release ROM (save-tools REF100): CONTINUE of v5_gx901_types (a real 9.0.1 save), then a PC
                     with a few items put there through the PC menu paths of the build (deposits), START > SAUVER
  v5_gx100_gym       10.0: Brock beaten FOR REAL (talk, battle, the gym victory script): the badge in wObtainedBadges AND
                     in wBeatGymFlags (the byte that is zeroed by v6), TM34 given
  v5_gx100_pc50      10.0: a full PC, 50 different stacks (quantities 1 to 99), START > SAUVER
  v5_gx90_machines   8.0 release ROM: machines of the bag and of the PC (quantities above 1) put into the lists, saved
                     (v4); then the 9.0 release ROM CONTINUEs that file WITHOUT opening the bag and saves (v5): the machines
                     are still in both lists, as a player who never opened his bag after the 9.0 migration has them
  v5_gx100_daycare2  10.0: both Day Care slots in use (slot 2 copied from slot 1 in the play copy of the extension block),
                     the Everstone bit of slot 2 set while its Pokemon holds no item (the stone was taken back in 9.0):
                     v6 must not give it again

  v3_gx68            6.8 release ROM: the delivered 5.11 file (v2) CONTINUEd and saved, the v3 file a 6.8 player has

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_v5_fixtures.py --regenerate [name ...]
Only prints SKIP without --regenerate (the fixtures are committed)."""
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import link_tools as L  # noqa: E402
import save_tools as S  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
SRC = "v5_gx901_types"
A = S.A
LIST, MENU = "DisplayListMenuID", "HandleMenuInput"


def open_game(name, ref, src, rtc=None):
    gx = GX(f"mk_{name}", debug=False, rom_dir=ref, sav=FIX / f"{src}.sav", rtc=rtc or FIX / f"{src}.rtc",
            feature="save-compat", video=False)
    gx.encounters = False
    assert gx.continue_game(), f"{name}: CONTINUE"
    gx.settle(stable=20)
    return gx


def pc_put(gx, items):
    """The PC list of a build before v6 (WRAM), as the build's own deposit would leave it."""
    for i, (item, qty) in enumerate(items):
        gx.w8("wBoxItems", item, 2 * i)
        gx.w8("wBoxItems", qty, 2 * i + 1)
    gx.w8("wBoxItems", 0xFF, 2 * len(items))
    gx.w8("wNumBoxItems", len(items))


def finish(gx, name, made_by, extra=None):
    assert gx.save_game(), f"{name}: START > SAUVER"
    data = {"made_by": made_by, "version": gx.r8("wGXSaveVersion") & 0x7F, "map": gx.cur_map(),
            "x": gx.r8("wXCoord"), "y": gx.r8("wYCoord"), "badges": gx.r8("wObtainedBadges"),
            "pc_items": [[gx.r8("wBoxItems", 2 * i), gx.r8("wBoxItems", 2 * i + 1)] for i in range(gx.r8("wNumBoxItems"))],
            "bag_items": [[gx.r8("wBagItems", 2 * i), gx.r8("wBagItems", 2 * i + 1)] for i in range(gx.r8("wNumBagItems"))]}
    if "wBeatGymFlags" in gx.sym:
        data["wBeatGymFlags"] = gx.r8("wBeatGymFlags")
    data.update(extra or {})
    tmp = Path(tempfile.mkdtemp(prefix="mk111_", dir=os.environ.get("GX_WORKDIR")))
    gx.stop_save(tmp / "f.sav", tmp / "f.rtc")
    gx.close()
    shutil.copy(tmp / "f.sav", FIX / f"{name}.sav")
    shutil.copy(tmp / "f.rtc", FIX / f"{name}.rtc")
    (FIX / f"{name}.json").write_text(json.dumps(data, indent=1) + "\n")
    shutil.rmtree(tmp, ignore_errors=True)
    print(f"{name}: written ({data})")


def ref100():
    ref = S.ref100_dir()
    if ref is None:
        sys.exit("the 10.0 build cannot be had (commit missing, build failed or SHA1 not 10.0's)")
    return ref


def make_base():
    gx = open_game("base", ref100(), SRC)
    C = gx.const
    assert gx.r8("wNumBoxItems") == 1
    pc_put(gx, [(gx.r8("wBoxItems", 0), gx.r8("wBoxItems", 1)), (C("GREAT_BALL"), 12), (C("SUPER_POTION"), 7),
                (C("ANTIDOTE"), 3), (C("ESCAPE_ROPE"), 99), (C("REVIVE"), 2)])
    finish(gx, "v5_gx100_base", f"10.0 release ROM (commit {S.REF100_COMMIT}, SHA1 {S.REF100_SHA1}), CONTINUE of {SRC}.sav, "
           "a PC of 6 stacks, START > SAUVER")


def make_pc50():
    gx = open_game("pc50", ref100(), SRC)
    C = gx.const
    ids = [i for i in range(1, 0xA2) if i != C("POTION")][:49]  # 49 different ids, no machine, no floor
    items = [(C("POTION"), 99)] + [(item, 1 + (item * 7) % 99) for item in ids]
    items[49] = (items[49][0], 99)
    pc_put(gx, items)
    finish(gx, "v5_gx100_pc50", f"10.0 release ROM (commit {S.REF100_COMMIT}), CONTINUE of {SRC}.sav, a PC list of 50 stacks "
           "(distinct ids, quantities 1-99, first and last 99), START > SAUVER")


def make_daycare2():
    """The source already keeps a Pokemon in both Day Care slots (v5_gx901_types); what the 11.1 step must not undo is the
    stale Everstone bits: set for both slots while both Pokemon hold no item (the stone taken back in 9.0 or 10.0)."""
    gx = open_game("dc2", ref100(), SRC)
    C = gx.const
    assert gx.r8("wDayCareInUse") == 1 and gx.sram(1, A("sGXDayCare2InUse"))[0] == 1, "the source has both Day Care slots in use"
    assert gx.r8("wDayCareMon", C("MON_ITEM")) == 0 and gx.sram(1, A("sGXDayCare2Mon") + C("MON_ITEM"))[0] == 0
    flags = gx.sram(1, A("sGXBreedFlags"))[0] | 1 << C("BIT_BREED_EVERSTONE_SLOT1") | 1 << C("BIT_BREED_EVERSTONE_SLOT2")
    gx.set_sram(1, A("sGXBreedFlags"), [flags])
    finish(gx, "v5_gx100_daycare2", f"10.0 release ROM (commit {S.REF100_COMMIT}), CONTINUE of {SRC}.sav (both Day Care slots in "
           "use, no held item), the Everstone bits of both slots set, START > SAUVER", {"breed_flags": flags})


def make_gym():
    gx = open_game("gym", ref100(), SRC)
    C = gx.const
    # the source has 7 badges injected: Brock is the first, taken off, and his event and TM too
    gx.w8("wObtainedBadges", 0)
    for e in ("EVENT_BEAT_BROCK", "EVENT_GOT_TM34"):
        gx.set_event(e, False)
    assert gx.r8("wBeatGymFlags") == 0
    gx.fly_to("PALLET_TOWN")
    x, y = gx.warp_door(0, "PEWTER_GYM", 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)
    assert gx.cur_map() == C("PEWTER_GYM"), gx.cur_map()
    for _ in range(12):  # the cooltrainer's line of sight may stop us: win that battle too
        if gx.in_battle():
            assert gx.win_battle(max_presses=200), "a gym trainer battle won"
            gx.settle(stable=40)
        if gx.pos() == (4, 2):
            break
        gx.walk_to(4, 2)
        gx.wait_ready(extra=20)
    assert gx.pos() == (4, 2), gx.pos()
    gx.press("up", after=10)  # face Brock (4, 1)
    gx.w8("wEnemyMonSpecies", 0)  # (a gym trainer's last Pokemon is still there: win_battle waits for Brock's first send-out)
    for _ in range(120):  # his speech, the battle, the victory script
        if gx.in_battle():
            assert gx.r8("wCurOpponent") == C("OPP_BROCK"), gx.r8("wCurOpponent")
            gx.win_battle(max_presses=200)
        if gx.r8("wObtainedBadges") & 1 and gx.ready():
            break
        gx.press("a", after=30)
    assert gx.r8("wObtainedBadges") & 1, "BOULDERBADGE in wObtainedBadges"
    assert gx.r8("wBeatGymFlags") & 1, "and the 10.0 script set wBeatGymFlags too (the byte that v6 zeroes)"
    gx.settle(stable=40, button="b")
    finish(gx, "v5_gx100_gym", f"10.0 release ROM (commit {S.REF100_COMMIT}), CONTINUE of {SRC}.sav with the badges cleared, "
           "Brock beaten by play in PEWTER_GYM (talk, battle, victory script), START > SAUVER")


def make_machines():
    r80 = L.ref80_dir()
    r90 = L.ref90_dir()
    if r80 is None or r90 is None:
        sys.exit("the gx-8.0 or gx-9.0 build cannot be had")
    gx = open_game("mach80", r80, "v4_gx80")
    C = gx.const
    n = gx.r8("wNumBagItems")
    bag = [(gx.r8("wBagItems", 2 * i), gx.r8("wBagItems", 2 * i + 1)) for i in range(n)]
    bag += [(C("TM_THUNDERBOLT"), 3), (C("HM_SURF"), 1), (C("TM_EARTHQUAKE"), 2)]
    for i, (item, qty) in enumerate(bag):
        gx.w8("wBagItems", item, 2 * i)
        gx.w8("wBagItems", qty, 2 * i + 1)
    gx.w8("wBagItems", 0xFF, 2 * len(bag))
    gx.w8("wNumBagItems", len(bag))
    m = gx.r8("wNumBoxItems")
    pc = [(gx.r8("wBoxItems", 2 * i), gx.r8("wBoxItems", 2 * i + 1)) for i in range(m)]
    pc += [(C("TM_BLIZZARD"), 4), (C("HM_STRENGTH"), 1), (C("TM_PSYCHIC_M"), 5), (C("TM_THUNDERBOLT"), 2)]
    pc_put(gx, pc)
    assert gx.save_game(), "8.0 START > SAUVER"
    tmp = Path(tempfile.mkdtemp(prefix="mk111m_", dir=os.environ.get("GX_WORKDIR")))
    gx.stop_save(tmp / "v4.sav", tmp / "v4.rtc")
    gx.close()
    g = GX("mk_mach90", debug=False, rom_dir=r90, sav=tmp / "v4.sav", rtc=tmp / "v4.rtc", feature="save-compat", video=False)
    g.encounters = False
    assert g.continue_game(), "9.0 CONTINUE"
    g.settle(stable=20)
    assert g.r8("wGXSaveVersion") & 0x7F == 5
    shutil.rmtree(tmp, ignore_errors=True)
    finish(g, "v5_gx90_machines", f"8.0 release ROM (SHA1 {L.REF80_SHA1}): v4_gx80.sav with TM_THUNDERBOLT x3, HM_SURF, TM_EARTHQUAKE "
           f"x2 in the bag and TM_BLIZZARD x4, HM_STRENGTH, TM_PSYCHIC_M x5, TM_THUNDERBOLT x2 in the PC, saved; then the 9.0 release "
           f"ROM (SHA1 {L.REF90_SHA1}) CONTINUE, v5 migration, START > SAUVER, the bag never opened")


def make_v3_68():
    """A save version 3 WRITTEN BY THE 6.8 RELEASE ROM (the v3 layout as 6.9 has it): the delivered 5.11 file CONTINUEd and saved."""
    ref = S.ref68_dir()
    if ref is None:
        sys.exit("the gx-6.8 build cannot be had (tag missing, build failed or SHA1 not 6.8's)")
    gx = open_game("v368", ref, "v2_ee879cef")
    assert gx.r8("wGXSaveVersion") & 0x7F == 3, gx.r8("wGXSaveVersion")
    finish(gx, "v3_gx68", f"6.8 release ROM (SHA1 {S.REF68_SHA1}), CONTINUE of v2_ee879cef.sav (the delivered 5.11 file: save v2 -> v3), "
           "START > SAUVER")


MAKERS = {"v3_gx68": make_v3_68, "v5_gx100_base": make_base, "v5_gx100_gym": make_gym, "v5_gx100_pc50": make_pc50,
          "v5_gx90_machines": make_machines, "v5_gx100_daycare2": make_daycare2}

if __name__ == "__main__":
    if "--regenerate" not in sys.argv:
        print("SKIP make_v5_fixtures: pass --regenerate to rebuild the committed fixtures")
        sys.exit(0)
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(MAKERS)
    for n in names:
        MAKERS[n]()
