"""EZ-Flash IV / Jagoomba Color, end to end (docs/ezflash-goomba.md): the release ROM behind Jagoomba Color v0.5 played as
a GBA game in mGBA (its libretro core, headless, scripted keys): title, a new game to the first rival battle, the
overworld, the START menu, a clock set to 17:58 that goes to night at 18:00 with no clock chip (the soft clock), SAUVER,
the Goomba menu (L+R: it writes the 32 KB SRAM), a reset of the GBA and CONTINUER.

It needs two files that are not in the repository and are never downloaded by a test:
  GX_JAGOOMBA  jagoombacolor_v0.5.gba (https://github.com/EvilJagaGenius/jagoombacolor/releases/tag/v0.5)
  GX_MGBA_CORE mgba_libretro.so (default: RetroArch's, in ~/Applications/RetroArch.AppImage.home/.config/retroarch/cores)
Without them the test says SKIP and exits 0. Pictures: $GX_OUT (default ~/Images/pokemon-gx-tests)/ezflash/jagoomba_*.png.
The scripted keys wait on frames of a game running at 59.7 fps: a run under Goomba is deterministic, so a failure of the
position checks means the game's early script changed (the opening, Oak's lab), not the emulator."""
import os, re, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "jagoomba"))
REPO = pathlib.Path(__file__).resolve().parents[4]
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


jaga = os.environ.get("GX_JAGOOMBA")
import lr
if not jaga or not os.path.exists(jaga) or not os.path.exists(lr.CORE):
    print("SKIP: set GX_JAGOOMBA (jagoombacolor_v0.5.gba) and GX_MGBA_CORE (mgba_libretro.so)")
    sys.exit(0)
from lr import *

work = pathlib.Path(os.environ.get("GX_WORKDIR", "/var/tmp")) / "gx_bez_jagoomba"
work.mkdir(parents=True, exist_ok=True)
out = pathlib.Path(os.environ.get("GX_OUT", os.path.expanduser("~/Images/pokemon-gx-tests"))) / "ezflash"
out.mkdir(parents=True, exist_ok=True)
# the .gba: the emulator (a multiple of 4 bytes), then the ROM as it is (Goomba finds it after its own end, size from $148)
emu = open(jaga, "rb").read()
emu += b"\0" * (-len(emu) % 4)
rom = work / "gx_jagoomba.gba"
rom.write_bytes(emu + (REPO / "pokered.gbc").read_bytes())

SYMS = {}
for line in open(REPO / "pokered.sym"):
    m = re.match(r"00:([0-9a-f]{4}) (w\w+)$", line.strip())
    if m:
        SYMS[m.group(2)] = int(m.group(1), 16)


def rep(s, n):
    return " ".join([s] * n)


def find_wbase(c):
    """The offset of the Game Boy's $c000 in mGBA's state: wPlayerName and wRivalName are 510 bytes apart."""
    b = c.state()
    hits = [m.start() for m in re.finditer(b"\x80{4,8}\x50", b)]
    for s in hits:
        if s + 510 in hits:
            return s - (SYMS["wPlayerName"] - 0xC000)
    raise SystemExit("FAIL: the Game Boy's WRAM is not where expected")


def hms(c):
    b = c.state()
    return tuple(b[lr.WBASE + 0x2000 + a - 0xFF80] for a in (0xFFFC, 0xFFFD, 0xFFFE))


def W(c, name, n=1):
    return wram(c, SYMS[name], n)[0] if n == 1 else wram(c, SYMS[name], n)


def shot(c, name):
    c.shot(str(out / f"jagoomba_{name}.png"))


c = Core(str(rom))
c.logging = True
c.series = []
rates = []


def seg(name, cmds):
    n0 = len(c.series)
    drive(c, cmds, str(work))
    s = c.series[n0:]
    if len(s) > 40:
        rates.append((name, len(s), ((s[-1] - s[0]) & 0xFFFFFFFF) * 59.7275 / (len(s) - 1)))


seg("title", "w600 w300 w300 S w60 A w60")
seg("new game, clock", "w60 A w120 A w60 A w60 A w60 A w60 A w60 A w60 A w60 " + rep("A w60", 9))
seg("Oak's speech, names", rep("A w50", 70) + " " + rep("A w50", 12) + " w120")
lr.WBASE = find_wbase(c)
check("the Game Boy's WRAM found, the player is named", W(c, "wPlayerName") == 0x80, hex(W(c, "wPlayerName")))
seg("bedroom to Pallet", rep("B w40", 6) + " h40:d h40:l h60:d h40:r h40:r h30:u h40:u h60:r h40:u w60 h50:d h60:d h60:l h80:d h60:d h120:u"
    " h90:d h40:r h60:d h100:r h120:u h120:u")
check("Pallet Town", pos(c)["map"] == 0, pos(c))
shot(c, "01_pallet")
seg("Oak, the lab", "h60:u h40:u w60 w60 A w40 w60 B w20 h20:u h20:u h20:l h30:u h30:u h30:u h24:r h60:u h60:u w60 w100 A w60"
    " h20:r h40:u w30 w60 w120 A w100 A w100 w200 " + rep("A w60", 10) + " w200 A w60 A w60 " + rep("B w50", 70) + " w60")
