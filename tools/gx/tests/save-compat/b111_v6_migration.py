"""Lot 11.1: every save fixture loads into save v6 (W1, W4, the stamp; docs/save-v6-plan.md "The migration rule").

For each file of fixtures/ (5.11, 6.9, 7.0, 8.0, the 9.0 and 9.0.1 real saves, the moved-map saves, and the five files of
Lot 11.1 made by the 10.0, 9.0 and 8.0 release ROMs), the same file is CONTINUEd by
  - the 10.0 release ROM (save_tools.ref100_dir, built outside the repo, SHA1 checked): the v5 file that the proven chain
    writes (a v5 input is left as it is), and the party it holds in WRAM after the load (refreshed from the base data);
  - this build: the cartridge RAM it holds after the load must equal, BYTE FOR BYTE (but the bytes that two runs of a load
    differ in: sound channels, play time, the tileset bit, tile animations, the main checksum), the file that the Python
    model of v6_tools.py makes from the 10.0 one: the PC block built from the old list in Main Data (both copies and the
    checksum), the 102 bytes $d546-$d5ab and $d736 zero, version 6, the keyed checksum valid.
It also checks, in the running game: the freed range and the Johto badge byte are zero in WRAM, the Kanto badges are
untouched, MigrateToV5 runs for a file older than v5 only (a stale Everstone bit of a v5 file does not give the stone again),
and a second load of the file this build wrote migrates nothing and changes nothing (the PC list, the saved copy and its
checksum, the transient clear), then START > SAUVER leaves a consistent PC block.
Files are loaded GX_JOBS at a time."""
import concurrent.futures
import json
import multiprocessing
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
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b111m_", dir=os.environ.get("GX_WORKDIR")))
SECOND = ("v5_gx100_", "v5_gx90_", "v4_gx80", "v3_14480da6")


