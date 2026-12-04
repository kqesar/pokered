"""Helpers of the Yellow tests (tools/gx/tests/yellow/byel_*.py, docs/yellow.md)."""
import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

# the cells of the places: where the object is, where to stand to talk to it, which way to face
FOREST = dict(map="VIRIDIAN_FOREST", warp=2, yellow=(26, 13), talk=(25, 13), face="right")
QUAY = dict(map="VERMILION_CITY", warp=8, yellow=(30, 27), guru=(31, 27), talk_yellow=(30, 26), talk_guru=(31, 26), face="down")
HOUSE = dict(map="VERMILION_OLD_ROD_HOUSE", warp=0, guru=(2, 4), talk=(2, 5), face="up")
PLATEAU = dict(map="INDIGO_PLATEAU", warp=0, yellow=(10, 7), talk=(9, 7), face="right")
MORNING, DAY, NIGHT = (7, 0), (12, 0), (21, 0)  # (hour, minute)


def goto(gx, map_name, warp=0):
    """Appear on a warp of the map, the way the map scripts of the game warp (no door to walk through)."""
    C = gx.const
    # a warp onto the map the player is on leaves the player where he is, and the first one from Pallet Town (the debug
    # ROM's start) keeps the start cell: go through another map first
    if map_name != "REDS_HOUSE_1F" and gx.cur_map() in (C(map_name), C("PALLET_TOWN")):
        goto(gx, "REDS_HOUSE_1F", 0)
    gx.w8("hWarpDestinationMap", C(map_name))
    gx.w8("wDestinationWarpID", warp)
    gx.set_bit("wStatusFlags3", C("BIT_WARP_FROM_CUR_SCRIPT"))
    gx.wait_until(lambda: not gx.r8("wStatusFlags3") & 1 << C("BIT_WARP_FROM_CUR_SCRIPT"), 900)
    done = gx.wait_until(lambda: gx.cur_map() == C(map_name), 900)
    gx.wait_ready(extra=40)
    gx.tick(60)
    return done


def set_clock(gx, hm, day=3):
    """The game's own time at hour:minute (and the weekday of day `day`): a loaded save keeps the start time its player set,
    so the game shows the cartridge clock plus an offset, which is read back and removed (as the day-night tests do)."""
    gx.set_rtc(day, hm[0], hm[1])
    gx.tick(40)
    off = (gx.clock()[1] - hm[0]) % 24
    gx.set_rtc(day, (hm[0] - off) % 24, hm[1])
    gx.tick(150)
    assert gx.clock()[1] == hm[0], (gx.clock(), hm)


def fast_text(gx):
    gx.w8("wOptions", (gx.r8("wOptions") & 0xF8) | 1)


def box_open(gx):
    return gx.screen_text(0, 12, 1) == "┌" and gx.screen_text(19, 12, 1) == "┐"


def box_lines(gx):
    """The two lines of the text box (the wait marker removed)."""
    return tuple(gx.screen_text(1, r, 18).replace("▼", "").strip() for r in (14, 16))


def box_text(gx):
    return " ".join(box_lines(gx)).strip()


def menu_open(gx):
    return gx.screen_text(10, 0, 1) == "┌" and "SOIGNER" in gx.screen_text(12, 1, 7)


def yesno_open(gx):
    """The OUI / NON box of YesNoChoice."""
    return any("OUI" in gx.screen_text(0, r, 20) and "NON" in gx.screen_text(0, r + 2, 20) for r in range(18))


def menu_items(gx):
    return [t for t in (gx.screen_text(12, r, 7).strip() for r in range(1, 6)) if t and t[0].isalpha()]


def stable_text(gx, frames=10, limit=300):
    """Waits until the text of the box has stopped changing, and returns its two lines."""
    last, n = None, 0
    for _ in range(limit):
        cur = box_lines(gx) if box_open(gx) else ("", "")
        n = n + 1 if cur == last else 0
        if n >= frames:
            return cur
        last = cur
        gx.tick(1)
    return last or ("", "")


def pages(gx, until=None, max_frames=9000, idle=240):
    """The text the box shows, one entry per wait of the text engine: the two lines (complete) when the box has not changed
    for 60 frames, then A is pressed (a text scrolls on A, one line at a time). Stops when `until(gx)` is true (a menu, a
    yes / no box, a battle...: the lines on screen are kept) or when the box has stayed closed for `idle` frames (a fade, a
    jingle and a walk happen while it is closed)."""
    out, last, run, closed = [], None, 0, 0
    for _ in range(max_frames):
        if until and until(gx):
            cur = box_lines(gx)
            if box_open(gx) and cur != ("", "") and (not out or out[-1] != cur):
                out.append(cur)
            break
        if box_open(gx):
            closed = 0
            cur = box_lines(gx)
            run = run + 1 if cur == last else 1
            last = cur
            if run == 60:
                if cur != ("", "") and (not out or out[-1] != cur):
                    out.append(cur)
                gx.press("a", after=2)
                run = 0
        else:
            closed += 1
            run = 0
            if closed >= idle:
                break
        gx.tick(1)
    return out


def story(pgs):
    """The text of the waits as one string: a wait whose first line is the previous one's second is a scroll."""
    lines, prev = [], None
    for l1, l2 in pgs:
        if prev and l1 and l1 == prev[1]:
            if l2:
                lines.append(l2)
        else:
            lines += [l for l in (l1, l2) if l]
        prev = (l1, l2)
    return " ".join(lines)


def talk(gx, cell, face, until=None):
    """Walk to `cell`, face `face`, press A, and read the text (see pages)."""
    assert gx.walk_to(*cell), f"cannot walk to {cell}"
    gx.press(face, after=10)
    gx.press("a", after=10)
    return pages(gx, until)


def choose(gx, item):
    """On the menu of Yellow: the entry named `item` (cursor from the top), A."""
    names = menu_items(gx)
    i = names.index(item)
    for _ in range(i):
        gx.press("down", after=8)
    gx.press("a", after=12)


def text_has(pgs, *fragments):
    joined = story(pgs) if pgs and isinstance(pgs[0], tuple) else " | ".join(pgs)
    return all(f in joined for f in fragments)


def nature_names():
    """The 25 screen names of the natures (data/pokemon/natures.asm), in order."""
    return re.findall(r'dname "(\w+)"', (REPO / "data/pokemon/natures.asm").read_text())


def tier_texts():
    """The 6 happiness texts of the rater, tier 0 to 5, as one line each (the same text for the fragments)."""
    src = (REPO / "engine/events/happiness_events.asm").read_text()
    out = []
    for n in range(6):
        body = src.split(f"HappinessRaterTier{n}Text:")[1].split("done")[0]
        words = re.findall(r'"([^"]*)"', body)
        out.append(" ".join(w.strip() for w in words))
    return out


def decline_nickname(gx, pgs):
    """The party receives a gift with "Voulez-vous donner un surnom?": answer NON, and keep reading."""
    if not yesno_open(gx):
        return pgs
    gx.press("down", after=8)
    gx.press("a", after=12)
    return pgs + pages(gx)
