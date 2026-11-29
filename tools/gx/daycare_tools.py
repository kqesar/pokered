"""Helpers shared by the Day Care tests of tools/gx/tests/breeding/b65_*.py (B6.5, docs/breeding.md).

The two keepers of the Day Care (the gentleman, slot 1 in WRAM; the old woman, slot 2 in the SRAM
play copy of the GX extension block) run the same code, so the tests drive both through the real
scripts and compare the two slots with the same readers."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from harness import PROMPT

YESNO, MENU, PARTY, LEARN = "DisplayTwoOptionMenu", "HandleMenuInput", "DisplayPartyMenu", "LearnMove"
SLOT_SIZE = 56
# the cell in front of each keeper (they sit at (2, 3) and (5, 3)), and the direction to face
KEEPER = {"gentleman": ((2, 2), "down"), "granny": ((5, 2), "down")}
# the old man of Route 5 (B6.6) stands at (11, 22), next to the door (10, 21): talked to from the cell left of him
OUTSIDE = {"oldman": ((10, 22), "right")}


def watch(gx):
    gx.watch(YESNO, MENU, PARTY, LEARN)


def enter(gx):
    """Debug ROM: into the Day Care room (Pallet Town to the Route 5 Day Care), settled at the door."""
    x, y = gx.warp_door(0, "DAYCARE", 1)
    gx.walk_to(x, y)
    gx.wait_ready(extra=30)


def go_outside(gx):
    """From the room to Route 5, on the cell in front of the door (10, 22) (the exit leads to the map the player came from:
    the debug game came from Pallet Town, so the last map is set to Route 5)."""
    gx.w8("wLastMap", gx.const("ROUTE_5"))
    gx.walk_to(3, 6)
    gx.step("down")
    gx.tick(60)
    gx.wait_ready(extra=30)


def go_inside(gx):
    """From (10, 22) into the Day Care room, on its first cell."""
    gx.walk_to(10, 22)
    gx.step("up")
    gx.wait_ready(extra=30)


# ------------------------------------------------------------------ slots
def parse(raw, c):
    """A 56-byte slot (wDayCareInUse .. wDayCareMon) as a dict; c = gx.const."""
    s = raw[23:]
    off = lambda name: c(name)
    return {
        "raw": bytes(raw),
        "in_use": raw[0], "name": bytes(raw[1:12]), "ot": bytes(raw[12:23]),
        "species": s[off("MON_SPECIES")], "level": s[off("MON_BOX_LEVEL")],
        "exp": s[off("MON_EXP")] << 16 | s[off("MON_EXP") + 1] << 8 | s[off("MON_EXP") + 2],
        "moves": list(s[off("MON_MOVES"):off("MON_MOVES") + 4]),
        "happiness": s[off("MON_HAPPINESS")], "dvs": bytes(s[off("MON_DVS"):off("MON_DVS") + 2]),
    }


def same_but_exp(gx, a, b):
    """Two slot dumps equal except the experience (steps taken between two reads add some)."""
    e = 23 + gx.const("MON_EXP")
    return a[:e] == b[:e] and a[e + 3:] == b[e + 3:]


def slot1(gx):
    return parse(bytes(gx.mem(gx.addr("wDayCareInUse") + i) for i in range(SLOT_SIZE)), gx.const)


def slot2(gx):
    return parse(gx.sram(1, gx.addr("sGXDayCare2InUse"), SLOT_SIZE), gx.const)


def slot(gx, who):
    return slot1(gx) if who == "gentleman" else slot2(gx)


def set_slot_exp(gx, who, value):
    """Write the experience of the mon kept by `who` (slot 1: WRAM, slot 2: SRAM play copy)."""
    e = gx.const("MON_EXP")
    for i in range(3):
        b = value >> (16 - 8 * i) & 0xFF
        if who == "gentleman":
            gx.w8("wDayCareMon", b, e + i)
        else:
            gx.set_sram(1, gx.addr("sGXDayCare2Mon") + e + i, bytes([b]))


def money(gx):
    return int("".join(f"{gx.r8('wPlayerMoney', i):02x}" for i in range(3)))


def set_money(gx, n):
    for i, b in enumerate(bytes.fromhex(f"{n:06d}")):
        gx.w8("wPlayerMoney", b, i)


def party_names(gx):
    return [gx.species.get(gx.r8("wPartySpecies", i)) for i in range(gx.r8("wPartyCount"))]


# ------------------------------------------------------------------ conversation
def textbox(gx):
    """The text of the dialogue box, rows 14 and 16 (what the player reads)."""
    return " ".join(t for t in (gx.screen_text(1, y, 18).strip() for y in (14, 16)) if t)


def face(gx, who):
    (x, y), d = {**KEEPER, **OUTSIDE}[who]
    gx.walk_to(x, y)
    gx.press(d)


def converse(gx, who, answers=(), max_frames=7000, forget=2, snap=None, shots=None, learn_wait=True):
    """Talk to `who` and play the conversation. `answers` are consumed in order each time the game asks:
    "yes" / "no" for a YES/NO box, an int (party row) or None (B) for the party menu (a list: several
    picks in the same menu, e.g. [1, None] = an egg that is refused, then B). A "yes" followed by
    a move menu (a move to forget) picks `forget`. Returns every text the box showed, in order, and
    whether a yes/no box or the party menu was left unanswered (answers ran out: B / NO is pressed).
    `snap`: {n: label} takes a capture at the n-th question (before answering); `shots`: {text: label}
    takes one the first time the box shows a text that contains `text` (once it is written).
    learn_wait=False: after a "yes", do not wait 200 frames for the move menu of a withdrawal (it would hide the texts)."""
    answers = list(answers)
    face(gx, who)
    gx.press("a", after=20)
    texts, asked, calm, pending, picked_at = [], 0, 0, [], 0
    yn, pm, lr = gx.hits[YESNO], gx.hits[PARTY], gx.hits[LEARN]
    for _ in range(max_frames):
        gx.tick()
        t = textbox(gx)
        if t and (not texts or texts[-1] != t):
            texts.append(t)
            for key, label in list((shots or {}).items()):
                if key in t:
                    del shots[key]
                    for _ in range(90):          # let the text be written to its end
                        gx.tick()
                        if "▼" in gx.screen_text(18, 16, 1) or "▼" in gx.screen_text(18, 17, 1):
                            break
                    gx.tick(10)
                    gx.snap(label)
        if gx.hits[YESNO] > yn:
            yn = gx.hits[YESNO]
            gx.tick(30)
            if snap and asked in snap:
                gx.snap(snap[asked])
            asked += 1
            a = answers.pop(0) if answers else "no"
            if a == "no":
                gx.press("down", after=6)
            gx.press("a")
            if a == "yes" and learn_wait and gx.until_called(MENU, None, max_frames=200, gap=0) and gx.hits[LEARN] > lr:
                lr = gx.hits[LEARN]
                gx.menu_select(forget)
                gx.press("a")
            calm = 0
        elif gx.hits[PARTY] > pm:
            pm = gx.hits[PARTY]
            gx.until_called(MENU, None, max_frames=120)
            gx.tick(20)
            if snap and asked in snap:
                gx.snap(snap[asked])
            asked += 1
            a = answers.pop(0) if answers else None
            picks = list(a) if isinstance(a, (list, tuple)) else [a]
            a, pending = picks[0], picks[1:]   # several picks: a refused one (an egg) leaves the menu open
            if a is None:
                gx.press("b")
            else:
                gx.menu_select(a)
                gx.press("a")
            picked_at = len(texts)
            calm = 0
        elif pending and len(texts) > picked_at and "Sélectionnez" in t:
            # the refusal was read and the party menu is back (it is not redrawn: no hook to wait for)
            gx.tick(20)
            a, pending = pending[0], pending[1:]
            if a is None:
                gx.press("b")
            else:
                gx.menu_select(a)
                gx.press("a")
            picked_at = len(texts)
            calm = 0
        elif gx.hits[PROMPT] > gx._prompts_done:
            gx.tick(6)
            gx.press("a", after=0)
            calm = 0
        elif gx.ready():
            calm += 1
            if calm >= 60:
                break
        else:
            calm = 0
    return texts


def joined(texts):
    return " | ".join(texts)