def one(job):
    name, sav, rtc = job
    out = []

    def check(label, cond, detail=""):
        out.append((bool(cond), f"{name}: {label}: {detail}"))

    ref = S.ref100_dir()
    if ref is None:
        return [(False, f"{name}: the 10.0 build cannot be had")]
    g0 = GX(f"v6ref_{name}", debug=False, rom_dir=ref, sav=sav, rtc=rtc, feature="save-compat", video=False)
    g0.encounters = False
    ok0 = g0.continue_game()
    g0.settle(stable=20)
    party = bytes(g0.mem(A("wPartyDataStart") + i) for i in range(V.PARTY_LEN))
    f5 = V.dump(g0)
    v_in = S.version(bytearray(sav.read_bytes()))
    g0.close()
    check("10.0 CONTINUE", ok0)
    check("the 10.0 file is v5", S.version(bytearray(f5)) == 5, S.version(bytearray(f5)))

    g = GX(f"v6cur_{name}", debug=False, sav=sav, rtc=rtc, feature="save-compat", video=False)
    g.encounters = False
    g.watch("MigrateToV5", "MigrateToV6", "FinishMigration", "LoadGXPCItems")
    check("this build: CONTINUE", g.continue_game())
    g.settle(stable=20)
    f6 = V.dump(g)
    kanto = g.r8("wObtainedBadges")
    ver = g.r8("wGXSaveVersion") & 0x7F
    zero = all(g.r8("wGXV6Transient", i) == 0 for i in range(V.PC_SIZE)) and g.r8("wJohtoBadges") == 0
    hits = {k: g.hits[k] for k in ("MigrateToV5", "MigrateToV6", "FinishMigration", "LoadGXPCItems")}
    pc = g.pc_items()
    pc_saved = g.pc_items(saved=True)
    g.close()
    check("version 7 in WRAM (the v6 step, then the Lot 15d stamp)", ver == 7, ver)
    check("W1 range ($d546-$d5ab) and wJohtoBadges are zero in WRAM", zero)
    check("MigrateToV6 and FinishMigration ran once; the PC block loader did not", hits["MigrateToV6"] == 1
          and hits["FinishMigration"] == 1 and hits["LoadGXPCItems"] == 0, hits)
    # (the label counts entries: for a v5 file it is entered and returns at once, gated by the file's version; what it would
    # have written shows in the byte comparison below, e.g. the stale Everstone bits of v5_gx100_daycare2)
    check("MigrateToV5 is entered once for the migration", hits["MigrateToV5"] == 1, (v_in, hits["MigrateToV5"]))
    f5_kanto = f5[V.main_off(A("wObtainedBadges"))]
    check("the Kanto badges are untouched", kanto == f5_kanto, (kanto, f5_kanto))

    want = V.v6_model(f5, party=party)
    # 11.5: the machines of the old PC box become bits right after the commit, in the PLAY copy of the list only (the saved copy, written by
    # the commit, still has them until the next save): the expected play copy is the old list without the machine ids
    HM01 = 0xC4
    old_list = V.pc_list(f5[V.RANGE:V.RANGE + V.PC_SIZE])
    kept_list = [x for x in old_list if x[0] < HM01]
    if kept_list != old_list:
        play = bytearray(f5[V.RANGE:V.RANGE + V.PC_SIZE])  # RemoveItemFromInventory, machine by machine: the slots after it move up to the first $ff, what follows stays
        while True:
            idx = next((k for k in range(play[0]) if play[1 + 2 * k] >= HM01), None)
            if idx is None:
                break
            play[2 + 2 * idx] = 0  # (its quantity is removed first: 0)
            src, dst = 1 + 2 * (idx + 1), 1 + 2 * idx
            while True:
                play[dst] = play[src]
                src += 1
                dst += 1
                if play[dst - 1] == 0xFF:
                    break
            play[0] -= 1
        want[V.PLAY:V.PLAY + V.PC_SIZE] = bytes(play)
        want[V.SAVED:V.SAVED + V.PC_SIZE] = bytes(play)  # Lot 15d: MigrateToV7 saves the migrated list too (the saved copy, its checksum) before the stamp
        want[V.SUM] = S.checksum(play)
    noisy = V.noise()
    # Lot 15d: a file with machines in its bag also loses them there (MigrateToV7) and gets the TM CASE and the bits: the bag, the case and the
    # persistent reserve are not modelled here (b15d_save_v7 proves them against the file's own items)
    has_machines = any(x[0] >= HM01 for x in V.pc_list(f5[V.RANGE:V.RANGE + V.PC_SIZE])) or any(
        f5[V.main_off(A("wBagItems")) + 2 * k] >= HM01 for k in range(f5[V.main_off(A("wNumBagItems"))]))
    if has_machines:
        noisy = set(noisy) | set(range(V.main_off(A("wNumBagItems")), V.main_off(A("wBagItems")) + 42)) | set(range(V.main_off(A("wTMCaseFlags")), V.main_off(A("wTMCaseFlags")) + 7)) | set(range(V.main_off(A("wTMCaseFlags2")), V.main_off(A("wTMCaseFlags2")) + 5))
    diff = [o for o in range(len(want)) if want[o] != f6[o] and o not in noisy]
    check("the file this build wrote = the model, byte for byte (the machines of the PC box leave the play copy: 11.5)", not diff and len(f6) == len(want), diff[:8])
    check("keyed main checksum valid, version 7", S.main_sum_kind(bytearray(f6)) == "keyed" and S.version(bytearray(f6)) == 7)
    blk = f6[V.SAVED:V.SAVED + V.PC_SIZE]
    check("the PC block: the saved copy is well formed, its checksum right",
          V.list_ok(blk) and f6[V.SUM] == S.checksum(blk), V.pc_list(blk)[:3])
    check("the PC list in the game = the old list of the file without its machines (they are bits: 11.5)", pc == kept_list, (pc[:3], kept_list[:3]))
    check("the saved copy of the list is the old list of the file without its machines (Lot 15d: MigrateToV7 saves it migrated, before the stamp)", pc_saved == kept_list, (pc_saved[:3], kept_list[:3]))
    meta = V.FIX / f"{name}.json"
    if meta.exists():
        want_pc = [tuple(x) for x in json.loads(meta.read_text()).get("pc_items", [])]
        want_pc = [x for x in want_pc if x[0] < HM01]  # (11.5: the machines are bits)
        if want_pc:
            check("the PC list is the one the builder put there (without machines)", pc == want_pc, (len(pc), len(want_pc)))

    if name.startswith(SECOND):
        work = TMP / name
        work.mkdir(exist_ok=True)
        # a second load of the v6 file: nothing to migrate, nothing written, then a real save
        with open(work / "v6.sav", "wb") as f:
            f.write(f6)
        g2 = GX(f"v6again_{name}", debug=False, sav=work / "v6.sav", rtc=rtc, feature="save-compat", video=False)
        g2.encounters = False
        g2.watch("MigrateToV6", "FinishMigration", "LoadGXPCItems")
        check("second load: CONTINUE", g2.continue_game())
        g2.settle(stable=20)
        h2 = {k: g2.hits[k] for k in ("MigrateToV6", "FinishMigration", "LoadGXPCItems")}
        again = V.dump(g2)
        pc2 = g2.pc_items()
        check("second load: no migration, the PC loader ran, the list is the same", h2 == {"MigrateToV6": 0, "FinishMigration": 0, "LoadGXPCItems": 1}
              and pc2 == pc, h2)
        d2 = [o for o in range(len(again)) if again[o] != f6[o] and o not in noisy]
        check("second load: the file is unchanged", not d2, d2[:8])
        check("save, then the PC block is consistent", g2.save_game())
        saved = V.dump(g2)
        blk2 = saved[V.PLAY:V.PLAY + V.PC_SIZE]
        check("after START > SAUVER: play = saved, checksum right, list unchanged", blk2 == saved[V.SAVED:V.SAVED + V.PC_SIZE]
              and saved[V.SUM] == S.checksum(blk2) and V.pc_list(blk2) == pc and S.main_sum_kind(bytearray(saved)) == "keyed"
              and S.version(bytearray(saved)) == 7)
        g2.close()
    return out


if __name__ == "__main__":
    ok = True
    jobs = V.fixtures()
    workers = max(1, int(os.environ.get("GX_JOBS", "4")))
    ctx = multiprocessing.get_context("spawn")
    ref = S.ref100_dir()  # built once here, so the workers do not race for it
    assert ref is not None, "the 10.0 build cannot be had"
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
        for lines in pool.map(one, jobs):
            for good, text in lines:
                ok &= good
                print(("OK  " if good else "FAIL") + " " + text, flush=True)
    shutil.rmtree(TMP, ignore_errors=True)
    print("ALL OK" if ok else "FAILURES")
    sys.exit(0 if ok else 1)
