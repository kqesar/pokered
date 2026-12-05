"""Lot 11.6: the rest of save v6 (docs/save-v6-plan.md): the Johto block, its recovery, the future-version rule, the dex extension, a full-box file.

  A. a v6 file written by lot11-int BEFORE 11.6 (fixtures/v6/v6_lot11int_pc50, made by commit e4c785dd's release ROM): it has no Johto block. The
     load builds one (format byte 1, zeros, both copies and the checksum) and writes NOTHING else (the file is the input plus those 513 bytes, byte for byte), whether the
     tail of the file is zeros, $FF (a cartridge RAM never written on most emulators and flash carts) or noise; CONTINUE lands on the same
     cell; a second load changes nothing and does not save the block again; START > SAUVER leaves play = saved, the checksum right, the PC list as it was.
  B. the recovery matrix (review I4): the saved copy sound (format byte and checksum) becomes the play copy; a saved copy with a bad checksum or a format
     byte of 0 (a cut in the middle of the copy) is rebuilt from the play copy when that one is sound; only when the play copy is ill formed too
     (zeros, $FF x 256 whose checksum is right, noise) is a new block made; cuts after k bytes of the copy, between the format byte and the checksum.
  C. real cuts during START > SAUVER: the file frozen at the entry of InvalidateGXJohtoSaved, SaveGXPCItems, SaveGXJohto, SaveCurrentBoxData and SavePartyAndDexData
     loads, and the Johto block is the old one only before InvalidateGXJohtoSaved (the few cycles right after the main checksum, review M2) and the new one from
     SaveGXPCItems on (the saved copy's format byte is 0 from there: the play copy is recovered).
  G. (review M1) a v5 file whose cartridge tail holds a sound Johto block (an 11.x game's, left alone by a 10.0 New Game): the migration does not adopt it,
     both copies become a new block.
  D. the downgrade rule: a file of a version above this build's (stamp 7, keyed checksum right) is refused like a damaged one (status 1, no CONTINUE) and
     the cartridge RAM is not touched; the 9.0 and 10.0 refusal of v6 is b111_v6_downgrade.py (its file now carries the Johto block).
  E. the dex extension (flags 201-296 of the GX block): zero in every older fixture, both copies, so the v6 step needs no write for it; and in the full-box file
     the flags survive a load, a save and a second load, in both copies, with the checksum of the block right.
  F. fixtures/v6/v6_gx110_fullbox (the debug ROM, 266 Pokemon: the party, the current box and the 12 boxes full, test species of 256+ and moves of 256+, Day Care
     slot 2 in use): every Pokemon of every place byte for byte after a load and a START > SAUVER (byte 25 move bits and byte 26 species high byte included),
     the box checksums right, the version 6, a second round trip stable."""
import concurrent.futures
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
TMP = pathlib.Path(os.environ.setdefault("B116_TMP", tempfile.mkdtemp(prefix="b116s_", dir=os.environ.get("GX_WORKDIR"))))  # (the workers of the pool share it)
V6 = V.FIX / "v6"
LOT11 = V6 / "v6_lot11int_pc50"
FULL = V6 / "v6_gx110_fullbox"
JP, JS, JC, JN = V.JPLAY, V.JSAVED, V.JSUM, V.JOHTO_SIZE
NEW = S.johto_block()
X, Y = S.johto_block(1), S.johto_block(2)
NOISE = V.noise()
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}", flush=True)


def load(tag, data, rtc, debug=False, hooks=(), save=False):
    """CONTINUE of `data` (bytes) by this tree's ROM; returns (the cartridge RAM dump, hits, the game's status byte, the game) -- the game is
    closed unless `save`."""
    path = TMP / f"{tag}.sav"
    path.write_bytes(bytes(data))
    g = GX(f"b116s_{tag}", debug=debug, sav=path, rtc=rtc, feature="save-compat", video=False)
    g.encounters = False
    g.watch(*hooks)
    ok_ = g.continue_game()
    g.settle(stable=20)
    out = (V.dump(g), dict(g.hits), g.r8("wSaveFileStatus"), ok_)
    if save:
        ok_save = g.save_game()
        out += (V.dump(g), ok_save)
    g.close()
    return out


