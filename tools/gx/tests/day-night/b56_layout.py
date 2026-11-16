"""B5.6: what the clock may and may not touch, read from the build (no emulator).
The cartridge is MBC3+TIMER+RAM+BATTERY; no code writes the MBC1 banking mode
($6000 is the MBC3 clock latch); the saved bytes of the clock (wStart*, wRTCFlags,
wTimeOfDay, wCurTimeOfDay) lie in wMainData, in space that was unused, so the save
layout of the game before Batch 5 is unchanged; the transient clock bytes are in
HRAM / WRAM0 and outside wMainData."""
import re, sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import REPO, _parse_sym

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


for rom in ("pokered", "pokered_debug"):
    data = (REPO / f"{rom}.gbc").read_bytes()
    check(f"{rom} header: cartridge type MBC3+TIMER+RAM+BATTERY", data[0x147] == 0x10, hex(data[0x147]))
    check(f"{rom} header: 4 RAM banks (32 KB), 1 MB", data[0x149] == 3 and data[0x148] == 5, f"{data[0x149]} {data[0x148]}")

# no write to the MBC1 banking mode register any more: the sources do not mention it
users = []
for path in list(REPO.glob("**/*.asm")) + list(REPO.glob("**/*.inc")):
    rel = path.relative_to(REPO)
    if str(rel) == "constants/hardware.inc" or rel.parts[0] == ".claude":
        continue
    if re.search(r"\brBMODE\b|\bBMODE_(SIMPLE|ADVANCED)\b|\$6000", path.read_text(encoding="utf-8", errors="replace")):
        users.append(str(rel))
check("no rBMODE / $6000 write left", not users, ", ".join(users) or "none")
rtc = (REPO / "engine/rtc/rtc.asm").read_text()
check("the only $6000 writes are the clock latch (rRTCLATCH)",
      len(re.findall(r"ld \[rRTCLATCH\], a", rtc)) == 2)

sym = _parse_sym(REPO / "pokered.sym")
A = lambda n: sym[n][1]
main_start, main_end = A("wMainDataStart"), A("wMainDataEnd")
inside = lambda n: main_start <= A(n) < main_end

# the 5 bytes after wOverworldFpsFlags (a `ds 5` in the game before Batch 5)
chain = ["wOverworldFpsFlags", "wStartDay", "wStartHour", "wStartMinute", "wStartSecond", "wRTCFlags"]
check("wStartDay..wRTCFlags follow wOverworldFpsFlags, 1 byte each",
      all(A(chain[i + 1]) == A(chain[i]) + 1 for i in range(len(chain) - 1)),
      " ".join(f"{n}=${A(n):04x}" for n in chain))
check("wRTCFlags is followed by wStatusFlags1 (the same 5 bytes of space as the old ds 5)",
      A("wStatusFlags1") == A("wRTCFlags") + 1)

# the 7 bytes before wPlayTimeHours (a `ds 7`): save version, happiness steps (the
# happiness step of B5.5), time of day, current palette time of day, 3 free
chain = ["wGXSaveVersion", "wHappinessStepCount", "wTimeOfDay", "wCurTimeOfDay"]
check("wGXSaveVersion, wHappinessStepCount, wTimeOfDay, wCurTimeOfDay in this order, 1 byte each",
      all(A(chain[i + 1]) == A(chain[i]) + 1 for i in range(len(chain) - 1)),
      " ".join(f"{n}=${A(n):04x}" for n in chain))
check("3 free bytes, then wPlayTimeHours: the 7-byte block keeps its size",
      A("wPlayTimeHours") == A("wGXSaveVersion") + 7)
check("all the saved clock bytes are inside wMainData",
      all(inside(n) for n in ["wStartDay", "wStartSecond", "wRTCFlags", "wTimeOfDay", "wCurTimeOfDay"]))
# sizes and SRAM addresses of the game at b54ff977 (the last build before Batch 5)
check("wMainData, sGameData and the SRAM blocks keep their size and address (old saves load)",
      (main_end - main_start, A("sGameDataEnd") - A("sGameData"), A("sGameData"), A("sMainDataCheckSum"),
       A("sPartyData"), A("sCurBoxData"), A("wPartyDataEnd") - A("wPartyDataStart"),
       A("wBoxDataEnd") - A("wBoxDataStart"), A("wSpriteDataEnd") - A("wSpriteDataStart"))
      == (1941, 3991, 0xA598, 0xB52F, 0xAF38, 0xB0CC, 404, 1122, 512),
      f"{main_end - main_start} bytes of main data")

# transient bytes
for n in ("wCurDay", "wRTCBootStatus"):
    check(f"{n} is not saved (WRAM0, outside wMainData)", not inside(n) and A(n) < A("wStack"), f"${A(n):04x}")
for n in ("hHours", "hMinutes", "hSeconds"):
    check(f"{n} is in HRAM", 0xFF80 <= A(n) <= 0xFFFE, f"${A(n):04x}")
check("hHours, hMinutes, hSeconds, wStartDay..wStartSecond ascending (InitTime walks them downwards)",
      A("hMinutes") == A("hHours") + 1 and A("hSeconds") == A("hMinutes") + 1)

sys.exit(0 if ok else 1)
