"""Lot 12.0: the Johto map header v2 spec (docs/johto-map-header-v2.md) against pokecrystal. No emulator, no ROM.

  limits      crystal_import.header_v2 --check: every region-1 map fits v2 (objects, warps, scene slots, movement kinds,
              time masks, sprite slots, event allocation, the byte for the temporary flags)
  numbers     the measured numbers the spec states (maps, maxima, events, sprites, bytes): a change in the corpus, the
              rules or this tree's constants shows up here first, and the spec is updated with it
  listings    the three listings of the spec's section 16 are the tool's output, byte for byte

Needs the read-only clone ~/wd/pokecrystal ($CRYSTAL_DIR) and rgbasm (the event constants come from an rgbasm state
file)."""
import os
import pathlib
import re
import sys

REPO = pathlib.Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools/gx"))
from crystal_import.header_v2 import Corpus, check, emit, gx_events, survey  # noqa: E402

CRYSTAL = pathlib.Path(os.environ.get("CRYSTAL_DIR", "~/wd/pokecrystal")).expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

ok = True


def expect(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


c = Corpus(CRYSTAL)
gx = gx_events()
r = survey(c, gx)

# ---------------------------------------------------------------- limits
fails = check(c, r)
expect("every region-1 map fits v2 (header_v2 --check)", not fails, fails)

# ---------------------------------------------------------------- numbers of the spec
expect("224 region-1 maps (223 - Victory Road Gate + Route 40 gate + Battle Tower Outside)", r["maps"] == 224,
       r["maps"])
expect("totals: objects, Crystal warps, v2 warps, coord, bg, scene scripts, callbacks",
       [r["totals"][k] for k in ("objects", "warps", "warps_v2", "coord_events", "bg_events", "scene_scripts",
                                 "callbacks")] == [986, 813, 795, 94, 497, 113, 78], r["totals"])
expect("maxima: 15 objects (Goldenrod City), 32 warps after the dead one (Ecruteak Gym), 30 coord, 31 bg",
       (r["maxima"]["objects"], r["maxima"]["warps_v2"], r["maxima"]["coord_events"][0], r["maxima"]["bg_events"][0])
       == ([15, "GoldenrodCity"], [32, "EcruteakGym"], 30, 31), r["maxima"])
expect("the one dead warp: Ecruteak Gym (6, 7)", r["dead_warps"] == [("EcruteakGym", (6, 7, "ECRUTEAK_GYM", 3))],
       r["dead_warps"])
expect("5 gateway warps, each with a GX counterpart", len(r["gateways"]) == 5 and all(g[3] for g in r["gateways"]),
       r["gateways"])
expect("17 closed warps (11 Pokemon Center 2F, 2 train, 1 ship, 2 Battle Tower, 1 mobile)",
       r["closed_warps"] == {"POKECENTER_2F": 11, "SAFFRON_MAGNET_TRAIN_STATION": 2, "FAST_SHIP_1F": 1,
                             "BATTLE_TOWER_1F": 2, "POKECOM_CENTER_ADMIN_OFFICE_MOBILE": 1}, r["closed_warps"])
expect("52 maps with scenes (56 slots), 24 scene scripts that are not `end`",
       (r["scene_maps"], r["scene_scripts_not_end"]) == (52, 24))
expect("callbacks by type", r["callback_types"] == {"MAPCALLBACK_NEWMAP": 22, "MAPCALLBACK_OBJECTS": 31,
                                                    "MAPCALLBACK_TILES": 23, "MAPCALLBACK_CMDQUEUE": 2},
       r["callback_types"])
expect("object types: 610 scripts, 218 trainers, 158 item balls", r["object_types"] == {
    "OBJECTTYPE_SCRIPT": 610, "OBJECTTYPE_TRAINER": 218, "OBJECTTYPE_ITEMBALL": 158}, r["object_types"])
expect("102 objects whose movement pokered only approximates; 5 with a time of day",
       (r["movement_approximated"], r["time_of_day_objects"]) == (102, 5))
expect("44 visibility flags written without appear/disappear (29 in callbacks): flags are read at load",
       r["visibility_flags_written_without_appear"] == {"callback": 29, "script": 15},
       r["visibility_flags_written_without_appear"])
ev = r["events"]
expect("events: 926 referenced, 104 set by Crystal's initializer, 1,983 free bits, 175 whole free bytes, it fits "
       "(12.0 counted 2,003 and 178: 12.3 named 13 bits, the 5 appended events and the byte of the 8 temporary ones: 1,990 and 176; "
       "Yellow then appended 7 events: 1,983 and 175)",
       (ev["referenced_by_maps"], ev["initialize_events_johto"], ev["gx_free"], ev["gx_free_whole_bytes"],
        ev["allocation_fits"]) == (926, 104, 1983, 175, True), ev)
expect("4 Crystal event names clash with GX's", ev["name_clashes_with_gx"] == [
    "EVENT_BEAT_ELITE_FOUR", "EVENT_GOT_BICYCLE", "EVENT_GOT_ITEMFINDER", "EVENT_MET_BILL"], ev["name_clashes_with_gx"])
expect("92 engine flags, 39 of them parked with the phone", (r["engine_flags"]["referenced"],
       r["engine_flags"]["by_class"].get("phone, radio, Pokegear")) == (92, 39), r["engine_flags"])
sp = r["sprites"]
expect("sprites: 89 pictures, own lists within 8 walking / 5 still, neighbourhoods within 12 / 5",
       (sp["pictures"], sp["own_walk_max"], sp["own_still_max"], sp["hood_walk_max"], sp["hood_still_max"])
       == (89, 8, 5, 12, 5), sp)
expect("region-wide slots: 14 walking and 5 still, within 17 and 6",
       (sp["colouring"]["walk_slots"], sp["colouring"]["still_slots"]) == (14, 5) and not sp["colouring"]["unplaced"],
       sp["colouring"])
expect("176 sprite lists, 935 B", (sp["distinct_lists"], sp["list_bytes"]) == (176, 935))
b = r["bytes"]
expect("bytes: v2 header 3,414, object data 13,172, events 12,647, region rows 1,792; Crystal 28,094",
       (b["v2"]["header"], b["v2"]["object_data"], b["v2"]["events"], b["v2"]["region_row"], b["crystal_total"])
       == (3414, 13172, 12647, 1792, 28094), b)

# ---------------------------------------------------------------- the listings of section 16
doc = (REPO / "docs/johto-map-header-v2.md").read_text(encoding="utf-8")
blocks = re.findall(r"```asm\n(.*?)\n```", doc, re.S)
for name, total, crystal in (("NewBarkTown", 163, 159), ("AzaleaTown", 353, 333), ("EcruteakCity", 324, 274)):
    text, v2, cr = emit(c, name, gx)
    expect(f"{name}: {total} B in v2, {crystal} B in Crystal", (sum(v2.values()), sum(cr.values())) == (total, crystal),
           (sum(v2.values()), sum(cr.values())))
    expect(f"{name}: the spec's listing is the tool's output", text in blocks)

print("RESULT", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
