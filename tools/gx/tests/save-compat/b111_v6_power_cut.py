"""Lot 11.1: a power cut at any write of the v5 -> v6 migration leaves a file that loads to the same final file
(docs/save-v6-plan.md "Order of writes in the v6 step", docs/save-v5.md "Power cut" for the style).

One load of each fixture records the cartridge RAM at the entry of each step of the load and of FinishMigration (MigrateToV6 runs first, before UpgradeGXSave, since 11.4), the moment a cut would
freeze it: MigrateToV5 (v<5 files), MigrateToV6 (nothing written), MigrateToV6.sealSaved (both PC copies written, the
saved checksum not), SavePartyAndDexData, SaveGXExtData, SaveMainData (everything written but the commit) and
SealMainChecksum#2 (inside the commit: the main data copied, its checksum not). Each capture is loaded again and the file
it writes must equal the uninterrupted one, byte for byte (but the bytes a load differs in by itself). Besides:
  - before the commit the file is still the old version, and its PC items are still in Main Data (that is what makes a
    re-run possible); the new block may hold anything;
  - synthetic cuts inside the block copies: the play copy written up to k bytes (1, 2, 50, 101) and then the saved copy
    up to k bytes, over a v5 file, with the old list left in Main Data: same final file;
  - a cut inside the commit (stale main checksum) is a destroyed file (status 1), as in every version, and no CONTINUE;
  - a write that does not hold (a byte of the block flipped after its copy, at MigrateToV6.sealSaved): the read-back finds it,
    the migration returns carry, nothing is committed (the file stays v5, the main data byte for byte), status 1.
Files: the new v5 fixtures (list, PC 50, gym, machines), the 8.0 file (v4: MigrateToV5 and the chain) and the 6.9 file (v3)."""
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
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b111p_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


NOISE = V.noise()
FILES = ("v5_gx100_pc50", "v5_gx100_gym", "v5_gx90_machines", "v4_gx80", "v3_14480da6")


def rtc_of(name):
    r = V.FIX / f"{name}.rtc"
    return r if r.exists() else V.FIX / "moved_maps.rtc"


