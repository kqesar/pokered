"""11.4 (e): the Pokédex flags of a 16-bit number (home/dex_flags.asm, docs/species16.md "11.4 (e)"), on the DEBUG ROM (the second range of
flags starts at number 196 there, DEX_WRAM_FLAGS = 195, so a test species lives in SRAM) and on the RELEASE ROM (the real boundary, 200):

  DexFlagAction   for every number 0 to NUM_DEX_FLAGS + 2 and both arrays: SET changes exactly bit n-1 of the WRAM array (n <= DEX_WRAM_FLAGS)
                  or bit n-DEX_WRAM_FLAGS-1 of the SRAM array (the GX block, bank 1) and nothing else, TEST reads it (c), RESET clears it;
                  the other array and every other byte keep their value; a number outside 1..NUM_DEX_FLAGS is no flag (nothing written,
                  a test finds 0); b, de and hl are kept (DexFlagActionNum too, which reads wPokedexNum / wPokedexNumHi)
  counts          CountDexFlags over random patterns (both ranges) = the popcount computed here; CountDexOwnedSat caps at 255
  printing        PrintDexNum (3 digits, leading zeros, numbers of 256 and above) and PrintDexCount (right-aligned)
  the dex arrays  an old file's flags (the Kanto ones) keep their place: bit n-1 of wPokedexOwned for n <= 193 on both ROMs
"""
import os
import random
import sys
import pathlib

os.environ["GX_HI_GUARD"] = "0"  # unit calls that set the high bytes by hand
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


FLAG_RESET, FLAG_SET, FLAG_TEST = 0, 1, 2


