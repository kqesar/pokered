"""Lot 12.1: CONTINUE with a region (docs/regions.md, "CONTINUE"), on the DEBUG ROM, and real 10.0 / 9.0 saves on both ROMs.

  region 1     a save made in New Bark Town (and in the lab) continues in region 1: region, map, cell, blocks, tileset, song,
               the heal point's two bytes
  region 0     a save made in Kanto continues in Kanto (a Johto heal point does not move it)
  guard        a saved map the region does not have goes to the LAST HEAL POINT through the tables of its region:
               a Johto id region 1 does not have, a Kanto-only id read in region 1, a Kanto id past the table: with a Johto
               heal point -> region 1, New Bark Town; with a Kanto point -> Kanto's town; a Johto point that region 1 does
               not have -> Red's house 2F of Kanto (wLastMap reset); a region byte of 2 -> Kanto
  real saves   the files the 10.0 release ROM wrote (and a 9.0 one), on the debug ROM and on this build's release ROM: the map
               and cell are kept, region 0, the heal point's region byte 0
Screenshots in ~/Images/pokemon-gx-tests/johto/b121_continue_*.png."""
import json
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from harness import GX, REPO  # noqa: E402
from region_tools import Region, KANTO, JOHTO  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx = GX("b121_continue_make", feature="johto")
R = Region(gx)
C = gx.const
R.boot()
PEWTER = C("PEWTER_CITY")
REDS_2F = C("REDS_HOUSE_2F")


def state(g):
    return g.r8("wCurRegion"), g.cur_map(), g.pos()


# ------------------------------------------------------------------------------------------------ the saves
def make(label, setup):
    """Run `setup` on the live game, START > SAVE, return the .sav and .rtc paths."""
    setup()
    gx.settle()
    check(f"save: START > SAVE ({label})", gx.save_game())
    sav, rtc = gx.work / f"{label}.sav", gx.work / f"{label}.rtc"
    gx.stop_save(sav, rtc)
    return sav, rtc


def reload(label):
    """The same game state again, from the files of the last stop_save: a new emulator on the debug ROM."""
    global gx, R
    gx.close()
    gx = GX(f"b121_continue_{label}", feature="johto")
    R = Region(gx)
    R.boot()


def set_up_johto():
    R.enter_johto()
    gx.walk_to(10, 10)
    gx.w8("wLastBlackoutRegion", JOHTO)
    gx.w8("wLastBlackoutMap", R.NEW_BARK)


saves = {}
saves["johto"] = make("johto", set_up_johto)
reload("kanto")
saves["kanto"] = make("kanto", lambda: (gx.walk_to(8, 10), gx.w8("wLastBlackoutRegion", JOHTO), gx.w8("wLastBlackoutMap", R.NEW_BARK)))
reload("lab")


def set_up_lab():
    R.enter_johto()
    R.goto(R.LAB, 0, None)
    gx.step("up")
    gx.w8("wLastBlackoutRegion", KANTO)
    gx.w8("wLastBlackoutMap", PEWTER)


saves["lab"] = make("lab", set_up_lab)
gx.close()


def load(label, sav, rtc, patches=None, debug=True, rom_dir=None):
    g = GX(f"b121_{label}", sav=sav, rtc=rtc, feature="johto", debug=debug)
    g.encounters = False
    if debug:
        g.boot_main_menu()
    if patches:
        bank, addr = g.sym["LoadMapHeader"]
        done = []

        def cb(_):
            if not done:
                done.append(1)
                for name, vals in patches.items():
                    for i, v in enumerate(vals):
                        g.pb.memory[g.addr(name) + i] = v

        g.pb.hook_register(bank, addr, cb, None)
    g.watch("OverworldLoop")
    cont = g.continue_game(max_frames=2400)
    g.settle(stable=20)
    n = g.hits["OverworldLoop"]
    g.tick(120)
    alive = g.hits["OverworldLoop"] - n > 30
    check(f"{label}: CONTINUE reaches a running overworld", cont and alive, (cont, g.hits["OverworldLoop"] - n))
    return g


def tables_of(g, region):
    """The map's size and tileset bank, region 1's or Kanto's."""
    return g.r8("wCurMapWidth"), g.r8("wCurMapHeight"), g.r8("wTilesetBank")


# ------------------------------------------------------------------------------------------------ CONTINUE in region 1 and 0
g = load("continue_johto", *saves["johto"])
st = state(g)
nb_bank = g.r8("wTilesetBank")
check("CONTINUE in New Bark Town: region 1, the map and the cell", st == (JOHTO, R.NEW_BARK, (10, 10)), st)
check("CONTINUE in region 1: its blocks and song, the heal point's two bytes",
      (g.r8("wCurMapWidth"), g.r8("wCurMapHeight")) == (10, 9) and g.r8("wMapMusicSoundID") == C("MUSIC_NEW_BARK_TOWN")
      and (g.r8("wLastBlackoutRegion"), g.r8("wLastBlackoutMap")) == (JOHTO, R.NEW_BARK),
      (g.r8("wLastBlackoutRegion"), g.r8("wLastBlackoutMap")))
check("CONTINUE in region 1: the player walks", g.step("left") and g.pos() == (9, 10), g.pos())
g.snap("johto")
g.close()

g = load("continue_kanto", *saves["kanto"])
st = state(g)
check("CONTINUE in Kanto: region 0, Pallet Town, the cell, the Johto heal point kept (region 1)",
      st == (KANTO, R.PALLET, (8, 10)) and (g.r8("wLastBlackoutRegion"), g.r8("wLastBlackoutMap")) == (JOHTO, R.NEW_BARK), (st, g.r8("wLastBlackoutRegion")))