def load_debug(tag, data, rtc, hooks=()):
    """The DEBUG ROM (it has the test species and moves of 256+, but starts a new game and has no CONTINUE: the cartridge RAM it is given is
    read by TryLoadSaveFile, called as the main menu calls it) loads `data`, then SaveGameData writes it back, as START > SAUVER does after
    its prompts. Returns (the RAM after the load, status, hits, the RAM after the save, the game: open)."""
    path = TMP / f"{tag}.sav"
    path.write_bytes(bytes(data))
    g = GX(f"b116s_{tag}", debug=True, sav=path, rtc=rtc, feature="save-compat", video=False)
    g.encounters = False
    g.boot_debug()
    g.watch(*hooks)
    g.call("TryLoadSaveFile", max_frames=1800)
    status = g.r8("wSaveFileStatus")
    loaded = V.dump(g)
    hits = dict(g.hits)
    g.call("SaveGameData", max_frames=1800)
    g.tick(60)
    return loaded, status, hits, V.dump(g), g


def diffs(a, b, allow=()):
    return [o for o in range(len(a)) if a[o] != b[o] and o not in allow]


def with_johto(raw, play, saved, csum=None):
    r = bytearray(raw)
    S.set_johto(r, play=play, saved=saved, csum=csum)
    return r


def case_job(job):
    i, (name, play, saved, csum, want), base, rtc = job
    f = with_johto(base, play, saved, csum=csum)
    dump, hits, status, cont = load(f"B{i}", f, rtc, hooks=("LoadGXJohto",))[:4]
    d = dump
    res = []
    res.append((bool(cont and status == 2), f"B {name}: CONTINUE, not 'file destroyed'", status))
    res.append((S.johto(bytearray(d)) == want and S.johto(bytearray(d), "saved") == want and S.johto_sum(bytearray(d)) == S.checksum(want),
                f"B {name}: play = saved = the expected block, checksum right", (S.johto(bytearray(d))[:3].hex(), S.johto(bytearray(d), "saved")[:3].hex(), want[:3].hex())))
    other = [o for o in range(len(d)) if d[o] != f[o] and not (JP <= o < JC + 1)]
    res.append((not other, f"B {name}: nothing outside the Johto block changed", other[:6]))
    return res