def load(tag, sav, rtc, status_only=False, hook=None):
    g = GX(f"b111p_{tag}", debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    g.encounters = False
    g.watch("MigrateToV6", "FinishMigration")
    if hook:
        hook(g)
    if status_only:
        g.tick(500)
        for _ in range(40):
            if g.on_screen("truite") or g.on_screen("NOUVELLE"):
                break
            g.press("a", after=40)
        g.tick(30)
        return g
    assert g.continue_game(), f"{tag}: CONTINUE"
    g.settle(stable=20)
    return g


for name in FILES:
    sav, rtc = V.FIX / f"{name}.sav", rtc_of(name)
    orig = bytearray(sav.read_bytes())
    v_in = S.version(orig)
    gx = GX(f"b111p_cap_{name}", debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    gx.encounters = False
    caps, counts = {}, {}

    def at(label, *ns):
        bank, addr = gx.sym[label]

        def hook(_, label=label, ns=ns):
            counts[label] = counts.get(label, 0) + 1
            if counts[label] in ns:
                caps[f"{label}#{counts[label]}"] = V.dump(gx)
        gx.pb.hook_register(bank, addr, hook, label)

    for label, ns in (("MigrateToV5", (1,)), ("MigrateToV6", (1,)), ("MigrateToV6.sealSaved", (1,)),
                      ("SavePartyAndDexData", (1,)), ("SaveGXExtData", (1,)), ("SaveMainData", (1,)), ("SealMainChecksum", (2,))):
        at(label, *ns)
    check(f"{name}: CONTINUE", gx.continue_game())
    gx.settle(stable=20)
    final = bytearray(V.dump(gx))
    gx.close()
    need = ["MigrateToV6#1", "MigrateToV6.sealSaved#1", "SavePartyAndDexData#1", "SaveGXExtData#1", "SaveMainData#1",
            "SealMainChecksum#2"] + (["MigrateToV5#1"] if v_in < 5 else [])
    check(f"{name}: every cut point was reached", all(k in caps for k in need), sorted(caps))
    check(f"{name}: the uninterrupted load wrote v7 (v6 then the stamp) with the PC block", S.version(final) == 7 and V.list_ok(final[V.PLAY:V.PLAY + V.PC_SIZE])
          and V.list_ok(final[V.SAVED:V.SAVED + V.PC_SIZE])
          # (11.5: the machines of the box become bits in the play copy right after the commit: play = saved without the machine ids)
          and V.pc_list(final[V.PLAY:V.PLAY + V.PC_SIZE]) == [x for x in V.pc_list(final[V.SAVED:V.SAVED + V.PC_SIZE]) if x[0] < 0xC4])

    old_list = bytes(caps["MigrateToV6#1"][V.RANGE:V.RANGE + V.PC_SIZE])
    for key in need:
        cap = bytearray(caps[key])
        if key != "SealMainChecksum#2":
            check(f"{name} {key}: the file is still v{v_in} and the old PC list is still in Main Data",
                  S.version(cap) == v_in and bytes(cap[V.RANGE:V.RANGE + V.PC_SIZE]) == bytes(orig[V.RANGE:V.RANGE + V.PC_SIZE])
                  if v_in == 5 else S.version(cap) == v_in)
        cut = TMP / f"{name}_{key.replace('#', '_').replace('.', '_')}.sav"
        cut.write_bytes(cap)
        if key == "SealMainChecksum#2":
            g = load(f"{name}_{key}", cut, rtc, status_only=True)
            check(f"{name} {key}: a stale checksum is a destroyed file (status 1), no CONTINUE, as in every version",
                  g.r8("wSaveFileStatus") == 1 and not g.on_screen("CONTINUE"), g.r8("wSaveFileStatus"))
            g.close()
            continue
        g = load(f"{name}_{key}", cut, rtc)
        res = bytearray(V.dump(g))
        check(f"{name} {key}: migrated again at this load (v7, MigrateToV6 once)", g.r8("wGXSaveVersion") & 0x7F == 7
              and g.hits["MigrateToV6"] == 1, g.hits["MigrateToV6"])
        g.close()
        diff = [o for o in range(len(res)) if res[o] != final[o] and o not in NOISE]
        check(f"{name} {key}: the file written by that load = the uninterrupted one, byte for byte", not diff, diff[:8])

    if v_in == 5:
        # cuts inside the copies of the block (the file otherwise as it was: v5, the old list in Main Data)
        old = bytes(orig[V.RANGE:V.RANGE + V.PC_SIZE])
        new = bytes(final[V.PLAY:V.PLAY + V.PC_SIZE])
        junk = S.noise(V.PC_SIZE, 5)
        for label, play_k, saved_k in (("play 1", 1, 0), ("play 2", 2, 0), ("play 50", 50, 0), ("play 101", 101, 0),
                                       ("play done, saved 1", 102, 1), ("play done, saved 50", 102, 50), ("play done, saved 101", 102, 101)):
            cap = bytearray(orig)
            cap[V.PLAY:V.PLAY + V.PC_SIZE] = junk
            cap[V.SAVED:V.SAVED + V.PC_SIZE] = junk[::-1]
            cap[V.PLAY:V.PLAY + play_k] = new[:play_k]
            cap[V.SAVED:V.SAVED + saved_k] = new[:saved_k]
            cut = TMP / f"{name}_syn_{label.replace(' ', '_').replace(',', '')}.sav"
            cut.write_bytes(cap)
            g = load(f"{name}_syn", cut, rtc)
            res = bytearray(V.dump(g))
            g.close()
            diff = [o for o in range(len(res)) if res[o] != final[o] and o not in NOISE]
            check(f"{name} cut in the block copy ({label}): loads to the uninterrupted file", not diff, diff[:8])

        # a write that does not hold: flip one byte of the saved copy right after it was written
        def corrupt(g):
            bank, addr = g.sym["MigrateToV6.sealSaved"]

            def hook(_):
                g.pb.memory[1, g.sym["sGXPCItemsSaved"][1] + 3] ^= 0x55
            g.pb.hook_register(bank, addr, hook, "corrupt")
        g = load(f"{name}_bad", sav, rtc, status_only=True, hook=corrupt)
        after = V.dump(g)
        status, mig = g.r8("wSaveFileStatus"), g.hits["MigrateToV6"]
        # review M1: a NEW GAME saved now must ask before it overwrites that intact file (SaveMenu looks at the file whatever the status says)
        same = g.call("CheckPreviousSaveFile")["F"] & 0x80          # z: "nothing to ask" (the same game, or no file / a damaged one)
        g.w8("wPlayerID", g.r8("wPlayerID") ^ 0xFF)                 # another game's ID, as a new game has
        other = g.call("CheckPreviousSaveFile")["F"] & 0x80
        g.close()
        check(f"{name}: after the failed migration the intact file is an older file: a new game is asked before it overwrites it",
              same and not other, (same, other))
        main = range(S.fpos(1, A("sGameData")), S.fpos(1, A("sMainDataCheckSum")) + 1)
        check(f"{name}: a write that does not hold is found: status 1, nothing committed (main data and checksum as they were)",
              mig == 1 and status == 1 and all(after[o] == orig[o] for o in main) and S.version(bytearray(after)) == 5,
              (mig, status))



# ---------------------------------------------------------------------------------------------- a normal save (review I2)
# SaveGameData writes the PC block right after the main data (which holds the bag), and the saved copy is ill formed (count $ff)
# while it is written: a cut anywhere from the first store of SaveGXPCItems on keeps the NEW list (nothing lost, nothing doubled);
# the only stale state is the few cycles between the main checksum and that first store (the entry capture), which is the old list.
def bag_of(g):
    return [(g.r8("wBagItems", 2 * i), g.r8("wBagItems", 2 * i + 1)) for i in range(g.r8("wNumBagItems"))]


def set_bag(g, items):
    for i, (it, q) in enumerate(items):
        g.w8("wBagItems", it, 2 * i)
        g.w8("wBagItems", q, 2 * i + 1)
    g.w8("wBagItems", 0xFF, 2 * len(items))
    g.w8("wNumBagItems", len(items))


def totals(bag, pc):
    out = {}
    for it, q in bag + pc:
        out[it] = out.get(it, 0) + q
    return out


sav, rtc = V.FIX / "v5_gx100_base.sav", V.FIX / "v5_gx100_base.rtc"
g = GX("b111p_win", debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
g.encounters = False
assert g.continue_game()
g.settle(stable=20)
POTION, GREAT = g.const("POTION"), g.const("GREAT_BALL")
caps = {}
for label in ("SaveGXPCItems", "SealGXPCItemsSaved", "SaveCurrentBoxData", "SavePartyAndDexData"):
    bank, addr = g.sym[label]
    g.pb.hook_register(bank, addr, lambda _, label=label: caps.setdefault(label, V.dump(g)), label)
for scenario in ("deposit", "withdraw"):
    pc_old, bag_old = g.pc_items(), bag_of(g)
    pc_new, bag_new = list(pc_old), list(bag_old)
    if scenario == "deposit":    # 3 of the 5 POTIONs go to the PC (stack 1 -> 4)
        bag_new = [(it, q - 3 if it == POTION else q) for it, q in bag_old]
        pc_new = [(it, q + 3 if it == POTION else q) for it, q in pc_old]
    else:                        # 5 of the 12 GREAT BALLs come out of the PC into the bag
        bag_new = bag_old + [(GREAT, 5)]
        pc_new = [(it, q - 5 if it == GREAT else q) for it, q in pc_old]
    set_bag(g, bag_new)
    g.set_pc_items(pc_new, saved=False)       # the play copy is the new list, the saved copy still the old one
    caps.clear()
    assert g.save_game(), scenario
    check(f"normal save, {scenario}: every cut point was reached", len(caps) == 4, sorted(caps))
    states = dict(caps)
    # cuts inside the copy of the saved block: the count $ff first, then k bytes of the new list, count and checksum still old
    entry = bytearray(caps["SaveGXPCItems"])
    new_raw = bytes(g.pc_items_raw())
    for k in (0, 1, 2, 50, 101):
        d = bytearray(entry)
        d[V.SAVED] = 0xFF
        d[V.SAVED + 1:V.SAVED + 1 + k] = new_raw[1:1 + k]
        states[f"copy {k}"] = d
    for label, cap in states.items():
        cut = TMP / f"win_{scenario}_{label.replace(' ', '_')}.sav"
        cut.write_bytes(bytes(cap))
        h = load(f"win_{scenario}_{label}", cut, rtc)
        pc, bag = h.pc_items(), bag_of(h)
        h.close()
        stale = label == "SaveGXPCItems"        # the entry itself: the main data is written, the PC block not yet
        want_pc = pc_old if stale else pc_new
        check(f"normal save, {scenario}, cut at {label}: {'the old list (the few-cycle window, documented)' if stale else 'the new list'}, the new bag, "
              "no item lost or doubled" if not stale else f"normal save, {scenario}, cut at {label}: the old list (the few-cycle window, documented), the new bag",
              pc == want_pc and bag == bag_new and (stale or totals(bag, pc) == totals(bag_new, pc_new)),
              (pc[:3], bag[-2:]))
    g.set_pc_items(pc_new)
g.close()

shutil.rmtree(TMP, ignore_errors=True)
print("ALL OK" if ok else "FAILURES")
sys.exit(0 if ok else 1)
