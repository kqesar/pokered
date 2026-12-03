"""Helpers shared by the held-item tests of tools/gx/tests/held-items/b96_*.py (B9.6, docs/held-items-ui.md).

The Pokémon menu (START > POKéMON, then A on a Pokémon) and its OBJET submenu are driven through the real screens; the
bag, the party and the held bytes are read and written in RAM. `Sheet` builds the contact sheet that the UI tests save
and that the author looks at."""
import sys
import pathlib

from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import PROMPT

MENU, YESNO, PARTY, LIST = "HandleMenuInput", "DisplayTwoOptionMenu", "DisplayPartyMenu", "DisplayListMenuID"
PARTY_LEN = 44
BOX_LEN = 33


# ------------------------------------------------------------------ RAM
def watch(gx):
    gx.watch(MENU, YESNO, PARTY, LIST)


def item_of(gx, slot, where="party"):
    """The held byte of a party or box Pokémon (the box of the current PC box)."""
    size, base = (PARTY_LEN, "wPartyMon1") if where == "party" else (BOX_LEN, "wBoxMon1")
    return gx.r8(base, slot * size + gx.const("MON_ITEM"))


def set_item(gx, slot, item, where="party"):
    size, base = (PARTY_LEN, "wPartyMon1") if where == "party" else (BOX_LEN, "wBoxMon1")
    value = item if isinstance(item, int) else (gx.const(item) if item else 0)
    gx.w8(base, value, slot * size + gx.const("MON_ITEM"))


def bag(gx):
    """[(item id, quantity)] of the bag."""
    return [(gx.r8("wBagItems", 2 * i), gx.r8("wBagItems", 2 * i + 1)) for i in range(gx.r8("wNumBagItems"))]


def set_bag(gx, items):
    """Replace the bag: items = [(name, quantity)]."""
    gx.w8("wNumBagItems", 0)
    gx.w8("wBagItems", 0xFF)
    for name, qty in items:
        gx.give_item(name, qty)


def qty(gx, item):
    c = gx.const(item) if isinstance(item, str) else item
    return sum(q for i, q in bag(gx) if i == c)


def set_nick(gx, slot, name):
    for k, ch in enumerate(name + "@"):
        gx.w8("wPartyMonNicks", 0x50 if ch == "@" else 0x80 + ord(ch) - ord("A"), slot * 11 + k)


def set_moves(gx, slot, moves):
    for k in range(4):
        gx.w8("wPartyMon1Moves", gx.const(moves[k]) if k < len(moves) else 0, slot * PARTY_LEN + k)


# ------------------------------------------------------------------ screens
def textbox(gx):
    """The text of the dialogue box (rows 14 and 16)."""
    return " ".join(t for t in (gx.screen_text(1, y, 18).strip() for y in (14, 16)) if t)


def open_party(gx):
    """START > POKéMON, until the party menu waits for a Pokémon."""
    n = gx.hits[PARTY]
    gx.start_menu("POKéMON")
    gx.until(lambda: gx.hits[PARTY] > n, None, max_frames=900)
    gx.until_called(MENU, None, max_frames=300)
    gx.tick(25)


def choose_mon(gx, slot):
    """In the party menu: A on `slot`; the Pokémon menu takes input."""
    gx.menu_select(slot)
    gx.press("a")
    gx.until_called(MENU, None, max_frames=300)
    gx.tick(20)


def entry_names(gx):
    """The entries of the menu box drawn on the right (the Pokémon menu, then the OBJET one), top to bottom: the box starts
    at column 11 (10 for the OBJET one), its names two columns further."""
    top = bottom = None
    for r in range(18):
        edge = gx.screen_text(10, r, 3)
        if edge[:2] == "┌─" or edge[1:] == "┌─":
            top = r
        elif edge[:2] == "└─" or edge[1:] == "└─":
            bottom = r
    if top is None or bottom is None:
        return []
    names = [gx.screen_text(11, r, 9).replace("▶", " ").replace("│", " ").strip() for r in range(top + 1, bottom)]
    return [n for n in names if n]


