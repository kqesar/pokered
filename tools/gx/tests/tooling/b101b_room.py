"""10.1b: room for the Johto trials (docs/johto-engine-plan.md §5.1 "10.1b as built").

  W5  layout   `wGXScriptState` is 24 bytes or more, lies in the transient `WRAM` section, overlaps no saved range (Main
               Data, Party Data, Sprite State Data, Current Box Data, the player name the save copies), and every
               layout that code relies on is intact: the 6-byte preamble of the link block puts `wPlayerName` at
               `wSerialPlayerDataBlock + 6`, the list `PrizeMenu` copies keeps its `$ff` byte after `wPrize3`, the
               9-row loop of `color/color.asm` still reads zeroes after `wStatusScreenHPBarColor`, the sections stay
               contiguous, and the link block still ends on the saved version byte (`cable_club.asm` asserts it too)
  W3  layout   `wCurRegion` is in Main Data, between `wDailyFlagsDay` and `wPlayTimeHours` (the byte was a `ds 1`
               before: no saved byte moved), and Main Data has the size it had at 9.0
  W3  values   the byte is 0 in the raw file of every save fixture (v2, v3, v4, v5 era) and 0 once the release ROM has
               loaded it (CONTINUE); a New Game writes 0 (set to 7 at the main menu, PrepareOakSpeech zeroes it)
  P1           the 10 dead HOME labels are gone from both builds, ROM0 has at least 390 bytes of room (the b72 floor
               is 300), the label report does not list them and the stale-allowlist warning is silent"""
import contextlib
import io
import os
import pathlib
import re
import shutil
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO, _parse_sym
import bank_space
import johto_budget as jb
import save_tools as S
import unreferenced_labels as ul

FIXTURES = pathlib.Path(__file__).resolve().parents[1] / "save-compat" / "fixtures"
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


def read_sym(path):
    out = {}
    for line in open(path):
        m = re.match(r"([0-9a-f]+):([0-9a-f]+) (\S+)$", line)
        if m:
            out.setdefault(m[3], int(m[2], 16))
    return out


# ---------------------------------------------------------------- W5 layout
sym = read_sym(REPO / "pokered.sym")
regions = jb.parse_ram_map(REPO / "pokered.map")
secs = {n: (s, e) for s, e, n in regions[("WRAM0", 0)]["sections"]}
a, b = sym["wGXScriptState"], sym["wGXScriptStateEnd"]
check("W5: wGXScriptState has 24 bytes or more", b - a >= 24, f"{b - a} bytes at ${a:04x}")
s, e = secs["WRAM"]
check("W5: the block is inside the transient WRAM section", s <= a and b - 1 <= e, f"section ${s:04x}-${e:04x}")
saved = {n: secs[n] for n in ("Main Data", "Party Data", "Sprite State Data", "Current Box Data")}
saved["wPlayerName"] = (sym["wPlayerName"], sym["wPlayerName"] + 10)
check("W5: the block overlaps no saved range",
      all(b <= lo or a > hi for lo, hi in saved.values()), {k: f"${v[0]:04x}-${v[1]:04x}" for k, v in saved.items()})
src = (REPO / "ram/sram.asm").read_text()
check("W5: no saved SRAM region is sized from the block or from a label of the WRAM section",
      "wGXScriptState" not in src and "wPlayerName" not in src, "ram/sram.asm")
check("W5: link block: the preamble is 6 bytes, wPlayerName follows",
      sym["wPlayerName"] == sym["wSerialPlayerDataBlock"] + 6, f"${sym['wSerialPlayerDataBlock']:04x} + 6")
check("W5: the block is before the link block (all addresses from the link block on are unmoved)",
      b <= sym["wSerialPlayerDataBlock"], f"${b:04x} <= ${sym['wSerialPlayerDataBlock']:04x}")
check("W5: the WRAM and Party Data sections are contiguous (the link block spans both)",
      secs["WRAM"][1] + 1 == secs["Party Data"][0], (secs["WRAM"], secs["Party Data"]))
check("W5: PrizeMenu: wPrize1-3 then one byte for the $ff, before the union that follows",
      sym["wPrize3"] == sym["wPrize1"] + 2 and sym["wSerialRandomNumberListBlock"] == sym["wPrize3"] + 2,
      (sym["wPrize1"], sym["wPrize3"], sym["wSerialRandomNumberListBlock"]))
check("W5: color.asm 9-row loop: wPartyMenuHPBarColors (6), wStatusScreenHPBarColor, then 2 pad bytes",
      sym["wStatusScreenHPBarColor"] == sym["wPartyMenuHPBarColors"] + 6
      and sym["wPartyMenuHPBarColorsPad"] == sym["wStatusScreenHPBarColor"] + 1
      and sym["wCopyingSGBTileData"] == sym["wPartyMenuHPBarColorsPad"] + 2, "")
check("W5: the serial link block still ends on wGXSaveVersion",
      sym["wSerialEnemyDataBlock"] + 0x1A8 - 1 == sym["wGXSaveVersion"], "")

# ---------------------------------------------------------------- W3 layout
ms, me = secs["Main Data"]
r = sym["wCurRegion"]
check("W3: wCurRegion is in Main Data", ms <= r <= me, f"${r:04x}")
check("W3: it sits where the reserved byte was: after wDailyFlagsDay, before wPlayTimeHours",
      r == sym["wDailyFlagsDay"] + 1 and sym["wPlayTimeHours"] == r + 1, "")
