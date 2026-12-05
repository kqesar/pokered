"""12.0 review M7: a hidden item with a name of 12 letters or more shows whole, on every frame ("SUPER POTION", not "SUPER POTIO").

The Johto script VM copied the found item's name into its text buffer 4 (wBuffer + 1) with NAME_LENGTH (11) bytes: the 12th letter of
SUPER POTION, HYPER POTION and MAX REPOUSSE never arrived, and the "." landed on the old terminator, so the box read "SUPER POTIO."
for about 70 frames; the full name came with the next box (itemnotify, which prints from wStringBuffer, always whole). Item names are
ITEM_NAME_LENGTH (14) bytes: GXGiveItemData, GXFruitTreeItem and GXScriptNameToBuffer (getitemname) copy that many now.
The found text also follows Crystal FR (_PlayerFoundItemText): "<PLAYER> trouve" / "NAME." (a full stop, not "!").

  johto   Ilex Forest SUPER POTION and ETHER (short control), Ecruteak City HYPER POTION, Mount Mortar MAX REPOUSSE: stand in front of
          the spot, press A, and look at EVERY frame until the box is gone: the border tiles of the box (corners, sides, edges) are
          complete and unchanged, no row ever shows the name cut by one letter ("SUPER POTIO" followed by punctuation), and the box
          that names the item reads "<PLAYER> trouve" and "<NAME>." whole
  ball    an item ball of a 12-letter item (the same buffer, GXItemBallGive): the name is whole in "reçoit" too
  kanto   Route 10's hidden SUPER POTION (pokered's own text, wStringBuffer): same per-frame checks, "<NAME>!" whole
The contact sheet (x3, nearest neighbour) of the Ilex Forest box frames goes to ~/Images/pokemon-gx-tests/hidden-long-names/.
Needs the debug build."""
import pathlib
import re
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402
from harness import GX  # noqa: E402

OUT = pathlib.Path.home() / "Images/pokemon-gx-tests/hidden-long-names"
FACE = {(0, 1): "up", (0, -1): "down", (1, 0): "left", (-1, 0): "right"}
BOX_TOP, BOX_BOTTOM, EDGE_ROWS = 12, 17, range(13, 17)
CASES = [  # (label, map const, item const, spot (x, y))
    ("Ilex Forest SUPER POTION", "ILEX_FOREST", "SUPER_POTION", (22, 14)),
    ("Ecruteak City HYPER POTION", "ECRUTEAK_CITY", "HYPER_POTION", (23, 14)),
    ("Mount Mortar MAX REPOUSSE", "MOUNT_MORTAR_1F_INSIDE", "MAX_REPEL", None),
    ("Ilex Forest ETHER (short)", "ILEX_FOREST", "ETHER", (11, 7)),
]


def hidden_spot(stem, item):
    """(x, y) of the hidden item `item` in the converted map file `stem`."""
    txt = (pathlib.Path(__file__).resolve().parents[4] / f"data/maps/johto/r1/{stem}.asm").read_text()
    for m in re.finditer(r"johto_bg_event\s+(\d+),\s*(\d+),\s*BGEVENT_ITEM,\s*(\w+)", txt):
        if re.search(rf"^{m.group(3)}:\n\s*hiddenitem {item},", txt, re.M):
            return int(m.group(1)), int(m.group(2))
    raise SystemExit(f"no hidden {item} in {stem}")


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


