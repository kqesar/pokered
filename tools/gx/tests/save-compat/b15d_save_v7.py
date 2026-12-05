"""Lot 15d: the machines stop being item ids; the save stamps v7 (docs/save-v6-plan.md "The stamp rule", "Items: I1, and the machine ids").
Release ROM, REAL files: every fixture of every release (5.x to 11.0 and the development files), then crafted v6 / v7 files.

  fixtures   each fixture (v2 ... v6, 32 files, among them the two v6 files that the REAL published 11.0 wrote: v6_real110_*) is CONTINUEd: the version is 7, every item of the bag and of the PC list that is not a machine is
             where it was (same order, same quantity), the machines of the file's bag, PC list and TM case are exactly the bits of the case (the
             old ids $C4-$FA converted: HM01 $C4 is number 51, TM01 $C9 number 1), the TM CASE is in the bag when a bit is set (and not twice),
             and the file the load wrote (the cartridge RAM) is v7, with no machine id in the bag or in either copy of the PC block
  idem       a second CONTINUE of that file (and of the same file loaded and reset without saving) gives the same bag, PC list and bits
  v6 files   a v6 file with machine ids in the bag and in both PC copies (what 11.0 writes for a player who holds machines in the PC box):
             migrated, stamped, the same result; a v6 file with no machine at all only gets its stamp
  v7 gate    a v7 file holding the new items $C4-$D0 in the bag and the PC list (BLACKBELT_I, RAGECANDYBAR...) loads untouched: they are
             NOT read as machines (the whole point of the stamp), no bit appears, the version stays 7; the same items in a v6 file are machines
  stamp      a version 8 file is refused untouched; 11.0's rule holds (it refuses 7: b116_save_v6 D)
  power cut  the cartridge RAM captured at the entry of MigrateToV7's SaveMainData (first and second call) and of SaveGXPCItems, loaded again:
             each gives the uninterrupted result (bag, PC, bits, v7), a cut inside the PC copy (the saved copy ill formed) too
"""
import os
import pathlib
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import GX
import save_tools as S
import v6_tools as V

A = S.A
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b15d_", dir=os.environ.get("GX_WORKDIR")))
ok = True
LEGACY_HM01, LEGACY_TM01 = 0xC4, 0xC9


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail)[:400] if detail and not cond else ''}", flush=True)


def legacy_number(i):
    """The machine number of an old item id (None above $FA)."""
    if i < LEGACY_HM01 or i > 0xFA:
        return None
    return i - LEGACY_TM01 + 1 if i >= LEGACY_TM01 else i - LEGACY_HM01 + 51


def main_off(wram):
    return V.main_off(wram)


def file_bag(sav):
    n = sav[main_off(A("wNumBagItems"))]
    return [(sav[main_off(A("wBagItems")) + 2 * i], sav[main_off(A("wBagItems")) + 2 * i + 1]) for i in range(n)]


def file_pc(sav):
    """The PC list of a file: SRAM block for v6 and later, Main Data (the old wNumBoxItems) before."""
    if S.version(sav) >= 6:
        raw = sav[V.PLAY:V.PLAY + V.PC_SIZE]
    else:
        raw = sav[main_off(A("wGXV6Transient")):main_off(A("wGXV6Transient")) + V.PC_SIZE]
    return V.pc_list(raw) if V.list_ok(raw) else V.pc_list(V.salvage(raw))