check("in Oak's lab", pos(c)["map"] == 40, pos(c))
seg("starter", "h8:r w10 " + rep("A w60", 3) + " A w80 " + rep("A w60", 6) + " A w60 B w60 " + rep("B w50", 14) + " w100")
check("a starter in the party", W(c, "wPartyCount") == 1, W(c, "wPartyCount"))
for i in range(30):
    c.run(18, 1 << DOWN); c.run(2, 0)
    if W(c, "wIsInBattle") or pos(c)["map"] != 40:
        break
for i in range(20):
    if W(c, "wIsInBattle"):
        break
    c.run(6, 1 << A); c.run(50, 0)
check("the rival battle starts", W(c, "wIsInBattle") == 2, W(c, "wIsInBattle"))
n1 = len(c.series)
k = 0
while W(c, "wIsInBattle") and k < 200:
    c.press(A, 4, 40)
    k += 1
    if k == 6:
        shot(c, "02_battle")
s = c.series[n1:]
rates.append(("rival battle", len(s), ((s[-1] - s[0]) & 0xFFFFFFFF) * 59.7275 / (len(s) - 1)))
c.run(200, 0)
drive(c, rep("B w60", 10), str(work))
for i in range(40):
    c.run(18, 1 << DOWN); c.run(2, 0)
    if pos(c)["map"] == 0:
        break
c.run(60, 0)
check("the battle is over, back in Pallet Town", W(c, "wIsInBattle") == 0 and pos(c)["map"] == 0, pos(c))
for name, n, fps in rates:
    if name == "title":
        continue  # (the counter starts a few hundred frames in)
    check(f"speed, {name}", fps >= 59.0, f"{fps:.1f} fps over {n} GBA frames (single speed under Goomba)")

# the clock: 17:58:00 through the start offset (what the clock-set screen computes: offset = wanted - raw, the raw clock being
# the play time under the soft clock), then the overworld until the period changes
b = c.state()
g = lambda name: b[lr.WBASE + SYMS[name] - 0xC000]
rawH, rawM, rawS = g("wPlayTimeHours"), g("wPlayTimeMinutes"), g("wPlayTimeSeconds")
oS = (0 - rawS) % 60
t = 58 - rawM - (1 if rawS > 0 else 0)
oM = t % 60
oH = (17 - rawH - (1 if t < 0 else 0)) % 24
for name, v in (("wStartHour", oH), ("wStartMinute", oM), ("wStartSecond", oS), ("wStartDay", 0)):
    poke_state(c, SYMS[name], v)
c.run(30, 0)
h0 = hms(c)
check("17:58, the day", h0[0] == 17 and h0[1] == 58 and W(c, "wTimeOfDay") == 1, (h0, W(c, "wTimeOfDay")))
shot(c, "03_pallet_dusk")
n = 0
while W(c, "wTimeOfDay") == 1 and n < 12000:
    c.run(1, (1 << (LEFT if (n // 16) % 2 == 0 else RIGHT)) if n % 20 < 16 else 0)
    n += 1
check("18:00 with no clock chip: the night begins after about two minutes of play (7200 frames)", 6900 < n < 7400 and hms(c)[0] == 18,
      (n, hms(c)))
c.run(240, 0)
check("the fade ended: the palettes are the night's", W(c, "wCurTimeOfDay") == 2, W(c, "wCurTimeOfDay"))
shot(c, "04_pallet_night")

# SAUVER, then the Goomba menu (L+R) writes the 32 KB SRAM to the GBA cartridge
nz = lambda: sum(1 for x in c.mem(0) if x != 0xFF)
c.run(30, 0)
drive(c, "S w40 h8:d w15 h8:d w15 h8:d w15 A w60 A w60", str(work))
for i in range(6):
    c.press(B, 4, 60); c.run(100, 0)
before = bytes(c.mem(0))  # (Goomba writes an empty 32 KB entry when the game starts)
c.run(10, (1 << L) | (1 << R)); c.run(80, 0)
shot(c, "05_goomba_menu")
after = bytes(c.mem(0))
check("L+R rewrites the save in the GBA cartridge's SRAM (SAUVER alone stays in Goomba's RAM)", after != before and nz() > 20000,
      (nz(), sum(1 for a, b in zip(before, after) if a != b)))
c.press(B, 4, 60); c.run(60, 0)
sram, at_save, where = bytes(c.mem(0)), hms(c), pos(c)
# a GBA reset (the libretro core keeps the SRAM, a state does not carry it: hand it back), then CONTINUER
c.reset()
c.set_sram(sram)
c.run(1800, 0)
for i in range(3):
    c.press(START if i == 0 else A, 4, 150)
c.run(300, 0)
shot(c, "06_continued")
check("CONTINUER: same map, same square", pos(c) == where, (pos(c), where))
t1 = hms(c)
check("the clock goes on from the save, still night", t1[0] == 18 and W(c, "wTimeOfDay") == 2, (at_save, t1))
c.run(1800, 0)
t2 = hms(c)
check("and advances with the play time (30 s of frames)", 28 <= (t2[1] * 60 + t2[2]) - (t1[1] * 60 + t1[2]) <= 32, (t1, t2))
sys.exit(0 if ok else 1)
