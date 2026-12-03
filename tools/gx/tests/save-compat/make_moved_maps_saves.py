#!/usr/bin/env python3
"""Regenerates the fixtures of b102_moved_maps.py: saves made BY OLD RELEASES (the gx-9.0, gx-8.0 and gx-7.0 tags, built outside
the repo, their release SHA1 checked) in the places of moved_maps_places.py.

How: the 8.0 fixture (v4_gx80: the lead Pokémon follows, bag, PC) is CONTINUEd by the old release ROM; a warp of the
first map is rewritten in RAM to enter the place (the harness's warp_door), the player walks to the cell, and
START > SAVE writes the file with that release's own code. The files are v3 or v4 (7.0, 8.0) or v5 (9.0).

usage: GX_WORKDIR=/scratch python tools/gx/tests/save-compat/make_moved_maps_saves.py [--regenerate] [name ...]
Without --regenerate it only lists the places."""
import os
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from harness import GX  # noqa: E402
import link_tools as L  # noqa: E402
from moved_maps_places import PLACES  # noqa: E402

FIX = Path(__file__).resolve().parent / "fixtures"
BASES = {"90": "v4_gx80", "80": "v4_gx80", "70": "v4_gx70"}  # the file each release continues to get into the place


def make(place, ref):
    work = Path(os.environ["GX_WORKDIR"]) / f"mk_{place['name']}"
    base = BASES[place["ver"]]
    g = GX("mk_" + place["name"], debug=False, sav=FIX / f"{base}.sav", rtc=FIX / f"{base}.rtc", rom_dir=ref,
           feature="save-compat-moved-maps", workdir=work)
    g.encounters = False
    assert g.continue_game(), "CONTINUE of the base save"
    g.settle(stable=20)
    g.w8("wObtainedBadges", 0xFF)
    mp, warp = place["enter"]
    x, y = g.warp_door(0, mp, warp)
    g.walk_to(x, y)
    g.wait_ready(extra=30)
    g.settle()
    print(f"[{place['ver']}] {place['name']}: entered {mp} at {g.pos()} (map {g.cur_map():#x})")
    for step in place["walk"]:
        if isinstance(step, str):
            g.step(step)
            g.wait_ready(extra=30)
            g.settle()
            print(f"    key {step}: map {g.cur_map():#x} at {g.pos()}")
        else:
            ok = g.walk_to(*step)
            g.settle()
            print(f"    walked to {step}: {g.pos()} ({ok})")
            assert ok or g.pos() == step, "the walk failed: fix moved_maps_places.py"
    assert g.save_game(), "START > SAVE"
    print(f"    saved at map {g.cur_map():#x} {g.pos()}, wLastMap {g.r8('wLastMap'):#x}")
    sav = FIX / f"moved_{place['name']}.sav"
    g.stop_save(sav, FIX / "moved_maps.rtc" if place["ver"] != "70" else None)  # (one shared clock file: not rewritten)
    g.close()
    shutil.rmtree(work, ignore_errors=True)


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if not a.startswith("--")]
    todo = [p for p in PLACES if not names or p["name"] in names]
    if "--regenerate" not in sys.argv:
        for p in todo:
            print(p["ver"], p["name"], p["enter"], p["walk"])
        sys.exit(0)
    refs = {"90": L.ref90_dir(), "80": L.ref80_dir(), "70": L.ref70_dir()}
    assert all(refs.values()), f"an old release build is missing: {refs}"
    for p in todo:
        make(p, refs[p["ver"]])