class Frames:
    """Wraps gx.tick: after every frame, look at the box. `rows` keeps each distinct screen of the box (text and images) in order."""

    def __init__(self, gx, name):
        self.gx, self.name = gx, name
        self.tick = gx.tick
        self.on = False
        self.n = 0
        self.rows = []  # (frame, [text of rows 12..17]), one per change
        self.imgs = []  # (index in rows, picture of the box)
        self.due = []
        self.bad = []   # (frame, what)
        self.ref = None  # border tile ids, taken from the first frame with a box
        self.last = None
        self.boxed = 0   # frames with a box
        self.clipped = re.compile(re.escape(name[:-1]) + r"[.!:]")
        gx.tick = self._tick

    def _tick(self, n=1):
        for _ in range(n):
            self.tick(1)
            if self.on:
                self.look()

    def stop(self):
        self.gx.tick = self.tick

    def borders(self):
        g = self.gx
        return ([g.tile(c, BOX_TOP) for c in range(20)] + [g.tile(c, BOX_BOTTOM) for c in range(20)]
                + [g.tile(c, r) for r in EDGE_ROWS for c in (0, 19)])

    def look(self):
        g = self.gx
        self.n += 1
        text = [g.screen_text(0, r, 20) for r in range(BOX_TOP, BOX_BOTTOM + 1)]
        if text[-1][0] != "└":
            self.last = None if self.boxed == 0 else self.last
            self.gone = getattr(self, "gone", 0) + 1 if self.boxed else 0
            return
        self.gone = 0
        self.boxed += 1
        b = self.borders()
        if self.ref is None:
            self.ref = b
            ok = text[0][0] == "┌" and text[0][-1] == "┐" and text[-1][-1] == "┘" and text[1][0] == "│" and text[1][-1] == "│"
            if not ok:
                self.bad.append((self.n, f"no complete box on its first frame: {text}"))
        elif b != self.ref:
            cells = [i for i, (x, y) in enumerate(zip(b, self.ref)) if x != y]
            self.bad.append((self.n, f"border tiles changed at cells {cells[:6]} (rows 12 / 17 / sides): {text}"))
        for r in text:
            if self.clipped.search(r):
                self.bad.append((self.n, f"name cut by one letter: {r!r}"))
        if text != self.last:
            self.rows.append((self.n, text))
            self.last = text
            self.due.append((self.n + 3, len(self.rows) - 1))
        while self.due and self.due[0][0] <= self.n:  # the picture lags the tile map by a frame or two: take it three frames on
            self.imgs.append((self.due.pop(0)[1], g._frame_image().crop((0, 8 * BOX_TOP, 160, 8 * (BOX_BOTTOM + 1)))))

    def text(self):
        return " / ".join(" ".join(r.strip("│┌┐└┘─ ▼") for r in t[1:5]) for _, t in self.rows)


def run_box(gx, fr, active=None, max_frames=1500):
    """Press A (the one that opens the box), then A again at every ▼, until the box has been gone for 60 frames."""
    fr.on = True
    gx.pb.button_press("a")
    gx.tick(3)
    gx.pb.button_release("a")
    since = 0
    for _ in range(max_frames):
        gx.tick(1)
        since += 1
        if fr.boxed and since > 20 and gx.screen_text(18, 16, 1) == "▼":
            gx.pb.button_press("a")
            gx.tick(3)
            gx.pb.button_release("a")
            since = 0
        if fr.boxed and getattr(fr, "gone", 0) >= 60 and (active is None or not active()):
            break
    fr.on = False


