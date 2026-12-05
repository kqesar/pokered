"""Lot 10.0: tools/gx/johto_budget.py (docs/johto-engine-plan.md §1, docs/tooling.md). No emulator.

  parsers    synthetic sources: unnamed top-level `ds` runs (a label alone on its line names the next `ds`, a `ds`
             inside a UNION is not counted, comments do not break a run, "free (GX)" is told apart); RAM banks of a
             map; the constants come from an rgbasm state file
  projection synthetic rates: built items and `built_if: nosection:` probes leave the projection, per-unit items
             count (count - built); the margin is free - projection - reserve; the rule (central margin < 0) makes
             report() return 1, a worst case below 0 only warns
  build      the repository's release build: the room agrees with bank_space.py, every named event flag and toggle is
             counted, the Johto hook block $e0-$ef exists, the WRAMX table matches color/wram.asm, the hole of WRAM
             bank 2 that the T1 trial needs (360 bytes) is there, and the real rates pass the rule
  crystal    with the read-only clones in ~/wd, the measurement equals the one stored in johto_budget.json"""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

GX = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GX))
import bank_space  # noqa: E402
import johto_budget as jb  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


# ---------------------------------------------------------------- parsers
WRAM = """SECTION "WRAM", WRAM0
wA:: db
	ds 2 ; unnamed
; a comment line keeps the run
	ds 3
wB:: db
UNION
	ds 5 ; padding of a branch: not counted
wC:: db
NEXTU
wD:: ds 6
ENDU
wNamedOnNextLine::
	ds 4
	ds 1 ; free (GX): left for Johto
SECTION "Main Data", WRAM0
	ds NUM_THINGS
wE:: db
"""
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp, "wram.asm")
    p.write_text(WRAM)
    runs = jb.anonymous_ds(p, {"NUM_THINGS": 7})
check("unnamed ds: one run of 2 + 3 across a comment", runs["WRAM"][0][:2] == [5, 3], runs["WRAM"])
check("unnamed ds: UNION padding and a labelled ds are not counted", len(runs["WRAM"]) == 2, runs["WRAM"])
check("unnamed ds: the free (GX) byte is a run of its own with its comment",
      runs["WRAM"][1][0] == 1 and "free (GX)" in runs["WRAM"][1][2], runs["WRAM"][1])
check("unnamed ds: a constant argument is resolved", runs["Main Data"] == [[7, 17, ""]], runs["Main Data"])

MAP = """WRAM0 bank #0:
\tSECTION: $c000-$c0f8 ($00f9 bytes) ["Audio RAM"]
\tEMPTY: $defc-$deff ($0004 bytes)
\tTOTAL EMPTY: $0004 bytes

HRAM bank #0:
\tSECTION: $ff80-$fffe ($007f bytes) ["HRAM"]
\tTOTAL EMPTY: $0000 bytes

SRAM bank #1:
\tSECTION: $a000-$b52f ($1530 bytes) ["Save Data"]
\tTOTAL EMPTY: $0ad0 bytes
"""
with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp, "x.map")
    p.write_text(MAP)
    ram = jb.parse_ram_map(p)
check("RAM map: WRAM0 / HRAM / SRAM free bytes",
      ram[("WRAM0", 0)]["free"] == 4 and ram[("HRAM", 0)]["free"] == 0 and ram[("SRAM", 1)]["free"] == 0xAD0,
      {k: v["free"] for k, v in ram.items()})

consts = jb.rgbasm_constants()
check("constants: rgbasm state file of includes.asm", consts.get("NUM_EVENTS") == 0xA00 and "ITEM_MACHINE" in consts,
      len(consts))

# ---------------------------------------------------------------- projection
rates = {"reserve_kib": 10, "items": [
    {"lot": 1, "name": "fixed", "low": 1, "central": 2, "high": 3},
    {"lot": 1, "name": "done", "low": 50, "central": 50, "high": 50, "built": True},
    {"lot": 1, "name": "gain", "low": -4, "central": -4, "high": -4, "built_if": "nosection:bank31"},
    {"lot": 2, "name": "units", "per": {"count": 10, "built": 4, "low": 1, "central": 2, "high": 3}}]}
room = {"romx_free": 40 * 1024, "has_bank31": True}
rows, free, totals, reserve, margin = jb.margins(rates, room)
check("projection: built items are out, units = count - built, gains count until probed",
      totals == [1 - 4 + 6, 2 - 4 + 12, 3 - 4 + 18], totals)
check("projection: margin = free - projection - reserve", margin == [40 - 3 - 10, 40 - 10 - 10, 40 - 17 - 10], margin)
room["has_bank31"] = False
check("projection: nosection probe takes the gain out once the section is gone",
      jb.margins(rates, room)[2][1] == 14, jb.margins(rates, room)[2])

