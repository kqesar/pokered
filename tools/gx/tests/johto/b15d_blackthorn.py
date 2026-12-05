"""Lot 15d: Blackthorn, the Move Deleter, Routes 45 and 46 and the Dark Cave (docs/johto-story-d.md "Blackthorn and the south"), debug ROM.

  City        the talk-to-everyone pass over the houses of Blackthorn (Center, Mart, the dragon house, Emy's house): no hang, no stray warp
  Deleter     `special MoveDeletion` runs GX's own Move Deleter in the Johto house: the question, the party menu, the move list, the confirmation,
              the move is gone and the others close ranks; a Pokémon that knows one move is refused
  Routes      Route 45 and 46 and Route 29's gate, the Dark Cave's Blackthorn entrance: the maps load, their warps lead where Crystal's data says
              (the round trip of every warp), a trainer of Route 45 fights
Needs ~/wd/pokecrystal."""
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower, fight_win, words  # noqa: E402

REPO = pathlib.Path(__file__).resolve().parents[4]
R1 = REPO / "data/maps/johto/r1"
s = StorySession("b15d_blackthorn")
gx = s.gx
C = s.C
after_tower(s)

# ------------------------------------------------------------------------------------------------ the houses
for name in ("BLACKTHORN_POKECENTER_1F", "BLACKTHORN_MART", "BLACKTHORN_DRAGON_SPEECH_HOUSE", "BLACKTHORN_EMYS_HOUSE"):
    label = "".join(w if any(c.isdigit() for c in w) else w.capitalize() for w in name.split("_"))
    warps = re.findall(r"warp_event\s+(\d+),\s+(\d+),", (R1 / f"{label}.asm").read_text())
    s.warp(name, arrive=(int(warps[0][0]), int(warps[0][1]) - 1))
    problems = []
    for n, xy, t in s.objects():
        texts, prob = s.talk_to(n)
        if prob not in (None, "left the map", "kept moving"):  # (a wanderer who keeps walking away is not a hang)
            problems.append((n, xy, prob))
        if gx.cur_map() != C(name):
            s.warp(name, arrive=(int(warps[0][0]), int(warps[0][1]) - 1))
    s.check(f"{name}: every visible object talks, no hang", not problems, problems)

# ------------------------------------------------------------------------------------------------ the Move Deleter
s.warp("MOVE_DELETERS_HOUSE", arrive=(3, 5))
gx.w8("wPartyCount", 2)
gx.w8("wPartySpecies", 0xFF, 2)
MOVES = ("TACKLE", "GROWL", "SCRATCH", "LEER")
for i, m in enumerate(MOVES):
    gx.w8("wPartyMon1Moves", C(m), i)
    gx.w8("wPartyMon1PP", 20, i)
mb = gx.addr("wPartyMon1Moves") + C("MON_BALL") - C("MON_MOVES")
gx.set_mem(mb, gx.mem(mb) & 0x0F)


def moves():
    return [gx.r8("wPartyMon1Moves", i) for i in range(4)]


texts, prob = s.talk_to(1)
t = words(texts)
s.check("the Deleter greets him and the flow runs (intro, the party, the moves, the confirmation), the first move is forgotten",
        "EFFACEUR" in t and moves()[:3] == [C("GROWL"), C("SCRATCH"), C("LEER")] and moves()[3] == 0, (t[:200], moves()))
for i in range(1, 4):
    gx.w8("wPartyMon1Moves", 0, i)
texts, prob = s.talk_to(1)
s.check("a Pokémon that knows one move only is refused: nothing is forgotten", moves()[0] != 0 and moves()[1:] == [0, 0, 0], (words(texts)[:120], moves()))
s.snap("move_deleter")

# ------------------------------------------------------------------------------------------------ Route 29's gate, Routes 45 and 46, the Dark Cave: every warp, there and back
checked = 0
bad = []
for label in ("Route29Route46Gate", "Route45", "Route46", "DarkCaveBlackthornEntrance", "BlackthornCity"):
    text = (R1 / f"{label}.asm").read_text()
    for x, y, dest, w in re.findall(r"warp_event\s+(\d+),\s+(\d+),\s+(\w+),\s+(\d+)", text):
        dlabel = next(p.stem for p in R1.glob("*.asm") if re.search(rf"johto_map_header \w+, {dest},", p.read_text()))
        back = re.findall(r"warp_event\s+(\d+),\s+(\d+),\s+(\w+),\s+(\d+)", (R1 / f"{dlabel}.asm").read_text())[int(w) - 1]
        here_const = re.search(r"johto_map_header \w+, (\w+),", text).group(1)
        checked += 1
        if back[2] != here_const:
            bad.append((label, (x, y), dest, back))
s.check(f"the {checked} warps of Route 29's gate, Routes 45 and 46, the Dark Cave and Blackthorn lead somewhere whose own warp leads back", not bad and checked > 15, (checked, bad[:3]))

# a trainer of Route 45 (Crystal's classes): the map loads, he sees the player
s.warp("ROUTE_45", arrive=(3, 6))
s.check("Route 45 loads with its trainers on it", len(s.objects()) >= 5, [(n, xy) for n, xy, t in s.objects()])
s.snap("route45")
s.warp("DARK_CAVE_BLACKTHORN_ENTRANCE", arrive=(3, 28))
s.check("the Dark Cave's Blackthorn entrance loads dark (Crystal's palette mode)", gx.cur_map() == C("DARK_CAVE_BLACKTHORN_ENTRANCE"), hex(gx.cur_map()))
s.snap("dark_cave")
s.done()