check("W3: Main Data still has the size it had at 9.0 (1,941 bytes, wMainDataStart to wMainDataEnd)",
      sym["wMainDataEnd"] - sym["wMainDataStart"] == 0x795, hex(sym["wMainDataEnd"] - sym["wMainDataStart"]))

# ---------------------------------------------------------------- W3 values
off = sym["wCurRegion"] - sym["wMainDataStart"]
sav_main = S.A("sMainData")
fixtures = sorted(FIXTURES.glob("*.sav"))
check("W3: the save-compat fixtures are there", len(fixtures) >= 7, [f.name for f in fixtures])
for f in fixtures:
    raw = f.read_bytes()[S.fpos(1, sav_main + off)]
    check(f"W3: {f.name}: the byte is 0 in the file", raw == 0, raw)

tmp = pathlib.Path(tempfile.mkdtemp(prefix="b101b_", dir=os.environ.get("GX_WORKDIR")))
for f in fixtures:
    rtc = f.with_suffix(".rtc")
    gx = GX(f"b101b_{f.stem}", debug=False, sav=f, rtc=rtc if rtc.exists() else None, feature="tooling")
    gx.encounters = False
    check(f"W3: {f.name}: CONTINUE reaches the overworld", gx.continue_game())
    check(f"W3: {f.name}: wCurRegion = 0 after the load", gx.r8("wCurRegion") == 0, gx.r8("wCurRegion"))
    if f.stem == "v4_gx80":     # a v5 file written by the load (the migration saves at once): same again
        gx.stop_save(tmp / "v5.sav", tmp / "v5.rtc")
        gx.close()
        gx = GX("b101b_v5", debug=False, sav=tmp / "v5.sav", rtc=tmp / "v5.rtc", feature="tooling")
        gx.encounters = False
        check("W3: v5 file: CONTINUE reaches the overworld", gx.continue_game())
        check("W3: v5 file: wCurRegion = 0 after the load", gx.r8("wCurRegion") == 0, gx.r8("wCurRegion"))
    gx.close()

MENU, YESNO = "HandleMenuInput", "DisplayTwoOptionMenu"
gx = GX("b101b_new_game", debug=False, feature="tooling")
gx.encounters = False
gx.watch(MENU, YESNO, "ChoosePlayerName", "ChooseRivalName", "ChooseGameSettings")
gx.tick(400)
assert gx.until_called(MENU, "start", blind=True, max_frames=3000), "no main menu"
gx.w8("wCurRegion", 7)
gx.w8("wLastBlackoutRegion", 7)  # 12.1: the heal point's region byte (the unnamed byte until then)
gx.press("a")  # NEW GAME (no save file)
assert gx.new_game_clock(), "clock not set"
assert gx.until_called("ChoosePlayerName", max_frames=6000), "no player name"
assert gx.until_called(MENU, None)
gx.menu_select(1)
gx.press("a")
assert gx.until_called("ChooseRivalName", max_frames=3000), "no rival name"
assert gx.until_called(MENU, None)
gx.menu_select(1)
gx.press("a")
assert gx.until_called("ChooseGameSettings", max_frames=3000)
assert gx.until_called(YESNO), "no difficulty menu"
gx.until_called(MENU, None, max_frames=120)
gx.press("a")  # NORMAL
assert gx.until_called(YESNO), "no level cap question"
gx.until_called(MENU, None, max_frames=120)
gx.menu_select(1)
gx.press("a")  # NO level cap
assert gx.until_called("OverworldLoop", max_frames=4000), "the speech does not end"
gx.settle()
check("W3: New Game: wCurRegion was 7 at the menu and is 0 once the speech is over", gx.r8("wCurRegion") == 0,
      gx.r8("wCurRegion"))
check("W3 (12.1): New Game: wLastBlackoutRegion was 7 at the menu and is 0 once the speech is over", gx.r8("wLastBlackoutRegion") == 0,
      gx.r8("wLastBlackoutRegion"))
gx.close()
shutil.rmtree(tmp, ignore_errors=True)

# ---------------------------------------------------------------- P1
dead = ("UnusedBikeShopClerkText UnusedMartClerkText FarCopyData3 SetSpriteMovementBytesToFE GroundRoseText "
        "ExclamationText PrintLevelFull GetwMoves OverwritewMoves FillBgMap").split()
for build in ("pokered", "pokered_debug"):
    names = _parse_sym(REPO / f"{build}.sym")
    check(f"P1: the 10 dead HOME labels are gone from {build}", not [n for n in dead if n in names],
          [n for n in dead if n in names])
banks = bank_space.parse_map(REPO / "pokered.map")
check("P1: ROM0 has at least 390 bytes of room (was 302, the b72 floor is 300)", banks[0]["free"] >= 390, banks[0]["free"])
out, stale = ul.classify(REPO)
listed = [c["name"] for k in ("candidate", "reached") for c in out[k]]
check("P1: the label report does not list them", not [n for n in dead if n in listed], [n for n in dead if n in listed])
check("P1: no stale line in the label report's allowlist", not stale, stale)
room = jb.measure_room(REPO)
check("make check: johto_budget measures the block", room["wram_script_block"] == b - a,
      room["wram_script_block"])

print("ALL OK" if ok else "SOME FAILED")
sys.exit(0 if ok else 1)
