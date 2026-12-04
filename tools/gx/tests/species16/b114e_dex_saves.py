"""11.4 (e): the Pokédex flags 201-296 in the saves (docs/save-v6-plan.md "GX extension block"), on the RELEASE ROM of this build.

  old files   every save fixture of save-compat/ (v2, v3, v4, v5) and a v6 file written by the build before this sub-step (lot11-int, GX_BASE_DIR):
              CONTINUE keeps the dex exactly as the file holds it (the 50 flag bytes of WRAM = the file's Main Data), the second range reads empty
              (the 24 bytes of the GX block are 0 in the play copy), and the counts of the CONTINUE screen and CountDexFlags are the popcount of the file's bytes
  new flags   flags of the second range (201, 250, 296) set in the play copy then START > SAUVER: the saved copy holds them (and its checksum is right);
              after a power cycle they are back (the saved copy is loaded into the play copy); flags set afterwards and not saved are gone after
              another cycle (a reset without saving brings the last saved state back), and the Kanto flags are untouched all along
  the screen  the CONTINUE screen counts both ranges ("#DEX owned/seen")
  new game    ClearGXExtPlay empties the second range of the play copy and leaves the saved copy
Skipped (exit 0) for the v6 part when the base build is missing.  usage: b114e_dex_saves.py"""
import os
import pathlib
import shutil
import sys
import tempfile

os.environ["GX_HI_GUARD"] = "0"
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[2]))
sys.path.insert(0, str(HERE.parents[1] / "save-compat"))
from harness import GX
import save_tools as S

BASE = pathlib.Path(os.environ.get("GX_BASE_DIR", "/var/tmp/gx/114e/base"))
FIX = HERE.parents[1] / "save-compat/fixtures"
TMP = pathlib.Path(tempfile.mkdtemp(prefix="b114e_saves_", dir=os.environ.get("GX_WORKDIR")))
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}{': ' + str(detail) if detail and not cond else ''}")


def popcount(b):
    return sum(bin(x).count("1") for x in b)


def file_dex(path):
    """The 50 flag bytes of a .sav's Main Data (SRAM bank 1 $a5a3), read from the file."""
    raw = pathlib.Path(path).read_bytes()
    o = S.fpos(1, 0xA5A3)
    return raw[o:o + 50]


def continue_screen(g):
    """Title, CONTINUE chosen: the text of its info box (the counts) before the game is loaded (continue_game then confirms it)."""
    for _ in range(40):
        if g.on_screen("CONTINUE"):
            break
        g.press("a", after=40)
    g.press("a", after=4)  # CONTINUE chosen: the info box (the save's counts) waits for the confirmation
    g.tick(90)
    owned = g.screen_text(12, 13, 3).replace("?", " ").strip()
    seen = g.screen_text(16, 13, 3).replace("?", " ").strip()
    return owned, seen


def load(sav, rtc, rom_dir=None, name="b114e_saves"):
    g = GX(name, debug=False, rom_dir=rom_dir, sav=sav, rtc=rtc, feature="species16", video=False, workdir=TMP / name)
    g.encounters = False
    return g


def wram_dex(g):
    return bytes(g.mem(g.addr("wPokedexOwned") + i) for i in range(50))


def ext(g, saved=False):
    bank, a = g.sym["sGXDexOwnedExt"]
    if saved:
        a += g.sym["sGXExtSaved"][1] - g.sym["sGXExtPlay"][1]
    return g.sram(bank, a, 24)


def old_file(sav, rtc, label, rom_dir=None, check_screen=True):
    want = file_dex(sav)
    g = load(sav, rtc, rom_dir, f"b114e_old_{label}")
    if check_screen:
        o, s = continue_screen(g)
        check(f"{label}: the CONTINUE screen counts {popcount(want[:25])} owned / {popcount(want[25:])} seen (the file's flags)",
              (o, s) == (str(popcount(want[:25])), str(popcount(want[25:]))), (o, s))
    check(f"{label}: CONTINUE", g.continue_game())
    g.settle(stable=20)
    check(f"{label}: the dex is the file's, byte for byte (50 flag bytes)", wram_dex(g) == want, (wram_dex(g).hex(), want.hex()))
    check(f"{label}: the second range reads empty (play copy and saved copy)", ext(g) == bytes(24) and ext(g, saved=True) == bytes(24), (ext(g).hex(), ext(g, True).hex()))
    r = g.call("CountDexFlags", regs={"HL": g.addr("wPokedexOwned")}, max_frames=900)
    r2 = g.call("CountDexFlags", regs={"HL": g.addr("wPokedexSeen")}, max_frames=900)
    check(f"{label}: CountDexFlags = the popcount of the file's bytes", (r["D"] << 8 | r["E"], r2["D"] << 8 | r2["E"]) == (popcount(want[:25]), popcount(want[25:])))
    return g


# ---------------------------------------------------------------- the old files
names = ["v2_205ed4d4", "v2_ee879cef", "v3_14480da6", "v3_gx68", "v4_gx70", "v4_gx80", "v5_gx100_base", "v5_gx100_pc50", "v5_gx90_machines"]
last = None
for n in names:
    sav, rtc = FIX / f"{n}.sav", FIX / f"{n}.rtc"
    if not sav.exists():
        continue
    g = old_file(sav, rtc if rtc.exists() else None, n)
    if n == "v5_gx100_base":
        last = g
    else:
        g.close()