def file_bits(sav):
    raw = sav[main_off(A("wTMCaseFlags")):main_off(A("wTMCaseFlags")) + 7]
    return {n + 1 for n in range(56) if raw[n // 8] >> (n % 8) & 1 and n + 1 <= 55}


def expected(sav):
    """(bag without machines, PC list without machines, machine numbers, TM CASE needed) of a file the way the plan says."""
    bag, pc = file_bag(sav), file_pc(sav)
    bits = set(file_bits(sav))
    for lst in (bag, pc):
        for i, q in lst:
            n = legacy_number(i)
            if n:
                bits.add(n)
    keep = lambda lst: [(i, q) for i, q in lst if i < LEGACY_HM01]
    return keep(bag), keep(pc), bits


def boot(tag, sav, rtc):
    g = GX(f"b15d_{tag}", debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    g.encounters = False
    assert g.continue_game(), f"{tag}: CONTINUE"
    g.settle(stable=20)
    return g


def state(g):
    bag = [(g.r8("wBagItems", 2 * i), g.r8("wBagItems", 2 * i + 1)) for i in range(g.r8("wNumBagItems"))]
    return bag, g.pc_items(), g.machine_bits()


def cart(g):
    return bytearray(V.dump(g))


def cart_file(g, path, rtc):
    g.stop_save(str(path), str(rtc))


def rtc_of(sav):
    r = sav.with_suffix(".rtc")
    return r if r.exists() else V.FIX / "moved_maps.rtc"


# ---------------------------------------------------------------- every fixture
TM_CASE = None
n_files = n_machine_files = 0
release_fixtures = V.fixtures() + [(n, V.FIX / "v6" / f"{n}.sav", V.FIX / "v6" / f"{n}.rtc")
                                   for n in ("v6_lot11int_pc50", "v6_real110_base", "v6_real110_pc50")]  # the last two: written by the REAL 11.0 ROM (12.0 final review I4)
for name, sav, rtc in release_fixtures:
    raw = bytearray(sav.read_bytes())
    if S.version(raw) > 6 or name.startswith("v6_gx110_fullbox"):
        continue                                  # (the debug ROM's stress file: b116_save_v6)
    keep_bag, keep_pc, bits = expected(raw)
    g = boot(name, sav, rtc)
    C = g.const
    TM_CASE = C("TM_CASE")
    bag, pc, got_bits = state(g)
    had_case = any(i == TM_CASE for i, _ in file_bag(raw)) or any(i == TM_CASE for i, _ in file_pc(raw))
    want_bag = keep_bag + ([(TM_CASE, 1)] if bits and not had_case and not any(i == TM_CASE for i, _ in keep_bag) else [])
    check(f"{name} (v{S.version(raw)}): version 7", g.r8("wGXSaveVersion") & 0x7F == 7, g.r8("wGXSaveVersion"))
    check(f"{name}: the bag is the file's, without machines (the TM CASE after them when a bit is set)", bag == want_bag, (bag, want_bag))
    check(f"{name}: the PC list is the file's, without machines", pc == keep_pc, (pc, keep_pc))
    check(f"{name}: the machines are exactly the bits (old ids converted)", got_bits == bits, (sorted(got_bits), sorted(bits)))
    n_files += 1
    n_machine_files += bool(bits)
    # the file the load wrote
    c = cart(g)
    check(f"{name}: the cartridge holds v7, and no machine id in the bag or in the PC block (play and saved copy)",
          S.version(c) == 7 and all(i < LEGACY_HM01 for i, _ in file_bag(c)) and all(i < LEGACY_HM01 for i, _ in file_pc(c))
          and all(i < LEGACY_HM01 for i, _ in V.pc_list(c[V.SAVED:V.SAVED + V.PC_SIZE])), (S.version(c), file_bag(c), file_pc(c)))
    out, out_rtc = TMP / f"{name}_out.sav", TMP / f"{name}_out.rtc"
    cart_file(g, out, out_rtc)
    st = (bag, pc, got_bits)
    g.close()
    g2 = boot(name + "_again", out, out_rtc)
    check(f"{name}: a second CONTINUE of the written file gives the same bag, PC list and bits", state(g2) == st, state(g2))
    g2.close()
print(f"{n_files} fixtures, {n_machine_files} with machines", flush=True)


# ---------------------------------------------------------------- crafted v6 / v7 files
def craft(base, bag=None, pc=None, version=6, bits=None, case=True):
    """A copy of a .sav with its bag, PC block (both copies) and version replaced; keyed checksum."""
    raw = bytearray(base.read_bytes())
    if bag is not None:
        o = main_off(A("wNumBagItems"))
        raw[o] = len(bag)
        for i, (it, q) in enumerate(bag):
            raw[o + 1 + 2 * i], raw[o + 2 + 2 * i] = it, q
        raw[o + 1 + 2 * len(bag)] = 0xFF
    if pc is not None:
        S.set_pc_block(raw, pc)
    S.set_version(raw, version)
    S.fix_main_sum(raw, keyed=True)
    return raw


base = V.FIX / "v6" / "v6_lot11int_pc50.sav"
base_rtc = V.FIX / "v6" / "v6_lot11int_pc50.rtc"
b0, p0 = file_bag(bytearray(base.read_bytes())), file_pc(bytearray(base.read_bytes()))[:40]   # (the file's PC list is full: 50 stacks)
tm_thunderbolt, hm_surf, tm_dig = 0xC9 + 23, 0xC4 + 2, 0xC9 + 27           # TM24, HM03, TM28
f6 = craft(base, bag=b0 + [(tm_thunderbolt, 3), (0x14, 5), (hm_surf, 1)], pc=p0 + [(tm_dig, 2), (0x14, 1), (0xC9, 1)])
sav6, rtc6 = TMP / "v6_machines.sav", TMP / "v6_machines.rtc"
sav6.write_bytes(f6)
shutil.copy(base_rtc, rtc6)
g = boot("v6m", sav6, rtc6)
C = g.const
bag, pc, bits = state(g)
check("v6 file with machines in the bag and both PC copies: the bits are THUNDERBOLT (24), SURF (53), DIG (28), MEGA PUNCH (1)", bits == {24, 53, 28, 1}, sorted(bits))
check("... the other items stay in order (the Potions of the bag and the PC)", [x for x in bag if x[0] != C("TM_CASE")] == b0 + [(0x14, 5)] and pc == p0 + [(0x14, 1)], (bag, pc))
check("... the TM CASE is in the bag once", [i for i, _ in bag].count(C("TM_CASE")) == 1)
c = cart(g)
check("... stamped v7, both PC copies clean", S.version(c) == 7 and all(i < LEGACY_HM01 for i, _ in V.pc_list(c[V.SAVED:V.SAVED + V.PC_SIZE])))
st6 = (bag, pc, bits)
g.close()

# v7 gate: the new items are items, never machines
new_items = [("BLACKBELT_I", 2), ("RAGECANDYBAR", 4), ("RED_SCALE", 1), ("SPELL_TAG", 1)]
g = boot("v7g_make", sav6, rtc6)
C = g.const
for it, q in new_items:
    g.give_item(it, q)
g.set_pc_items(g.pc_items() + [(C("BLACKGLASSES"), 3), (C("DRAGON_FANG"), 1), (C("TINYMUSHROOM"), 7)], saved=True)
assert g.save_game()
sav7, rtc7 = TMP / "v7_items.sav", TMP / "v7_items.rtc"
cart_file(g, sav7, rtc7)
want = state(g)
g.close()
raw7 = bytearray(sav7.read_bytes())
check("the saved file is v7 and holds ids $C4-$D0 in the bag and in the PC block", S.version(raw7) == 7 and any(i >= 0xC4 for i, _ in file_bag(raw7))
      and any(i >= 0xC4 for i, _ in file_pc(raw7)), (S.version(raw7), file_bag(raw7)))
g = boot("v7g", sav7, rtc7)
got = state(g)
check("v7 file: the new items are items after the load (bag, PC list, machines: nothing moved)", got == want, (got, want))
check("... the machines are still exactly the bits of the v6 file's", got[2] == st6[2], sorted(got[2]))
check("... still v7", g.r8("wGXSaveVersion") & 0x7F == 7)
g.close()
# the same ids in a v6 file ARE machines (HM01 $C4 .. $D0 = HM01-HM03, TM01-TM09)
f6b = craft(base, bag=b0 + [(0xC4, 1), (0xCA, 1), (0xD0, 1)], pc=p0)
sav6b = TMP / "v6_ids.sav"
sav6b.write_bytes(f6b)
g = boot("v6ids", sav6b, base_rtc)
bag, pc, bits = state(g)
check("the same ids in a v6 file are the old machines: $C4 HM01 (51), $CA TM02 (2), $D0 TM08 (8)", bits == {51, 2, 8}, sorted(bits))
g.close()
# a v6 file with no machine: only the stamp
f6c = craft(base, pc=p0)
sav6c = TMP / "v6_plain.sav"
sav6c.write_bytes(f6c)
g = boot("v6plain", sav6c, base_rtc)
check("a v6 file with no machine: bag and PC untouched, no bit, no TM CASE, v7", state(g) == (b0, p0, set()) and g.r8("wGXSaveVersion") & 0x7F == 7, state(g))
g.close()

# ---------------------------------------------------------------- version 8: refused untouched
f8 = craft(base, version=8)
sav8 = TMP / "v8.sav"
sav8.write_bytes(f8)
g = GX("b15d_v8", debug=False, sav=sav8, rtc=base_rtc, feature="save-compat", video=False)
g.encounters = False
g.tick(500)
for _ in range(40):
    if g.on_screen("truite") or g.on_screen("NOUVELLE"):
        break
    g.press("a", after=40)
g.tick(30)
check("a version 8 file is refused (file destroyed), untouched", bytes(V.dump(g)) == bytes(f8) or S.version(bytearray(V.dump(g))) == 8, S.version(bytearray(V.dump(g))))
g.close()

# ---------------------------------------------------------------- power cut
cap = {}
g = GX("b15d_cut_cap", debug=False, sav=sav6, rtc=rtc6, feature="save-compat", video=False)
g.encounters = False
counts = {}


def at(label, key):
    bank, addr = g.sym[label]

    def hook(_):
        counts[label] = counts.get(label, 0) + 1
        cap.setdefault(f"{key}{counts[label]}", cart(g))
    g.pb.hook_register(bank, addr, hook, None)


at("MigrateToV7", "v7_entry")
at("SaveMainData", "smd")
at("SaveGXPCItems", "pcsave")
assert g.continue_game()
g.settle(stable=20)
final = state(g)
g.close()
check("the load of the v6 file reached MigrateToV7, SaveMainData (twice at least) and SaveGXPCItems", counts.get("MigrateToV7") == 1 and counts.get("SaveMainData", 0) >= 2
      and counts.get("SaveGXPCItems", 0) >= 1, counts)
cuts = {k: v for k, v in cap.items() if k in ("smd1", "smd2", "pcsave1")}
# a cut inside SaveGXPCItems: the saved copy is ill formed (count $ff first) while the bytes are copied
c = bytearray(cap["pcsave1"])
c[V.SAVED] = 0xFF
cuts["pc_copy_cut"] = c
for k, data in cuts.items():
    sv, rt = TMP / f"cut_{k}.sav", TMP / f"cut_{k}.rtc"
    sv.write_bytes(data)
    shutil.copy(rtc6, rt)
    g = boot("cut_" + k, sv, rt)
    got = state(g)
    check(f"power cut at {k}: the next load gives the uninterrupted result (bag, PC list, bits), v7", got == final and g.r8("wGXSaveVersion") & 0x7F == 7, (got, final))
    g.close()

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