fake = {"romx_free": 40 * 1024, "has_bank31": True, "events": (10, 20), "toggles": (1, 8), "hooks": [],
        "rom0_free": 302, "battle_core": 587, "wram0_gx_free": 3, "wram0_empty": 4, "hram_free": 0,
        "items_free": 20, "moves_free": 20, "species_free": 2, "wramx_problems": []}
with contextlib.redirect_stdout(io.StringIO()) as out:
    rc_fit = jb.report(fake, rates, set())
rates_tight = json.loads(json.dumps(rates))
rates_tight["items"][0].update(low=20, central=21, high=40)
with contextlib.redirect_stdout(io.StringIO()) as out_warn:
    rc_warn = jb.report(fake, rates_tight, set())    # central 40 - 29 - 10 = 1, worst case below 0
rates_tight["items"][0].update(central=30)
with contextlib.redirect_stdout(io.StringIO()) as out_fail:
    rc_fail = jb.report(fake, rates_tight, set())
check("rule: a central margin >= 0 passes, short output", rc_fit == 0 and len(out.getvalue().splitlines()) == 3,
      out.getvalue().splitlines()[1])
check("rule: worst case below 0 warns but passes", rc_warn == 0 and "WARNING: the worst case" in out_warn.getvalue(),
      out_warn.getvalue().splitlines()[-1])
check("rule: central margin below 0 fails", rc_fail == 1 and "FAIL" in out_fail.getvalue(),
      out_fail.getvalue().splitlines()[-1])

# ---------------------------------------------------------------- the real build
REPO = GX.parents[1]
room = jb.measure_room(REPO)
banks = bank_space.parse_map(REPO / "pokered.map")
check("build: ROM0 free = bank_space", room["rom0_free"] == banks[0]["free"], room["rom0_free"])
check("build: Battle Core room is a pinned room of bank $0f", room["battle_core"] == room["pinned"][0x0F],
      room["battle_core"])
check("build: floating ROMX free is the sum over banks $01-$7f", 0 < room["romx_free"] <= 127 * 0x4000,
      room["romx_free"])
named = sum(1 for line in open(REPO / "constants/event_constants.asm", encoding="utf-8")
            if line.strip().startswith("const EVENT_"))
named += 8  # 12.3: Crystal's EVENT_TEMPORARY_UNTIL_MAP_RELOAD_1-8, named in constants/johto_object_constants.asm
named += len(__import__("json").loads((REPO / "data/johto/event_allocation.json").read_text()))  # 12.4: the converter's allocation
check("build: free event flags = NUM_EVENTS - named flags", room["events"] == (0xA00 - named, 0xA00), room["events"])
check("build: toggles = 256 bits of wToggleableObjectFlags - NUM_TOGGLEABLE_OBJECTS",
      room["toggles"][1] == 256 and room["toggles"][0] == 256 - consts["NUM_TOGGLEABLE_OBJECTS"], room["toggles"])
johto = [b for b in room["hooks"] if b[0] == 0xE0]
check("build: the Johto hook block is $e0-$ef", johto and johto[0][1] == 0xEF and "Johto" in johto[0][2], johto)
check("build: the WRAMX table matches color/wram.asm", not room["wramx_problems"], room["wramx_problems"])
hole = [h for h in room["wramx"][2]["holes"] if h[1] - h[0] + 1 >= 360]
check("build: WRAM bank 2 has a hole of 360 bytes or more (T1 attribute buffer, 10.5e)", hole, hole)
check("build: WRAM bank 2 permanent free bytes", room["wramx"][2]["perm"] > 0, room["wramx"][2]["perm"])
check("build: WRAM0 has the GX free bytes and the empty bytes measured",
      room["wram0_gx_free"] >= 0 and room["wram0_empty"] >= 0, (room["wram0_gx_free"], room["wram0_empty"]))
with contextlib.redirect_stdout(io.StringIO()) as out:
    rc = jb.main([])
check("build: the real rates pass the rule (central margin >= 0)", rc == 0, out.getvalue().splitlines()[1])

# ---------------------------------------------------------------- Crystal clones (optional)
home = Path.home() / "wd"
if (home / "pokecrystal/data/maps/maps.asm").exists() and (home / "pokecrystal-mobile-fra/maps").exists():
    c = jb.measure_crystal(home / "pokecrystal", home / "pokecrystal-mobile-fra")
    stored = json.loads((GX / "johto_budget.json").read_text(encoding="utf-8")).get("crystal")
    check("crystal: the measurement equals the one stored in johto_budget.json", c == stored,
          {k: (c[k], stored.get(k) if stored else None) for k in c if not stored or c[k] != stored.get(k)})
    check("crystal: 223 maps, 31 tilesets, French text over 150 000 bytes",
          c["maps"] == 223 and c["tilesets"] == 31 and c["text_fr"] > 150000, (c["maps"], c["tilesets"], c["text_fr"]))
else:
    print("SKIP crystal: no clones in ~/wd")

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