def sheet(fr, path, title):
    imgs = fr.imgs[:14]  # a change that lasts less than three frames has no picture
    w, h = 160 * 3, 56 * 3
    cols = 2
    rows = (len(imgs) + cols - 1) // cols
    out = Image.new("RGB", (cols * w, rows * (h + 14)), (30, 30, 40))
    for i, im in enumerate(imgs):
        x, y = (i % cols) * w, (i // cols) * (h + 14)
        out.paste(im[1].resize((w, h), Image.NEAREST), (x, y + 14))
        ImageDraw.Draw(out).text((x + 2, y + 1), f"{title} frame {fr.rows[imgs[i][0]][0]}", fill=(255, 255, 0))
    OUT.mkdir(parents=True, exist_ok=True)
    out.save(path)


def check_case(s, label, name, fr, expect_punct, bag_box=True):
    ok = not fr.bad and fr.boxed > 0
    s.check(f"{label}: every frame has a complete, unchanged border and no cut name ({fr.boxed} frames with a box)", ok,
            fr.bad[:3] if fr.boxed else "no box")
    found = [t for _, t in fr.rows if any("trouve" in r or "obtient" in r for r in t)]
    full = any(f"{name}{expect_punct}" in "".join(r.strip("│ ") + "\n" for r in t).replace("\n", "") for t in found)
    s.check(f"{label}: the box that finds it reads '{name}{expect_punct}' whole", full, [t[1:5] for t in found[:2]])
    if not bag_box:  # pokered's own text ends with the "trouve" box: no itemnotify
        return
    after = [t for _, t in fr.rows if any(" met" in r for r in t)]
    s.check(f"{label}: the box that puts it in the bag names {name} whole", any(name in "".join(t) for t in after), fr.text())


s = Session("b12p2_hidden_long_names")
gx = s.gx
results = {}
for label, const, item, spot in CASES:
    stem = "".join(w if any(ch.isdigit() for ch in w) else w.capitalize() for w in const.split("_"))
    stem = {"MountMortar1FInside": "MountMortar1FInside"}.get(stem, stem)
    x, y = spot or hidden_spot(stem, item)
    name = item_name(gx, item)
    done = False
    for (dx, dy), face in FACE.items():
        s.warp(const, arrive=(x + dx, y + dy))
        if gx.pos() != (x + dx, y + dy):
            continue
        s.stand(x + dx, y + dy, face)
        if gx.pos() != (x + dx, y + dy):
            continue
        fr = Frames(gx, name)
        run_box(gx, fr, active=s.active)
        fr.stop()
        if fr.boxed == 0:
            continue  # no hidden item from this side (it must be faced: BGEVENT_ITEM is read in front of the player)
        done = True
        check_case(s, label, name, fr, ".")
        s.check(f"{label}: the item is in the bag", s.bag(item) >= 1, s.bag(item))
        results[label] = fr
        break
    if not done:
        s.check(f"{label}: a free cell in front of the spot", False, (x, y))
if "Ilex Forest SUPER POTION" in results:
    sheet(results["Ilex Forest SUPER POTION"], OUT / "ilex_super_potion.png", "Johto SUPER POTION")
    s.check("contact sheet written", (OUT / "ilex_super_potion.png").exists(), OUT)

# ----------------------------------------------------------------------------------------------- ball: a 12-letter item
ball = None
for f in sorted((pathlib.Path(__file__).resolve().parents[4] / "data/maps/johto/r1").glob("*.asm")):
    txt = f.read_text()
    m = re.search(r"^\s*johto_map_header (\w+), (\w+),", txt, re.M)
    for line in txt.splitlines():
        if m and "OBJECTTYPE_ITEMBALL" in line:
            a = [v.strip() for v in line.split(";")[0].split(",")]
            it = re.search(rf"^{a[11]}:\n\s*itemball (SUPER_POTION|HYPER_POTION|MAX_REPEL|MAX_ETHER|MAX_ELIXER|FULL_RESTORE)\b", txt, re.M)
            if it and ball is None:
                ball = (f.stem, m.group(2), int(a[0].split()[-1]), int(a[1]), it.group(1))
s.check("a Johto item ball of a long name exists", ball is not None, ball)
if ball:
    stem, const, bx, by, item = ball
    name = item_name(gx, item)
    for (dx, dy), face in FACE.items():
        s.warp(const, arrive=(bx + dx, by + dy))
        if gx.pos() != (bx + dx, by + dy):
            continue
        s.stand(bx + dx, by + dy, face)
        fr = Frames(gx, name)
        run_box(gx, fr, active=s.active)
        fr.stop()
        if fr.boxed == 0:
            continue
        s.check(f"ball {stem} {item}: no cut name and complete borders on every frame", not fr.bad, fr.bad[:3])
        s.check(f"ball {stem}: 'reçoit' box names {name} whole", any(name in "".join(t) and "reçoit" in "".join(t) for _, t in fr.rows), fr.text())
        break
gx.close()

# ----------------------------------------------------------------------------------------------- Kanto: Route 10
k = GX("b12p2_hidden_long_names_kanto")
k.boot_debug()
k.encounters = False
C = k.const
m = C("ROUTE_10")
k.w8("hWarpDestinationMap", m)
k.w8("wDestinationWarpID", 1)
k.set_bit("wStatusFlags3", C("BIT_WARP_FROM_CUR_SCRIPT"))
k.wait_until(lambda: k.cur_map() == m, 900)
k.wait_ready(extra=40)
k.tick(30)
k.w8("wXCoord", 9)  # the hidden SUPER POTION is at (9, 17): in front of the player standing at (9, 18), facing up
k.w8("wYCoord", 18)
k.w8("wSpritePlayerStateData1FacingDirection", 4)
name = item_name(k, "SUPER_POTION")
fr = Frames(k, name)
run_box(k, fr)
fr.stop()
check_case(s, "Kanto Route 10 SUPER POTION", name, fr, "!", bag_box=False) if fr.boxed else s.check("Kanto: a box opened", False, fr.text())
k.close()
print("PASS" if s.ok else "FAIL")
raise SystemExit(0 if s.ok else 1)
