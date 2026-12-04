"""B9.3 review, C1: a CARBOS-boosted 6.x Pokémon is converted by the v3 -> v5 migration (release ROM; docs/save-v5.md
"The migration's struct test").

In 6.x, CARBOS adds 2 560 Speed stat exp up to 25 600; a few dozen battles more give Speed stat exp $8340 and Special
$0E00. Bytes 23-26 of that struct read 83 40 0E 00: a nature byte, item $40 (GOLD_TEETH, a key item), ball 14, 0. The
looser IsV5BoxMon of b9560830 took it for "already converted" and kept the stat exp as EVs; 8.0's strict test, which
the fix restores (byte 24 may also be EVERSTONE), converts it.

The v3 fixture (fixtures/v3_14480da6.sav) gets that stat exp in every place the migration reads: party 1, the current
box, a PC box of each SRAM bank (box 4, box 10), Day Care slot 1 (main data) and slot 2 (extension block). Party 2 is
the control: Speed $8000, Special 0, bytes 23-26 = 80 00 00 00, a struct 8.0's test skips too (the bound the plan
accepts). The plain checksum, the box checksums and the block's are written again. After CONTINUE the saved file is
version 5 and every struct equals nature_tools.convert_struct (the rule, independent of the ROM): the boosted ones
converted (EV = min(252, ceil(sqrt(stat exp))), no item, ball 0), the control kept byte for byte.
Fails on b9560830, passes from the B9.3 review fix on (GX_ROM_DIR=<a build> runs it on another build)."""
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import nature_tools as N
import save_tools as S

FIX = pathlib.Path(__file__).resolve().parent / "fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b93v_", dir=os.environ.get("GX_WORKDIR")))
A = S.A
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def exp_bytes(values):
    return b"".join(x.to_bytes(2, "big") for x in values)


BOOSTED = exp_bytes([4000, 5000, 4200, 0x8340, 0x0E00])  # HP, Atk, Def, Speed (25 600 CARBOS + 8 000), Special
CONTROL = exp_bytes([4000, 5000, 4200, 0x8000, 0x0000])  # 8.0's bound: Special stat exp 0
PLACES = [("party", 0), ("curbox", 0), ("box4", 0), ("box10", 0), ("daycare1", 0), ("daycare2", 0)]

src = bytearray((FIX / "v3_14480da6.sav").read_bytes())
check("the fixture is v3, plain checksum", S.version(src) == 3 and S.main_sum_kind(src) == "plain")
offs = {(loc, i): o for loc, i, o in S.struct_offsets(src)}
check("the fixture has a Pokémon in each place (party 1 and 2, current box, boxes 4 and 10, both Day Care slots)",
      all(p in offs for p in PLACES + [("party", 1)]), [p for p in PLACES + [("party", 1)] if p not in offs])
for p in PLACES:
    src[offs[p] + N.MON_EVS:offs[p] + N.MON_EVS + 10] = BOOSTED
src[offs[("party", 1)] + N.MON_EVS:offs[("party", 1)] + N.MON_EVS + 10] = CONTROL
S.fix_main_sum(src)
S.recalc_box_checksums(src)
S.set_ext(src, play=S.ext_saved(src), saved=S.ext_saved(src))  # the block's checksum (slot 2 lives in the saved copy)
check("the edited file is still a valid v3 file (plain main checksum, block checksum)",
      S.main_sum_kind(src) == "plain" and S.ext_sum_ok(src))
raw = {(loc, i): r for loc, i, r in S.structs(src)}
check("model: the boosted struct is not converted yet (is_v4 false: item $40, ball $0E), the control is (8.0's bound)",
      not any(N.is_v4(raw[p]) for p in PLACES) and N.is_v4(raw[("party", 1)]),
      raw[PLACES[0]][N.MON_NATURE:N.MON_NATURE + 4].hex())
sav = TMP / "v3_vitamins.sav"
sav.write_bytes(src)

gx = GX("b93_v3_vitamins", debug=False, sav=sav, rtc=FIX / "v3_14480da6.rtc", feature="save-compat", video=False)
gx.encounters = False
check("CONTINUE", gx.continue_game())
gx.settle(stable=20)
out = TMP / "out.sav"
gx.stop_save(out, TMP / "out.rtc")
gx.close()
res = bytearray(out.read_bytes())
check("the file is the current version, keyed checksum", S.version(res) == S.CURRENT and S.main_sum_kind(res) == "keyed", S.version(res))
got = {(loc, i): r for loc, i, r in S.structs(res)}
evs = [N.ev_of_statexp(int.from_bytes(BOOSTED[k:k + 2], "big")) for k in range(0, 10, 2)]
for p in PLACES:
    g = got.get(p, bytes(33))
    check(f"{p[0]} {p[1] + 1}: converted as 8.0 does (EVs {evs + [evs[4]]}, a derived nature, no item, ball 0)",
          g == N.convert_struct(raw[p]) and list(g[N.MON_EVS:N.MON_EVS + 6]) == evs + [evs[4]] and not any(g[N.MON_ITEM:N.MON_ITEM + 3]),
          f"EVs {list(g[N.MON_EVS:N.MON_EVS + 6])}, bytes 23-26 {g[N.MON_NATURE:N.MON_NATURE + 4].hex()}")
check("party 2 (control, Speed $8000, Special 0): kept byte for byte, as 8.0 keeps it",
      got.get(("party", 1)) == raw[("party", 1)])
check(f"every struct of the file is the model's conversion of the old one ({len(got)} structs)",
      [r for _, _, r in S.structs(res)] == [N.convert_struct(r) for _, _, r in S.structs(src)])

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
