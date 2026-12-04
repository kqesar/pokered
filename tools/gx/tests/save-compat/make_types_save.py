#!/usr/bin/env python3
"""Regenerates the fixture of type-chart/b106c_save.py: a save made BY THE 9.0.1 RELEASE ROM (the gx-9.0.1 tag, built outside
the repo, its release SHA1 checked) that holds the Pokémon whose types and base stats 10.0 changes: Clefairy, Jigglypuff, Mr. Mime
and Magnemite in the party, in the current box and (one of them) in the Day Care, plus Pikachu (a Defense and Speed change) and
Pidgeot (Speed) as controls.

How: the 8.0 fixture (v4_gx80) is CONTINUEd by the old release ROM; the game's own routines (AddPartyMon, MoveMon) put the Pokémon
where they go, with EVs and a hurt / fainted state set in RAM and RecalcPartyStats of that ROM run on them (the stats are those of
9.0.1's tables); START > SAUVER writes the file with that release's own code.

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_types_save.py [--regenerate]"""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from harness import GX  # noqa: E402
import link_tools as L  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
PARTY = [("CLEFAIRY", 20), ("JIGGLYPUFF", 25), ("MR_MIME", 30), ("MAGNEMITE", 15), ("PIKACHU", 12), ("PIDGEOT", 40)]
BOX = ["CLEFAIRY", "JIGGLYPUFF", "MR_MIME", "MAGNEMITE"]  # copies of party slots 0-3 (slots 0-3 stay in the party)
DAYCARE = 2  # the party slot copied to the Day Care: Mr. Mime
EVS = [[0, 0, 0, 0, 0, 0], [252, 4, 100, 7, 252, 90], [10, 20, 30, 40, 50, 60], [0, 252, 0, 252, 0, 6], [1, 2, 3, 4, 5, 6], [252, 252, 6, 0, 0, 0]]


def add_mon(g):
    """The game's own AddPartyMon (it asks for a nickname: B answers NO)."""
    done = g.call_async("AddPartyMon")
    for _ in range(600):
        if done():
            return
        g.press("b", after=10)
    raise TimeoutError("AddPartyMon")


def make():
    ref = L.ref901_dir()
    assert ref, "the 9.0.1 build is missing"
    work = Path(os.environ["GX_WORKDIR"]) / "mk_types"
    g = GX("mk_types", debug=False, sav=FIX / "v4_gx80.sav", rtc=FIX / "v4_gx80.rtc", rom_dir=ref, feature="save-compat-types",
           workdir=work)
    g.encounters = False
    assert g.continue_game(), "CONTINUE of the base save"
    g.settle(stable=20)
    C = g.const
    g.w8("wPartyCount", 0)
    g.w8("wPartySpecies", 0xFF)
    g.w8("wBoxCount", 0)
    g.w8("wBoxSpecies", 0xFF)
    g.w8("wDayCareInUse", 0)
    for name, level in PARTY:
        g.w8("wCurPartySpecies", C(name))
        g.w8("wCurEnemyLevel", level)
        g.w8("wMonDataLocation", 0)
        add_mon(g)
    assert g.r8("wPartyCount") == len(PARTY)
    for i, evs in enumerate(EVS):
        g.set_evs(i, evs)
    g.call("RecalcPartyStats")  # 9.0.1's own routine: the stats of its tables with these EVs and the natures
    # hurt (Clefairy), fainted (Magnemite): HP only, so the "keep the HP" rule has something to keep
    for slot, hp in ((0, 9), (3, 0)):
        a = g.mon_addr(slot) + 1
        g.set_mem(a, hp >> 8)
        g.set_mem(a + 1, hp & 255)
    for i, name in enumerate(BOX):
        g.w8("wCurPartySpecies", C(name))
        g.w8("wWhichPokemon", i)
        g.w8("wMoveMonType", C("PARTY_TO_BOX"))
        g.call("MoveMon")
    g.w8("wCurPartySpecies", C(PARTY[DAYCARE][0]))
    g.w8("wWhichPokemon", DAYCARE)
    g.w8("wMoveMonType", C("PARTY_TO_DAYCARE"))
    g.call("MoveMon")
    g.w8("wDayCareInUse", 1)
    assert g.r8("wBoxCount") == len(BOX)
    assert g.save_game(), "START > SAUVER"
    g.stop_save(FIX / "v5_gx901_types.sav", FIX / "v5_gx901_types.rtc")
    g.close()
    shutil.rmtree(work, ignore_errors=True)
    print("written", FIX / "v5_gx901_types.sav")


if __name__ == "__main__":
    if "--regenerate" not in sys.argv:
        print(__doc__)
        sys.exit(0)
    make()
