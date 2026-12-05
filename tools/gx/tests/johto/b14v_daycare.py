"""Lot 14v, Day Care family: `special DayCareLady` and `special DayCareMan` run GX's Day Care keepers (the Granny's and the Gentleman's
dialogue of scripts/Daycare.asm) in Crystal's Day Care house on Route 34, and `special GiveOddEgg` gives the Odd Egg
(docs/script-vm.md "Lot 14v").

The lady: the intro, NO ends it. The man, the first time: the Odd Egg (an egg of a baby Pokemon joins the party), once."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

s = Session("b14v_daycare")
gx = s.gx
C = s.C
check = s.check

gx.set_event("EVENT_DAY_CARE_MAN_IN_DAY_CARE", False)  # the man stands in the house (objects are placed at the map load)
s.warp("DAY_CARE", arrive=(3, 5))
gx.w8("wPartyCount", 3)
gx.w8("wPartySpecies", 0xFF, 3)
gx.tick(30)

# ---------------------------------------------------------------- the lady (5, 3), facing left: GX's keeper asks whether to keep a Pokemon
def meet(npc):
    """Stand on a cell next to the object that can be reached, facing it, and press A."""
    nx, ny = s.sprite_xy(npc)
    for dx, dy, face in ((-1, 0, "right"), (1, 0, "left"), (0, 1, "up"), (0, -1, "down")):
        if s.stand(nx + dx, ny + dy, face):
            s.press("a")
            return True
    return False


check("the lady can be reached", meet(2), s.sprite_xy(2))
gx.tick(90)
check("the lady talks: GX's Day Care dialogue is on screen", s.active() and gx.screen_text(1, 14, 18).strip() != "", s.screen(range(12, 18)))
s.snap("daycare_lady")
for _ in range(8):  # the question: NO (B)
    if not s.active():
        break
    gx.press("b", hold=3, after=24)
s.finish()
check("B ends it: the script is over and the party is as it was", not s.active() and gx.r8("wPartyCount") == 3, gx.r8("wPartyCount"))

# ---------------------------------------------------------------- the man (2, 3), facing right: the Odd Egg, once
check("the man can be reached", meet(1), s.sprite_xy(1))
for _ in range(30):
    if gx.r8("wPartyCount") == 4 or not s.active():
        break
    gx.press("a", hold=3, after=24)
s.finish()
last = gx.r8("wPartyCount") - 1
sp = gx.mem(gx.mon_addr(last)) | gx.mem(gx.mon_addr(last) + C("MON_SPECIES_HI")) << 8
check("the man gives the Odd Egg: a fourth member, an egg of a baby Pokemon",
      gx.r8("wPartyCount") == 4 and gx.r8("wPartySpecies", last) == C("EGG")
      and sp in [C(x) for x in ("PICHU", "CLEFFA", "IGGLYBUFF", "SMOOCHUM", "MAGBY", "ELEKID", "TYROGUE")], (gx.r8("wPartyCount"), hex(sp)))
check("EVENT_GOT_ODD_EGG is set", gx.event("EVENT_GOT_ODD_EGG"), "")
meet(1)
gx.tick(90)
for _ in range(8):
    if not s.active():
        break
    gx.press("b", hold=3, after=24)
s.finish()
check("a second time he does not give another egg (his own dialogue)", gx.r8("wPartyCount") == 4, gx.r8("wPartyCount"))

s.done()