def run(debug):
    tag = "debug" if debug else "release"
    gx = GX(f"b114e_dex_flags_{tag}", debug=debug)
    if debug:
        gx.boot_debug()
    else:
        gx.boot_main_menu()
    C = gx.const
    WF, EXT, NF = C("DEX_WRAM_FLAGS"), C("DEX_EXT_FLAGS"), C("NUM_DEX_FLAGS")
    EXT_BYTES = C("DEX_EXT_BYTES")
    check(f"[{tag}] the first range ends at 200 (Lot 13a: the debug ROM too, the Johto species straddle it), 96 flags in the second, NUM_DEX_FLAGS = WF + 96",
          WF == 200 and EXT == 96 and NF == WF + 96 and EXT_BYTES == 12, (WF, EXT, NF))
    check(f"[{tag}] the Pokédex has no more entries than flags", C("NUM_DEX_SLOTS") <= NF)
    owned, seen = gx.addr("wPokedexOwned"), gx.addr("wPokedexSeen")
    arrays = {"owned": owned, "seen": seen}
    bank_o, sram_o = gx.sym["sGXDexOwnedExt"]
    bank_s, sram_s = gx.sym["sGXDexSeenExt"]
    ext_addr = {"owned": sram_o, "seen": sram_s}
    check(f"[{tag}] the SRAM arrays are 12 bytes each in the GX block of bank 1 ($b56b / $b577)",
          bank_o == bank_s == 1 and sram_o == 0xB56B and sram_s == 0xB577 and gx.sym["sGXExtReserved"][1] == 0xB583,
          (bank_o, hex(sram_o), hex(sram_s), hex(gx.sym["sGXExtReserved"][1])))
    check(f"[{tag}] the WRAM arrays are 25 bytes at $d2f7 / $d310 (the v5 layout)", owned == 0xD2F7 and seen == 0xD310)

    def snap():
        return (bytes(gx.mem(owned + i) for i in range(50)), gx.sram(1, sram_o, 24))

    def clear():
        for i in range(50):
            gx.set_mem(owned + i, 0)
        gx.set_sram(1, sram_o, bytes(24))

    def expected_bit(n, which):
        """(kind, byte offset, mask) of the flag of number n, or None."""
        if 1 <= n <= WF:
            return ("w", (0 if which == "owned" else 25) + (n - 1) // 8, 1 << ((n - 1) % 8))
        if WF < n <= NF:
            k = n - WF - 1
            return ("s", (0 if which == "owned" else 12) + k // 8, 1 << (k % 8))
        return None

    def apply(base, exp):
        w, s = bytearray(base[0]), bytearray(base[1])
        if exp:
            kind, off, mask = exp
            (w if kind == "w" else s)[off] |= mask
        return bytes(w), bytes(s)

    bad = []
    for n in list(range(0, NF + 3)) + [0x100, 0x101, 0x1FF, 0xFFFF]:
        for which in ("owned", "seen"):
            exp = expected_bit(n, which)
            clear()
            before = snap()
            regs = {"B": FLAG_SET, "D": n >> 8, "E": n & 0xFF, "HL": arrays[which], "C": 0x55}
            r = gx.call("DexFlagAction", regs=regs, max_frames=600)
            after = snap()
            if after != apply(before, exp):
                bad.append((n, which, "SET wrote something else"))
            if (r["B"], r["D"], r["E"], r["HL"]) != (FLAG_SET, n >> 8, n & 0xFF, arrays[which]):
                bad.append((n, which, "SET did not keep b, de, hl", r))
            regs["B"] = FLAG_TEST
            r = gx.call("DexFlagAction", regs=regs, max_frames=600)
            if (r["C"] != 0) != bool(exp):
                bad.append((n, which, "TEST", r["C"]))
            if snap() != after or (r["B"], r["D"], r["E"], r["HL"]) != (FLAG_TEST, n >> 8, n & 0xFF, arrays[which]):
                bad.append((n, which, "TEST changed something or lost a register"))
            regs["B"] = FLAG_RESET
            gx.call("DexFlagAction", regs=regs, max_frames=600)
            if snap() != before:
                bad.append((n, which, "RESET did not restore the state"))
    check(f"[{tag}] DexFlagAction: set, test, reset of every number 0..{NF + 2} (and $100, $101, $1FF, $FFFF) on both arrays, bit for bit", not bad, bad[:5])

    # the Num variant reads wPokedexNum / Hi, keeps de
    bad = []
    for n in (1, 2, 193, WF, WF + 1, NF, NF + 1):
        for which in ("owned", "seen"):
            exp = expected_bit(n, which)
            clear()
            gx.w8("wPokedexNum", n & 0xFF)
            gx.w8("wPokedexNumHi", n >> 8)
            regs = {"B": FLAG_SET, "D": 0x12, "E": 0x34, "HL": arrays[which]}
            r = gx.call("DexFlagActionNum", regs=regs, max_frames=600)
            if snap() != apply((bytes(50), bytes(24)), exp):
                bad.append((n, which, "SET"))
            if (r["D"], r["E"], r["HL"], r["B"]) != (0x12, 0x34, arrays[which], FLAG_SET):
                bad.append((n, which, "registers", r))
            if (gx.r8("wPokedexNum"), gx.r8("wPokedexNumHi")) != (n & 0xFF, n >> 8):
                bad.append((n, which, "the pair was changed"))
            regs["B"] = FLAG_TEST
            r = gx.call("DexFlagActionNum", regs=regs, max_frames=600)
            if (r["C"] != 0) != bool(exp):
                bad.append((n, which, "TEST", r["C"]))
    gx.w8("wPokedexNumHi", 0)
    check(f"[{tag}] DexFlagActionNum reads the pair, keeps it and de", not bad, bad[:5])

    # the flags of the two arrays are independent and a Kanto flag is where it always was
    clear()
    gx.call("DexFlagAction", regs={"B": FLAG_SET, "D": 0, "E": 25, "HL": owned})
    check(f"[{tag}] number 25 (PIKACHU's) is bit 0 of byte 3 of wPokedexOwned, as in every earlier version", gx.r8("wPokedexOwned", 3) == 1 and gx.r8("wPokedexSeen", 3) == 0)
    clear()

    # ---- counts
    rng = random.Random(0x114E)
    bad = []
    for trial in range(12):
        clear()
        wbuf, sbuf = bytearray(50), bytearray(24)
        want = {"owned": 0, "seen": 0}
        p = (trial + 1) / 13
        for n in range(1, NF + 1):
            for which in ("owned", "seen"):
                if rng.random() < p:
                    kind, off, mask = expected_bit(n, which)
                    (wbuf if kind == "w" else sbuf)[off] |= mask
                    want[which] += 1
        for i in range(50):
            gx.set_mem(owned + i, wbuf[i])
        gx.set_sram(1, sram_o, bytes(sbuf))
        n_o, n_s = want["owned"], want["seen"]
        for which, want in (("owned", n_o), ("seen", n_s)):
            r = gx.call("CountDexFlags", regs={"HL": arrays[which]}, max_frames=600)
            got = r["D"] << 8 | r["E"]
            if got != want:
                bad.append((trial, which, got, want))
        r = gx.call("CountDexOwnedSat", max_frames=600)
        if r["A"] != min(n_o, 255):
            bad.append((trial, "sat", r["A"], n_o))
    check(f"[{tag}] CountDexFlags = the popcount of both ranges (12 random patterns, owned and seen), CountDexOwnedSat = min(count, 255)", not bad, bad[:5])
    # all set: NF flags, the saturated count is 255 once there are more than 255 (a 296-flag game)
    for i in range(25):
        gx.set_mem(owned + i, 0xFF if i < WF // 8 else (1 << (WF % 8)) - 1)
    gx.set_sram(1, sram_o, bytes([0xFF] * 12))
    r = gx.call("CountDexFlags", regs={"HL": owned}, max_frames=600)
    check(f"[{tag}] every flag set: CountDexFlags = {NF} ({r['D'] << 8 | r['E']})", (r["D"] << 8 | r["E"]) == NF)
    r = gx.call("CountDexOwnedSat", max_frames=600)
    check(f"[{tag}] every flag set: CountDexOwnedSat = 255", r["A"] == 255, r["A"])
    clear()

    # ---- printing: PrintDexNum (leading zeros), PrintDexCount (right-aligned)
    tm = gx.addr("wTileMap")
    for n in (0, 5, 99, 194, 255, 256, 257, 296, 300, 999):
        gx.w8("wPokedexNum", n & 0xFF)
        gx.w8("wPokedexNumHi", n >> 8)
        gx.call("PrintDexNum", regs={"HL": tm + 20 * 3 + 4})
        t = gx.screen_text(4, 3, 3)
        check(f"[{tag}] PrintDexNum({n}) = {n:03d}", t == f"{n:03d}", t)
    gx.w8("wPokedexNumHi", 0)
    for n in (0, 7, 193, 255, 256, 296):
        gx.call("PrintDexCount", regs={"HL": tm + 20 * 5 + 4, "D": n >> 8, "E": n & 0xFF})
        t = gx.screen_text(4, 5, 3).replace("?", " ")  # (the blank tile is not in the harness' charmap)
        check(f"[{tag}] PrintDexCount({n}) = {n:>3}", t == f"{n:>3}", t)
    gx.close()


run(True)
run(False)
print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