check("CONTINUE in Kanto: Pallet Town's own tables (3 warps, a bank that is not New Bark's)",
      g.r8("wNumberOfWarps") == 3 and g.r8("wTilesetBank") != nb_bank, (g.r8("wNumberOfWarps"), g.r8("wTilesetBank")))
g.close()

g = load("continue_lab", *saves["lab"])
st = state(g)
check("CONTINUE in Elm's lab (region 1, id 1): the lab, region 1", st[:2] == (JOHTO, R.LAB), st)
g.close()

# ------------------------------------------------------------------------------------------------ the guard
LOST_JOHTO_ID = C("NUM_R1_MAPS")      # the first id region 1 does not have
HUB = C("CERULEAN_CAVE_2F")  # a Kanto id past region 1's 226 (12.4: the hub's own id, 193, is a region-1 map now)
cases = [
    # label, saved (region, map), heal (region, map), expected (region, map)
    ("a Johto id region 1 does not have, Johto point", (JOHTO, LOST_JOHTO_ID), (JOHTO, R.NEW_BARK), (JOHTO, R.NEW_BARK)),
    ("a Johto id region 1 does not have, Kanto point", (JOHTO, LOST_JOHTO_ID), (KANTO, PEWTER), (KANTO, PEWTER)),
    ("an id past the table, Kanto point", (JOHTO, 0xFB), (KANTO, PEWTER), (KANTO, PEWTER)),
    ("a Kanto id (Cerulean Cave) read in region 1, Kanto point", (JOHTO, HUB), (KANTO, PEWTER), (KANTO, PEWTER)),
    ("a Kanto id (Cerulean Cave) read in region 1, Johto point", (JOHTO, HUB), (JOHTO, R.NEW_BARK), (JOHTO, R.NEW_BARK)),
    ("a Kanto id past the table, Johto point", (KANTO, 0xF8), (JOHTO, R.NEW_BARK), (JOHTO, R.NEW_BARK)),
    ("a Kanto id past the table, Kanto point", (KANTO, 0xF8), (KANTO, PEWTER), (KANTO, PEWTER)),
    ("a Johto point region 1 does not have", (JOHTO, LOST_JOHTO_ID), (JOHTO, LOST_JOHTO_ID), (KANTO, REDS_2F)),
    ("a Kanto point Kanto does not have", (KANTO, 0xF8), (KANTO, 0xF9), (KANTO, REDS_2F)),
    ("a heal region of 2 is Kanto", (JOHTO, LOST_JOHTO_ID), (2, PEWTER), (KANTO, PEWTER)),
]
for label, (sr, sm), (hr, hm), want in cases:
    g = load("guard " + label.replace(" ", "_"), *saves["johto"],
             patches={"wCurRegion": [sr], "wCurMap": [sm], "wLastBlackoutRegion": [hr], "wLastBlackoutMap": [hm]})
    st = state(g)
    extra = ""
    if want == (KANTO, REDS_2F):
        extra = f", wLastMap {g.r8('wLastMap')}"
    check(f"guard, {label}: region {want[0]}, map {want[1]:#x}{extra}", st[:2] == want and (want != (KANTO, REDS_2F) or g.r8("wLastMap") == 0), st)
    g.close()
for label, patch, want in (("region byte 2 with a Kanto map", {"wCurRegion": [2], "wCurMap": [HUB]}, (KANTO, HUB)),
                           ("region $ff with a Kanto map", {"wCurRegion": [0xFF], "wCurMap": [HUB]}, (KANTO, HUB)),
                           ("a map region 1 has", {"wCurMap": [R.HOUSE2]}, (JOHTO, R.HOUSE2))):
    g = load("guard " + label.replace(" ", "_"), *saves["johto"], patches=patch)
    st = state(g)
    check(f"guard, {label}: kept, region normalised to {want[0]}", st[:2] == want, st)
    g.close()

# ------------------------------------------------------------------------------------------------ real saves of released builds
FIX = REPO / "tools/gx/tests/save-compat/fixtures"
for name in ("v5_gx100_base", "v5_gx100_gym", "v5_gx90_machines"):
    sav, rtc = FIX / f"{name}.sav", FIX / f"{name}.rtc"
    meta = json.loads((FIX / f"{name}.json").read_text())
    for debug in (True, False):
        g = load(f"{name}_{'debug' if debug else 'release'}", sav, rtc, debug=debug)
        st = state(g)
        check(f"{name} on the {'debug' if debug else 'release'} ROM: map {meta['map']}, cell ({meta['x']}, {meta['y']}), region 0",
              st == (KANTO, meta["map"], (meta["x"], meta["y"])), st)
        check(f"{name} on the {'debug' if debug else 'release'} ROM: the heal point is Kanto's (region byte 0)",
              g.r8("wLastBlackoutRegion") == 0, g.r8("wLastBlackoutRegion"))
        g.close()
    # a CONTINUE in the debug ROM whose saved map is lost goes to the (Kanto) heal point of the old file
g = load("v5_gx100_base_lost", FIX / "v5_gx100_base.sav", FIX / "v5_gx100_base.rtc", patches={"wCurMap": [0xF8]})
heal = g.r8("wLastBlackoutMap")
st = state(g)
check("a 10.0 file whose saved map is lost: its heal point, region 0 (the old byte was 0)", st[0] == KANTO and st[1] == heal, (st, heal))
g.close()

sys.exit(0 if ok else 1)