# ---------------------------------------------------------------- a v6 file of the build before this one
if (BASE / "pokered.gbc").exists():
    g0 = load(FIX / "v5_gx100_base.sav", FIX / "v5_gx100_base.rtc", BASE, "b114e_v6make")
    assert g0.continue_game()
    g0.settle(stable=20)
    assert g0.save_game()
    v6 = TMP / "v6_from_base.sav"
    g0.stop_save(v6, TMP / "v6_from_base.rtc")
    g0.close()
    # a seen / owned pattern in the v6 file: the Pokémon of the fixture plus whatever the party added (the file's bytes are the reference)
    g = old_file(v6, TMP / "v6_from_base.rtc", "v6 (written by lot11-int)")
    g.close()
else:
    print("SKIP the v6 file: no base build at", BASE)

# ---------------------------------------------------------------- the second range through a save and a power cycle
g = last
C = g.const
check("this build is the release (the first range ends at 200)", C("DEX_WRAM_FLAGS") == 200)
kanto_before = wram_dex(g)
for n in (201, 250, 296):
    g.set_dex_flag("owned", n)
g.set_dex_flag("seen", 201)
g.set_dex_flag("seen", 296)
want_owned, want_seen = {201, 250, 296}, {201, 296}
check("the flags are in the play copy only so far (the saved copy is still empty)", ext(g, saved=True) == bytes(24))
check("CountDexFlags counts them", (lambda r: r["D"] << 8 | r["E"])(g.call("CountDexFlags", regs={"HL": g.addr("wPokedexOwned")}, max_frames=900))
      == popcount(kanto_before[:25]) + 3)
check("SAVE", g.save_game())
saved = ext(g, saved=True)
exp_o, exp_s = bytearray(12), bytearray(12)
for n in want_owned:
    exp_o[(n - 201) // 8] |= 1 << ((n - 201) % 8)
for n in want_seen:
    exp_s[(n - 201) // 8] |= 1 << ((n - 201) % 8)
check("the saved copy's arrays are exactly those bits", saved == bytes(exp_o) + bytes(exp_s), (saved.hex(), (bytes(exp_o) + bytes(exp_s)).hex()))
bank, a = g.sym["sGXExtSaved"]
blk = g.sram(bank, a, 128)
check("the saved block's checksum is right (complement of the sum)", g.sram(bank, g.sym["sGXExtChecksum"][1], 1)[0] == (~sum(blk)) & 0xFF)
g.set_dex_flag("seen", 260)  # not saved
# the Cable Club's partial save after a trade (SavePartyAndDexData + SaveGXDexExt): the second range reaches the saved copy and the checksum stays right
g.set_dex_flag("owned", 280)
day_before = g.sram(bank, a, 59)
g.call("SaveGXDexExt", max_frames=900)
check("SaveGXDexExt: the saved copy holds the flags of the play copy (260 and 280 included)", ext(g, saved=True) == ext(g) and g.dex_flag("owned", 280) == 1, (ext(g, True).hex(), ext(g).hex()))
blk = g.sram(bank, a, 128)
check("... and the saved block's checksum is right again", g.sram(bank, g.sym["sGXExtChecksum"][1], 1)[0] == (~sum(blk)) & 0xFF)
check("... the Day Care slot 2 bytes of the saved copy did not move", g.sram(bank, a, 59) == day_before)
g.set_dex_flag("seen", 261)  # not saved
want_owned.add(280)
exp_o[(280 - 201) // 8] |= 1 << ((280 - 201) % 8)
want_seen.update({260})
exp_s[(260 - 201) // 8] |= 1 << ((260 - 201) % 8)
ram = TMP / "cycle.sav"
rtc = TMP / "cycle.rtc"
g.stop_save(ram, rtc)
g.close()
g = load(ram, rtc, None, "b114e_cycle")
o, s = continue_screen(g)
check("the CONTINUE screen of the saved file counts the second range (owned +4, seen +3)",
      (o, s) == (str(popcount(kanto_before[:25]) + 4), str(popcount(kanto_before[25:]) + 3)), (o, s, popcount(kanto_before[:25]) + 4))
check("CONTINUE after the cycle", g.continue_game())
g.settle(stable=20)
check("the saved flags are back", all(g.dex_flag("owned", n) for n in want_owned) and all(g.dex_flag("seen", n) for n in want_seen))
check("the flag set after the partial save is gone (a reset without saving brings the last saved state), the partial save's stay", g.dex_flag("seen", 261) == 0
      and g.dex_flag("seen", 260) == 1 and g.dex_flag("owned", 280) == 1)
check("the Kanto flags are untouched", wram_dex(g) == kanto_before, (wram_dex(g).hex(), kanto_before.hex()))

# new game: ClearGXExtPlay empties the play copy only
saved_now = ext(g, saved=True)
g.call("ClearGXExtPlay", max_frames=900)
check("ClearGXExtPlay: the second range of the play copy is empty, the saved copy still holds the flags", ext(g) == bytes(24) and ext(g, saved=True) == saved_now != bytes(24))
g.close()
print("ALL OK" if ok else "SOME FAILED")
shutil.rmtree(TMP, ignore_errors=True)
sys.exit(0 if ok else 1)
