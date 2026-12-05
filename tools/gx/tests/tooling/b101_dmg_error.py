"""10.1 (R1): the `bank31` blob (a dead copy of the audio engine) is gone and a plain Game Boy still shows the error.

  dmg      PyBoy with cgb=False (a copy of the release ROM outside the repo) runs `RunDmgError`: the background map
           holds the four lines of `DmgText` at rows 7-10, the screen is blank outside those rows and has ink inside
           them, the CPU idles in the RAM loop at $d000 (the code the routine copies), and it stays so after 5 s.
           The screenshot is saved to ~/Images/pokemon-gx-tests/tooling/ ($GX_OUT) for a look.
  cgb      the release ROM, started as a CGB, does not take the DMG path (no loop at $d000, a ROM bank loaded, not
           the DMG screen); also checked once by hand: 4 screenshots (300-2400 frames) pixel-identical to the 9.0 build.
  space    no section called `bank31` is left in the map, no pinned `ROMX $31` line in layout.link, the free ROMX
           space (floating sections) is at least 16 KiB more than it was with the blob (955,786 B at 9.0)."""
import os
import re
import shutil
import subprocess
import sys
import pathlib
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
import numpy as np
from pyboy import PyBoy
from harness import REPO, OUT_DIR, _parse_sym
import bank_space

ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


work = pathlib.Path(tempfile.mkdtemp(prefix="gx_dmg_", dir=os.environ.get("GX_WORKDIR")))
shutil.copy(REPO / "pokered.gbc", work / "pokered.gbc")
sym = _parse_sym(REPO / "pokered.sym")
rom = (REPO / "pokered.gbc").read_bytes()
bank, addr = sym["DmgText"]
text = rom[bank * 0x4000 + (addr - 0x4000 if bank else addr):][:80]
check("DmgText is 4 lines of 20 characters", len(text) == 80 and all(b in range(0x80, 0xFF) or b == 0x7F for b in text),
      text[:20].hex())

# --- a plain Game Boy
pb = PyBoy(str(work / "pokered.gbc"), window="null", cgb=False)
pb.set_emulation_speed(0)
pb.tick(300)
mem = pb.memory
rows = [bytes(mem[0x9800 + (7 + r) * 32 + c] for c in range(20)) for r in range(4)]
check("BG map rows 7-10 hold DmgText", b"".join(rows) == text, [r.hex()[:10] for r in rows])
other = [mem[0x9800 + r * 32 + c] for r in range(18) for c in range(20) if not 7 <= r <= 10]
check("BG map is blank (tile 0) outside those rows", not any(other), sum(1 for x in other if x))
img = pb.screen.image
img.save(work / "dmg.png")
px = np.array(img.convert("L"))
ink = px < 128
check("screen has ink inside rows 56-87 only", ink[56:88].any() and not ink[:56].any() and not ink[88:].any(),
      f"{int(ink[56:88].sum())} px inside, {int(ink.sum() - ink[56:88].sum())} outside")
lines = [ink[56 + 8 * r:64 + 8 * r].sum() for r in range(4)]
check("each of the 4 lines has ink", all(n > 40 for n in lines), lines)
pc = pb.register_file.PC
check("the CPU idles in the loop copied to RAM ($d000)", 0xD000 <= pc < 0xD010, hex(pc))
pb.tick(300)
check("5 s later: same screen, still in the loop",
      (np.array(pb.screen.image.convert("L")) == px).all() and 0xD000 <= pb.register_file.PC < 0xD010)
OUT = OUT_DIR / "tooling"
OUT.mkdir(parents=True, exist_ok=True)
img.resize((480, 432), 0).save(OUT / "b101_dmg_error.png")  # nearest, x3: look at it
pb.stop(save=False)

# --- a Game Boy Color is untouched
pb = PyBoy(str(work / "pokered.gbc"), window="null")
pb.set_emulation_speed(0)
pb.tick(600)
check("CGB: the DMG error loop is not entered", not 0xD000 <= pb.register_file.PC < 0xD010, hex(pb.register_file.PC))
check("CGB: a ROM bank is loaded (HRAM hLoadedROMBank)", pb.memory[sym["hLoadedROMBank"][1]] >= 1)
check("CGB: the screen is not the DMG message",
      (np.array(pb.screen.image.convert("L")) != px).any())
pb.stop(save=False)

# --- the blob is gone
banks = bank_space.parse_map(REPO / "pokered.map")
names = [n for b in banks.values() for _, _, n in b["sections"]]
check("map: no section called bank31", "bank31" not in names)
check("layout.link: no ROMX $31 line", "ROMX $31" not in (REPO / "layout.link").read_text())
check("source: color/data/bank31.bin is deleted", not (REPO / "color/data/bank31.bin").exists())
out = subprocess.run([sys.executable, str(REPO / "tools/gx/bank_space.py")], capture_output=True, text=True).stdout
free = int(re.search(r"Floating ROMX sections: (\d+) bytes free", out).group(1))
# 10.1 measured exactly +16,384 (972,170 B); every later Lot 10 step (the 10.2 hub: -348 B) spends part of
# it, so the figure to hold is the 9.0 one: the blob's 16 KiB paid for the content added since
# Yellow (docs/yellow.md) spends about 4.5 KB of it (sprite, picture, texts, code): the floor is lowered by 5,000
# Lot 13a spent 22,838 B of the floating ROMX on the data of the 94 Johto species (docs/johto-species-data.md): the floor is lowered by 23,000
# Lot 13b's assets (the pictures, icons, follower views and cries of the 94 species) spent another 104,000 B: 951,517 free before 13a/13b, 824,330 after
# Lot 13c spent 9,853 B (824,330 -> 814,477, measured on the johto-int merge): the code, text and data of the 70 Gen 2 moves (docs/johto-moves.md)
# and of the 17 Gen 2 abilities: the floor is lowered by 10,000
# Lot 14t (Johto trainers: classes, pictures, parties) spent 15,556 B of the release ROM's floating ROMX (814,477 -> 798,921, measured
# by building the johto-int merges ec002360 and 218d4e05); the 13c review fixes cost 386 B more (-> 798,535) and the 14w merge 3 B (798,532):
# the floor is lowered by 15,800 more, 1,532 B under the 798,532 measured (the margin the earlier floors kept)
# Lot 16 (Johto in the release): everything Johto built behind _DEBUG now takes the release's floating ROMX too (the 224 maps, the 31 tilesets, the sprites,
# the wild data, the VM and the story): 316,976 B free measured on the release build, the floor keeps a 1,000 B margin
check("map: floating ROMX free is not below 315,000 (the 9.0 figure less every lot up to 15d, then Lot 16: all of Johto in the release; 316,976 measured)", free >= 315_000, free)
shutil.rmtree(work, ignore_errors=True)

print("PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
