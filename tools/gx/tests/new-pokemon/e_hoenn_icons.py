"""E: party menu icons of the six Hoenn species (video). The tiles loaded in VRAM for
each party slot (both frames) must equal gfx/icons/mon/<name>.2bpp byte for byte;
the party menu is captured on both animation frames, and a x4 crop of the icons is
saved for review."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from PIL import Image
from harness import GX, REPO

SPECIES = ["ARON", "LAIRON", "AGGRON", "BAGON", "SHELGON", "SALAMENCE"]
CHARS = {c: 0x80 + i for i, c in enumerate("ABCDEFGHIJKLMNOPQRSTUVWXYZ")}

gx = GX("e_hoenn_icons", video=True)
gx.boot_debug()
gx.encounters = False
C = gx.const
MENU = "HandleMenuInput"
gx.watch(MENU, "LoadMonIconIntoSlot")
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


gx.w8("wPartyCount", 6)
for i, sp in enumerate(SPECIES):
    gx.w8("wPartySpecies", C(sp), i)
    gx.w8("wPartyMon1Species", C(sp), i * 44)
    gx.w16("wPartyMon1HP", 300, i * 44)          # full HP bar: icons hop fast
    gx.w16("wPartyMon1MaxHP", 300, i * 44)
    name = [CHARS[c] for c in sp] + [0x50]
    for k, b in enumerate(name):
        gx.w8("wPartyMonNicks", b, i * 11 + k)
gx.w8("wPartySpecies", 0xFF, 6)

gx.caption = "Hoenn icons"
gx.start_menu("POKéMON")
assert gx.until(lambda: "Sélectionnez" in gx.screen_text(0, 14), None, max_frames=900), "no party menu"
gx.tick(30)

vram = gx.pb.memory
for slot, sp in enumerate(SPECIES):
    data = (REPO / f"gfx/icons/mon/{sp.lower()}.2bpp").read_bytes()
    f1 = bytes(vram[0x8000 + slot * 64 + i] for i in range(64))
    f2 = bytes(vram[0x8000 + 0x40 * 16 + slot * 64 + i] for i in range(64))
    check(f"{sp}: both frames in VRAM", f1 == data[:64] and f2 == data[64:128],
          f"frame 1 {'=' if f1 == data[:64] else '!='}, frame 2 {'=' if f2 == data[64:128] else '!='}")

shots = []
for k in range(2):                                # two moments of the animation
    gx.hold_still(0.25)
    shots.append(gx.snap(f"party_{k}"))
crop = Image.open(shots[0]).crop((0, 0, 48 * 3, 480)).resize((48 * 3 * 2, 960), Image.NEAREST)
crop.save(gx.out_dir / "e_hoenn_icons_crop.png")
gx.press("b", after=30)
gx.settle()
gx.close()
print("video:", gx.video_path)
print("ALL OK" if ok else "FAILURES")
