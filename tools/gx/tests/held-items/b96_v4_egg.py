"""B9.6 (review M4): the Day Care of a migrated 8.0 save (v4) gives the same egg as before (docs/held-items-ui.md).

fixtures/v4_gx80.sav (the stone given to the Day Care slot 1) and v4_gx80_slot2.sav (slot 2), release ROM, CONTINUE (the
migration to v5 turns the legacy bit into the EVERSTONE in byte 24 of the holder): `CreateEgg` 300 times with the real
`Random` gives an egg whose nature is the holder's, every time (8.0 did the same with the bit), and not the other parent's."""
import os, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import json
from harness import GX
import breeding_tools as B
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
ok = True
N = 300
NEW = 5


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


for name in ("v4_gx80", "v4_gx80_slot2"):
    meta = json.loads((FIX / f"{name}.json").read_text())
    holder = meta["everstone_day_care_slot"]
    orig = bytearray((FIX / f"{name}.sav").read_bytes())
    gx = GX(f"b96_v4_egg_{name}", debug=False, sav=FIX / f"{name}.sav", rtc=FIX / f"{name}.rtc", feature="held-items", video=False)
    gx.encounters = False
    check(f"{name}: CONTINUE", gx.continue_game())
    gx.settle(stable=20)
    C = gx.const
    NAT, ITEM = C("MON_NATURE"), C("MON_ITEM")
    slots = {loc: raw for loc, _, raw in S.structs(orig) if loc.startswith("daycare")}
    nature = {k: slots[f"daycare{k}"][NAT] for k in (1, 2)}
    other = 2 if holder == 1 else 1
    check(f"{name}: the fixture's two Day Care Pokémon have different natures (the stone's holder: slot {holder})",
          nature[1] != nature[2], (hex(nature[1]), hex(nature[2])))
    in_ram = {1: gx.mem(gx.addr("wDayCareMon") + ITEM), 2: gx.sram(1, gx.addr("sGXDayCare2Mon") + ITEM)[0]}
    check(f"{name}: migrated: byte 24 of slot {holder} is EVERSTONE, the other slot holds nothing",
          in_ram[holder] == C("EVERSTONE") and in_ram[other] == 0, in_ram)
    got = set()
    for _ in range(N):
        B.set_party_size(gx, NEW)
        gx.call("CreateEgg")
        egg = B.party_mon(gx, NEW)
        got.add(egg[NAT] & 0x9F)             # (the ability slot bits are another matter)
    check(f"{name}: {N} eggs, every one with slot {holder}'s nature ({nature[holder] & 0x9F:#x}), never slot {other}'s",
          got == {nature[holder] & 0x9F}, sorted(hex(g) for g in got))
    gx.close()

print("ALL OK" if ok else "FAILURES")
raise SystemExit(0 if ok else 1)