def main():
    global ok
    # ---------------------------------------------------------------------------------------------------- A
    orig = bytearray((LOT11.with_suffix(".sav")).read_bytes())
    rtc = LOT11.with_suffix(".rtc")
    check("A: the lot11-int file is v6 with the PC list and no Johto block (zeros there)", S.version(orig) == 6 and not any(S.johto(orig)) and not any(S.johto(orig, "saved"))
          and S.johto_sum(orig) == 0 and V.list_ok(orig[V.PLAY:V.PLAY + V.PC_SIZE]))
    # Lot 15d: a v6 file is stamped v7 by the load (MigrateToV7, b15d_save_v7): these cases are about the Johto block, so their input is the v7 file
    # (the same bytes, the stamp and its keyed checksum): the load then changes nothing else, as it did for v6 before
    S.set_version(orig, 7)
    S.fix_main_sum(orig, keyed=True)
    want_pc = V.pc_list(orig[V.PLAY:V.PLAY + V.PC_SIZE])
    cell = None
    variants = {"zeros": orig, "ff": with_johto(orig, bytes([0xFF]) * JN, bytes([0xFF]) * JN, csum=0xFF),
                "noise": with_johto(orig, S.noise(JN, 7), S.noise(JN, 8), csum=0x33)}
    want_file = with_johto(orig, NEW, NEW)
    for name, data in variants.items():
        dump, hits, status, cont = load(f"A_{name}", data, rtc, hooks=("LoadGXJohto", "SaveGXJohto", "MigrateToV6", "FinishMigration"))
        check(f"A {name}: CONTINUE, the Johto block loader ran once and built the block, no migration", cont and status == 2 and hits["LoadGXJohto"] == 1
              and hits["SaveGXJohto"] == 1 and hits["MigrateToV6"] == 0 and hits["FinishMigration"] == 0, (status, hits))
        # (the tail of a file that was never written is $FF on many carts: the variant changes what is in the Johto area only)
        d = diffs(dump, want_file)
        check(f"A {name}: the file is the input plus the new block (format byte 1, zeros, both copies, the checksum), byte for byte", not d, d[:8])
        check(f"A {name}: the PC block and the main data are untouched (the load wrote nothing else)", dump[V.PLAY:V.PLAY + V.PC_SIZE] == bytes(orig[V.PLAY:V.PLAY + V.PC_SIZE])
              and dump[V.SAVED:V.SAVED + V.PC_SIZE] == bytes(orig[V.SAVED:V.SAVED + V.PC_SIZE]))

    # a second load of the file this build wrote: nothing is saved, nothing changes; then a real save
    f1 = bytes(want_file)
    dump, hits, status, cont, saved, saved_ok = load("A_again", f1, rtc, hooks=("LoadGXJohto", "SaveGXJohto"), save=True)
    check("A again: a second load takes the saved block and saves nothing (LoadGXJohto once, SaveGXJohto not)", cont and hits["LoadGXJohto"] == 1 and hits["SaveGXJohto"] == 0, hits)
    check("A again: the file is unchanged by the load", not diffs(dump, f1), diffs(dump, f1)[:8])
    check("A again: START > SAUVER: play = saved = a new block, checksum right, PC list as it was, v7, keyed checksum", saved_ok
          and S.johto(bytearray(saved)) == NEW and S.johto(bytearray(saved), "saved") == NEW and S.johto_sum(bytearray(saved)) == S.checksum(NEW)
          and V.pc_list(saved[V.SAVED:V.SAVED + V.PC_SIZE]) == want_pc and S.version(bytearray(saved)) == 7 and S.main_sum_kind(bytearray(saved)) == "keyed")

    # ---------------------------------------------------------------------------------------------------- B
    base = bytearray(want_file)
    bad_sum = S.checksum(X) ^ 0x5A
    JUNK, FF = S.noise(JN, 21), bytes([0xFF]) * JN
    ZERO = bytes(JN)
    CUT_SOUND = lambda k: bytes([0]) + Y[1:k] + X[k:]  # SaveGXJohto after k bytes: the format byte 0, the new bytes, the old after them
    cases = [
        # name, play, saved, saved checksum (None = right), expected play = saved
        ("both sound, different: a reset without saving brings the saved block back", Y, X, None, X),
        ("saved sound, play ill formed (zeros)", ZERO, X, None, X),
        ("saved sound, play $FF x 256", FF, X, None, X),
        ("saved: bad checksum (a cut at the last store, or bit rot), play sound -> the play copy", Y, X, bad_sum, Y),
        ("saved: format byte 0 (a cut inside the copy), play sound -> the play copy", Y, bytes([0]) + X[1:], None, Y),
        ("saved: noise, play sound", Y, JUNK, None, Y),
        ("saved: $FF x 256 (checksum $FF is RIGHT), play sound -> the play copy", Y, FF, None, Y),
        ("saved: all zeros (checksum $FF), play sound", Y, ZERO, None, Y),
        ("saved: a format byte of 2 (a build from the future), play sound", Y, bytes([2]) + X[1:], None, Y),
        ("both ill formed: zeros -> a new block", ZERO, ZERO, None, NEW),
        ("both ill formed: $FF x 256 with its right checksum -> a new block", FF, FF, None, NEW),
        ("both ill formed: noise -> a new block", JUNK, JUNK[::-1], 0x44, NEW),
        ("saved: bad checksum, play ill formed: a new block (only a well formed play copy is kept)", ZERO, X, bad_sum, NEW),
        ("cut between the format byte and the checksum: saved = the new block, the old checksum", Y, Y, S.checksum(X), Y),
    ] + [(f"cut inside the copy after {k} bytes (format 0, {k - 1} new bytes, the old after, the old checksum)", Y, CUT_SOUND(k), S.checksum(X), Y)
         for k in (1, 2, 17, 128, 255, 256)]


    workers = max(1, int(os.environ.get("GX_JOBS", "4")))
    ctx = multiprocessing.get_context("spawn")
    with concurrent.futures.ProcessPoolExecutor(max_workers=workers, mp_context=ctx) as pool:
        for lines in pool.map(case_job, [(i, c, bytes(base), rtc) for i, c in enumerate(cases)]):
            for good, text, detail in lines:
                check(text, good, detail)

    # ---------------------------------------------------------------------------------------------------- C
    f = with_johto(base, X, X)  # a game saved once: both copies X; then the player changes the block (play copy = Y) and saves
    path = TMP / "C.sav"
    path.write_bytes(bytes(f))
    g = GX("b116s_C", debug=False, sav=path, rtc=rtc, feature="save-compat", video=False)
    g.encounters = False
    assert g.continue_game()
    g.settle(stable=20)
    g.set_sram(1, A("sGXJohto"), Y)  # the script VM's writes (scenes, daily flags): the play copy only
    caps = {}
    for label in ("InvalidateGXJohtoSaved", "SaveGXPCItems", "SaveGXJohto", "SaveCurrentBoxData", "SavePartyAndDexData", "SaveGXExtData"):
        bank, addr = g.sym[label]
        g.pb.hook_register(bank, addr, lambda _, label=label: caps.setdefault(label, V.dump(g)), label)
    assert g.save_game()
    final = V.dump(g)
    g.close()
    check("C: every cut point was reached", set(caps) == {"InvalidateGXJohtoSaved", "SaveGXPCItems", "SaveGXJohto", "SaveCurrentBoxData", "SavePartyAndDexData", "SaveGXExtData"}, sorted(caps))
    check("C: the complete save wrote the new block in both copies", S.johto(bytearray(final)) == Y and S.johto(bytearray(final), "saved") == Y and S.johto_sum(bytearray(final)) == S.checksum(Y))
    check("C: at the entry of InvalidateGXJohtoSaved the saved copy is still the old block", S.johto(bytearray(caps["InvalidateGXJohtoSaved"]), "saved") == X)
    for key in ("SaveGXPCItems", "SaveGXJohto"):
        check(f"C: at the entry of {key} the saved copy's format byte is 0 (ill formed: the whole of SaveGXPCItems is inside the window, review M2) and the play copy is the new block",
              S.johto(bytearray(caps[key]), "saved")[0] == 0 and S.johto(bytearray(caps[key])) == Y)
    for key, want in (("InvalidateGXJohtoSaved", X), ("SaveGXPCItems", Y), ("SaveGXJohto", Y), ("SaveCurrentBoxData", Y), ("SavePartyAndDexData", Y), ("SaveGXExtData", Y)):
        dump, hits, status, cont = load(f"C_{key}", caps[key], rtc)[:4]
        check(f"C {key}: the file frozen there loads (CONTINUE, status 2) with the {'old' if want is X else 'new'} Johto block in both copies",
              cont and status == 2 and S.johto(bytearray(dump)) == want and S.johto(bytearray(dump), "saved") == want, (status, S.johto(bytearray(dump))[:3].hex()))

    # ---------------------------------------------------------------------------------------------------- D
    fut = bytearray(base)
    S.set_version(fut, 8)
    S.fix_main_sum(fut, keyed=True)
    for label, data in (("a version 8 file, keyed checksum right", fut),):
        path = TMP / "D.sav"
        path.write_bytes(bytes(data))
        g = GX("b116s_D", debug=False, sav=path, rtc=rtc, feature="save-compat", video=False)
        g.encounters = False
        g.tick(500)
        for _ in range(40):
            if g.on_screen("truite") or g.on_screen("NOUVELLE"):
                break
            g.press("a", after=40)
        g.tick(30)
        status, cont = g.r8("wSaveFileStatus"), g.on_screen("CONTINUE")
        after = V.dump(g)
        g.close()
        check(f"D: {label}: refused like a damaged file (status 1), no CONTINUE, the cartridge RAM untouched", status == 1 and not cont and not diffs(after, data, NOISE),
              (status, cont, diffs(after, data, NOISE)[:6]))

    # ---------------------------------------------------------------------------------------------------- E (older files)
    bad = []
    for name, sav, _ in V.fixtures():
        raw = bytearray(sav.read_bytes())
        ver = S.version(raw)
        lo, hi = S.fpos(1, A("sGXDexOwnedExt")), S.fpos(1, A("sGXDexSeenExt")) + 12
        play, saved = bytes(raw[lo:hi]), bytes(raw[lo + 0x80:hi + 0x80])
        if ver >= 3 and (any(play) or any(saved)):
            bad.append((name, ver))
        # (a v2 file has no block: the load makes one, all zero; a file older than v3 is not looked at)
    check("E: the Pokedex flags 201-296 are zero in both copies of the GX block of every fixture of v3 to v5 (so the v6 step writes nothing for them; "
          "b111_v6_migration proves the loaded files equal the model byte for byte)", not bad, bad)

    # ---------------------------------------------------------------------------------------------------- F
    full = bytearray(FULL.with_suffix(".sav").read_bytes())
    frtc = FULL.with_suffix(".rtc")
    check("F: the fixture has 267 Pokemon in the places a save holds them (party 6, current box 20, 12 boxes of 20, Day Care slot 2)",
          len(S.structs(full)) >= 267, len(S.structs(full)))
    test_species = [s for s in S.structs(full) if s[2][26] == 1]
    big_moves = [s for s in S.structs(full) if s[2][25] >> 4]
    check("F: it holds species of 256+ (byte 26 = 1) and moves of 256+ (bits 4-7 of byte 25)", len(test_species) > 40 and len(big_moves) > 40, (len(test_species), len(big_moves)))
    dump, status, hits, saved, g = load_debug("F", full, frtc, hooks=("LoadGXJohto",))
    # (what the game holds after the load: our party through the species words, from the structs, before the save)
    party_words = [g.mem(g.addr("wPartyMons") + i * 44) | g.mem(g.addr("wPartyMons") + i * 44 + 26) << 8 for i in range(6)]
    g.close()
    check("F: the debug ROM loads the full file (TryLoadSaveFile, status 2), the block loader ran", status == 2 and hits["LoadGXJohto"] == 1, (status, hits))
    check("F: the party holds test species of 256+ after the load (the species words)", any(w >= 0x100 for w in party_words), [hex(w) for w in party_words])
    check("F: SaveGameData (called directly) rewrote the file: version 7 after it", S.version(bytearray(saved)) == 7)
    # a party is refreshed by the load (types and stats from the base data); every other byte of every struct must be as it was
    party = S.fpos(1, A("sPartyData")) + A("wPartyMons") - A("wPartyDataStart")
    refresh = set()
    for i in range(6):
        refresh |= {party + i * 44 + k for k in [5, 6] + list(range(34, 44))}
    d = diffs(saved, bytes(full), NOISE | refresh | {S.fpos(1, A("sMainDataCheckSum")), V.main_off(A("wStatusFlags5")), V.main_off(A("wGXSaveVersion"))})  # (the version byte: v6 file, v7 after the load)
    check("F: after the save every byte of the file is as it was (except the refreshed types and stats of the party, the clock and the main checksum)", not d, d[:10])
    before = {(loc, i): bytes(b) for loc, i, b in S.structs(full)}
    after = {(loc, i): bytes(b) for loc, i, b in S.structs(bytearray(saved))}
    bad = [k for k in before if k[0] != "party" and before[k] != after.get(k)]
    check("F: every Pokemon of the 12 boxes, the current box and Day Care slot 2 is byte for byte as it was (240 + 20 + 1)", not bad and len(before) == len(after), bad[:5])
    bad = [k for k in before if k[0] == "party" and (before[k][:5] != after[k][:5] or before[k][7:34] != after[k][7:34])]
    check("F: the party's species, moves, byte 25 and byte 26 are as they were", not bad, bad[:5])
    sv = bytearray(saved)
    chk = bytearray(saved)
    S.recalc_box_checksums(chk)
    check("F: the box checksums are right after the save, version 6, keyed main checksum, the PC block and the Johto block sealed",
          bytes(chk) == bytes(saved) and S.version(sv) == 7 and S.main_sum_kind(sv) == "keyed" and V.list_ok(sv[V.SAVED:V.SAVED + V.PC_SIZE])
          and S.johto_sum(sv) == S.checksum(S.johto(sv, "saved")))
    lo, hi = S.fpos(1, A("sGXDexOwnedExt")), S.fpos(1, A("sGXDexSeenExt")) + 12
    check("F: the Pokedex flags 201-296 survived the load and the save in both copies, the GX block checksum right",
          saved[lo:hi] == bytes(full[lo:hi]) and saved[lo + 0x80:hi + 0x80] == bytes(full[lo:hi]) and S.ext_sum_ok(sv) and any(saved[lo:hi]),
          (saved[lo:lo + 4].hex(), full[lo:lo + 4].hex()))
    dump2, status2, _, saved2, g2 = load_debug("F2", saved, frtc)
    g2.close()
    d = diffs(saved2, saved, NOISE | {S.fpos(1, A("sMainDataCheckSum")), V.main_off(A("wStatusFlags5"))} | refresh)
    check("F: a second round trip (load, save) leaves the file as it was", status2 == 2 and not d, (status2, d[:10]))

    # ---------------------------------------------------------------------------------------------------- G
    v5 = V.FIX / "v5_gx100_base"
    raw5 = bytearray(v5.with_suffix(".sav").read_bytes())
    S.set_johto(raw5, play=X, saved=X)  # a sound block X in both copies: the old game's, in the tail that 10.0 never touches
    check("G: the fixture is a v5 file with a sound block X in the tail", S.version(raw5) == 5 and S.johto(raw5) == X and S.johto(raw5, "saved") == X)
    dump, hits, status, cont = load("G_stale", raw5, v5.with_suffix(".rtc"), hooks=("MigrateToV6", "LoadGXJohto"))
    d = bytearray(dump)
    check("G: the v5 file migrates (v7: v6 by MigrateToV6, then the stamp; CONTINUE, MigrateToV6 and LoadGXJohto each once)", S.version(d) == 7 and cont and hits["MigrateToV6"] == 1 and hits["LoadGXJohto"] == 1, (S.version(d), cont, hits))
    check("G: the stale block X is not adopted: play = saved = a new block, checksum right", S.johto(d) == NEW and S.johto(d, "saved") == NEW and S.johto_sum(d) == S.checksum(NEW),
          (S.johto(d)[:4].hex(), S.johto(d, "saved")[:4].hex()))

    shutil.rmtree(TMP, ignore_errors=True)
    print("ALL OK" if ok else "FAILURES")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
