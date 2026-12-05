"""12.0 final review I2: an item ball's text names the item whole ("<PLAYER> reçoit POTION.", not "?OTION" / "NINTEN reçoit ▼UILE").

The script VM keeps Crystal's text buffers 2 and 4 in wBuffer (constants/gx_script_constants.asm), and FarCopyData keeps its bank in wBuffer[0]:
`disappear` (a far copy of the object's hidden bit) ran between the ball's name and its text and overwrote the name's first letter. The buffers
now start at wBuffer + 1, as the tutor lists and the Pokédex pages already do. (FarCopyData itself stays as it is: hROMBankTemp, the other
place for the bank, shares its byte with hWarpDestinationMap, and the Johto tick far-copies every frame.)

  unit    text buffers 2 and 4 start at wBuffer + 1 (1, 3, 5 at wStringBuffer); FarCopyData writes wBuffer[0] and nothing above it
  balls   eight real Johto balls, spread over the maps (the debug ROM has the same code as the release): walk next to the ball, face it,
          press A; the whole text is read off the screen and compared with the name GetItemName gives (first letter included)
  release one Johto ball on pokered.gbc itself (the review's repro: Goldenrod Dept. Store B1F, ETHER)
  (Kanto's balls print through wStringBuffer, not wBuffer: FoundItemText, text_1.asm; nothing changes for them)
Needs the debug and release builds."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[4]
R1 = REPO / "data/maps/johto/r1"
FACE = {(0, 1): "up", (0, -1): "down", (1, 0): "left", (-1, 0): "right"}


def balls():
    """[(file stem, map const, x, y, item const)] of every item ball of the converted maps."""
    out = []
    for f in sorted(R1.glob("*.asm")):
        txt = f.read_text()
        m = re.search(r"^\s*johto_map_header (\w+), (\w+),", txt, re.M)
        if not m:
            continue
        for line in txt.splitlines():
            if "OBJECTTYPE_ITEMBALL" not in line:
                continue
            a = [x.strip() for x in line.split(";")[0].split(",")]
            x, y = int(a[0].split()[-1]), int(a[1])
            label = a[11]
            it = re.search(rf"^{label}:\n\s*itemball (\w+)", txt, re.M)
            if it:
                out.append((f.stem, m.group(2), x, y, it.group(1)))
    return out


ALL = balls()
WANT = {("GoldenrodDeptStoreB1F", "ETHER"), ("GoldenrodUndergroundWarehouse", "ULTRA_BALL"), ("MountMortar1FInside", "ULTRA_BALL"),
        ("NationalParkBugContest", "PARLYZ_HEAL"), ("Route31", "POTION"), ("Route45", "REVIVE"), ("SproutTower3F", "POTION"),
        ("TinTower9F", "HP_UP")}
PICK = [b for b in ALL if (b[0], b[4]) in WANT]


def item_name(gx, item):
    gx.w8("wNamedObjectIndex", gx.const(item))
    gx.call("GetItemName")
    base = gx.addr("wNameBuffer")
    raw = []
    for i in range(20):
        b = gx.pb.memory[base + i]
        if b == 0x50:
            break
        raw.append(b)
    gx.screen_text(0, 0, 1)
    return "".join(gx._chars.get(b, "?") for b in raw)


def read_ball_text(s, stem, const, bx, by):
    """Stand next to the ball, press A, return the box's rows once the text shows the item (None if no neighbour is free)."""
    gx = s.gx
    for (dx, dy), face in FACE.items():
        s.warp(const, arrive=(bx + dx, by + dy))
        if gx.pos() != (bx + dx, by + dy):
            continue
        s.stand(bx + dx, by + dy, face)
        gx.press("a", hold=3, after=0)
        for _ in range(120):
            gx.tick(3)
            if "reçoit" in gx.screen_text(0, 14, 20):
                gx.tick(30)
                rows = [gx.screen_text(0, r, 20).rstrip() for r in (14, 15, 16)]
                return rows
        return ["(no text)"]
    return None


def ball_check(s, label, stem, const, bx, by, item):
    gx = s.gx
    rows = read_ball_text(s, stem, const, bx, by)
    if rows is None:
        s.check(f"{label}: a free neighbour of the ball", False, (stem, bx, by))
        return
    name = item_name(gx, item)
    line = " ".join(r.strip("│ ") for r in rows[1:]).strip()
    s.check(f"{label}: {stem} {item}: '{rows}' names {name} whole", rows[0].strip("│ ").endswith("reçoit") and line.rstrip(".").endswith(name), rows)
    s.finish()


s = Session("b17_item_balls")
gx = s.gx

# ----------------------------------------------------------------------------------------------- unit: buffers 2 and 4 and FarCopyData
wb, wsb = gx.addr("wBuffer"), gx.addr("wStringBuffer")
for a, want, name in ((0, wsb, 1), (1, wb + 1, 2), (2, wsb, 3), (3, wb + 1, 4), (4, wsb, 5)):
    r = gx.call("GXScriptBufferAddress", regs={"A": a})
    s.check(f"unit: text buffer {name} is at {'wBuffer + 1' if want == wb + 1 else 'wStringBuffer'}", r["D"] << 8 | r["E"] == want, hex(r["D"] << 8 | r["E"]))
for i in range(30):
    gx.w8("wBuffer", 0x41 + i, i)
bank, addr = gx.sym["ItemNames"]
gx.call("FarCopyData", regs={"A": bank, "HL": addr, "D": gx.addr("wNameBuffer") >> 8, "E": gx.addr("wNameBuffer") & 0xFF, "B": 0, "C": 4})
s.check("unit: a far copy overwrites wBuffer[0] only (its bank): the buffers 2 and 4 (wBuffer + 1...) are kept",
        gx.r8("wBuffer", 0) == bank and all(gx.r8("wBuffer", i) == 0x41 + i for i in range(1, 30)), [hex(gx.r8("wBuffer", i)) for i in range(4)])

# ----------------------------------------------------------------------------------------------- balls
for n, (stem, const, bx, by, item) in enumerate(PICK):
    ball_check(s, f"ball {n + 1}/{len(PICK)}", stem, const, bx, by, item)

gx.close()

# ----------------------------------------------------------------------------------------------- the release ROM (pokered.gbc)
from b14a_session import Story  # noqa: E402
from harness import GX  # noqa: E402
from region_tools import Region  # noqa: E402

if not (REPO / "pokered.gbc").exists():
    print("SKIP: no release build (make pokered.gbc)")
    raise SystemExit(0 if s.ok else 1)
st = Story("b17_item_balls_save", via_hub=False, giovanni_left=True)  # the debug ROM makes a Kanto champion's save
st.gx.set_event("EVENT_MOM_JADIELLE_NEWS")
assert st.gx.save_game()
sav, rtc = st.gx.work / "b17.sav", st.gx.work / "b17.rtc"
st.gx.stop_save(sav, rtc)
st.gx.close()
g = GX("b17_item_balls_rel", debug=False, sav=sav, rtc=rtc, feature="johto")
g.encounters = False
s.check("release: CONTINUE", g.continue_game(max_frames=3600))
g.settle(stable=20)
g.tick(60)
_mt = g.map_tiles
g.map_tiles = lambda: {c: t & 0x7F for c, t in _mt().items()}
s.gx = g
s.region = Region(g)
s.check("release: this is pokered.gbc", g.rom_path.name == "pokered.gbc")
ball_check(s, "release", "GoldenrodDeptStoreB1F", "GOLDENROD_DEPT_STORE_B1F", 10, 15, "ETHER")
g.close()
s.done()
