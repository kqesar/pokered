"""B5.8: what the time-based wild tables may and may not touch, read from the build (no
emulator). wGrassRate / wGrassMons keep the Gen 1 layout and size, inside wMainData, so a
save made before Batch 5 loads (the table of the current period is loaded into them, nothing
new is saved); the wild records are in their own ROMX section and the bytes of the ROM are
what data/wild says (every map of WildDataPointers, both ROMs)."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO, _parse_sym, _species_names
import wild_data

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


maps = wild_data.wild_maps()
ids = {name: n for n, name in _species_names().items()}
names = list(maps)
for rom in ("pokered", "pokered_debug"):
    sym = _parse_sym(REPO / f"{rom}.sym")
    A = lambda n: sym[n][1]
    data = (REPO / f"{rom}.gbc").read_bytes()
    main_start, main_end = A("wMainDataStart"), A("wMainDataEnd")
    if rom == "pokered":
        check("wGrassRate and wGrassMons: 1 + 20 bytes, one after the other, inside wMainData (saved)",
              A("wGrassMons") == A("wGrassRate") + 1 and main_start <= A("wGrassRate") < A("wGrassMons") + 20 <= main_end,
              f"${A('wGrassRate'):04x}")
        check("wWaterRate / wWaterMons 29 bytes after wGrassRate, as in Gen 1 (8 bytes of padding)",
              A("wWaterRate") == A("wGrassRate") + 29 and A("wWaterMons") == A("wWaterRate") + 1)
        check("wMainData keeps its size (1941 bytes): the tables took no saved byte", main_end - main_start == 1941, main_end - main_start)
        check("wTimeOfDay is the one the clock keeps (B5.6), nothing new next to it",
              A("wCurTimeOfDay") == A("wTimeOfDay") + 1 and A("wPlayTimeHours") == A("wGXSaveVersion") + 7)
    bank, base = sym["NothingWildMons"]
    ptr_bank, ptr_addr = sym["WildDataPointers"]
    rom_at = lambda b, a: b * 0x4000 + (a - 0x4000) if a >= 0x4000 else a
    byte = lambda b, a: data[rom_at(b, a)]
    check(f"{rom}: the wild records are in bank ${bank:02x} (section 'Wild Data'), the pointer table in bank ${ptr_bank:02x}",
          bank != ptr_bank and bank not in (0, 3), f"${bank:02x}:{base:04x}")
    bad = []
    for i, const in enumerate(names):
        if const == "UNUSED_MAP_0B" and "debug" in rom:
            continue  # the debug ROM's 256+ test map (11.4 f, data/wild/debug_big.asm, b114f_wild_fishing.py)
        p = byte(ptr_bank, ptr_addr + 2 * i) | byte(ptr_bank, ptr_addr + 2 * i + 1) << 8
        rec = maps[const]
        rates = [byte(bank, p + k) for k in range(3)]
        pos = p + 3
        if rates != rec["rates"]:
            bad.append((const, "rates", rates, rec["rates"]))
            continue
        if any(rates):
            tables = []
            for t in range(3):
                tables.append([(byte(bank, pos + 2 * j), byte(bank, pos + 2 * j + 1)) for j in range(10)])
                pos += 20
            exp = [[(lv, ids[sp]) for lv, sp in tab] for tab in rec["grass"]]
            if tables != exp:
                bad.append((const, "tables"))
                continue
        water_rate = byte(bank, pos)
        if water_rate != rec["water_rate"]:
            bad.append((const, "water rate", water_rate))
            continue
        if water_rate:
            water = [(byte(bank, pos + 1 + 2 * j), byte(bank, pos + 2 + 2 * j)) for j in range(10)]
            if water != [(lv, ids[sp]) for lv, sp in rec["water"]]:
                bad.append((const, "water"))
    check(f"{rom}: ROM bytes of the {len(names)} maps = data/wild (rates, 3 tables, water)", not bad, bad[:3] or "ok")

sys.exit(0 if ok else 1)