def pick_entry(gx, label):
    """Move the cursor of the menu on screen to the entry `label` and press A."""
    names = entry_names(gx)
    assert label in names, f"{label} not in {names}"
    gx.menu_select(names.index(label))
    gx.press("a")


def marks(gx):
    """The hit counters to give play(): take them BEFORE the key press that starts what play() follows."""
    return gx.hits[PARTY], gx.hits[YESNO], gx.hits[LIST]


def play(gx, answers=(), max_frames=5000, shots=None, sheet=None, since=None, stop_on_party=True):
    """After a choice in the Pokémon menu, play what follows: A at every text wait, `answers` ("yes" / "no" / "b") at each YES/NO box,
    and the bag screen B'd away unless an answer is ("bag", index) (the list menu is driven to that index and A pressed). Stops when the
    party menu is drawn again. Returns the texts shown, in order. `shots`: {text: label}: a capture once the text is written (the
    key "@bag": the bag screen, before the pick); `since`: marks() taken before the key press; `sheet`: the Sheet that gets the same screens."""
    answers = list(answers)
    n_party, n_yes, n_list = since or marks(gx)
    texts = []
    for _ in range(max_frames):
        gx.tick()
        t = textbox(gx)
        if t and (not texts or texts[-1] != t):
            texts.append(t)
            for key, label in list((shots or {}).items()):
                if key in t:
                    del shots[key]
                    for _ in range(90):
                        gx.tick()
                        if "▼" in gx.screen_text(18, 16, 1) or "▼" in gx.screen_text(18, 17, 1):
                            break
                    gx.tick(10)
                    gx.snap(label)
                    if sheet:
                        sheet.shot(label)
        if gx.hits[PARTY] > n_party and stop_on_party:
            gx.until_called(MENU, None, max_frames=300)
            gx.tick(20)
            return texts
        if gx.hits[LIST] > n_list:
            n_list = gx.hits[LIST]
            gx.until_called(MENU, None, max_frames=300)
            gx.tick(20)
            a = answers.pop(0) if answers else None
            if isinstance(a, tuple) and a[0] == "bag":
                if shots and "@bag" in shots:
                    label = shots.pop("@bag")
                    gx.snap(label)
                    if sheet:
                        sheet.shot(label)
                gx.list_select(a[1])
                gx.press("a")
            else:
                gx.press("b")
            continue
        if gx.hits[YESNO] > n_yes:
            n_yes = gx.hits[YESNO]
            gx.tick(30)
            a = answers.pop(0) if answers else "no"
            if a == "b":
                gx.press("b")           # B at the YES / NO box: the same as NO
                continue
            if a == "no":
                gx.press("down", after=6)
            gx.press("a")
            continue
        if gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
    return texts


def close_menus(gx):
    for _ in range(3):
        gx.press("b", after=25)
    gx.settle()


# ------------------------------------------------------------------ contact sheet
class Sheet:
    """Screens of 160x144 at x2, three to a row, each with a one-line label. `shot` keeps the screen as it is; `save` writes
    the sheet (and nothing else): the author reads it."""

    def __init__(self, gx):
        self.gx = gx
        self.tiles = []

    def shot(self, label):
        self.tiles.append((label, self.gx.pb.screen.image.convert("RGB").copy()))

    def save(self, path, cols=3, scale=2):
        w, h = 160 * scale, 144 * scale
        rows = (len(self.tiles) + cols - 1) // cols
        img = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + 20) + 6), (40, 40, 48))
        d = ImageDraw.Draw(img)
        for i, (label, im) in enumerate(self.tiles):
            x, y = 6 + (i % cols) * (w + 6), 6 + (i // cols) * (h + 20)
            img.paste(im.resize((w, h), Image.NEAREST), (x, y))
            d.text((x, y + h + 3), label[:52], fill=(235, 235, 235))
        path = pathlib.Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        img.save(path)
        return path
