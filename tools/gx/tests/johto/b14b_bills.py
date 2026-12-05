"""Lot 14b: Bill's family in Goldenrod, as in Crystal, on the real converted map, debug ROM.

Bill gives the EEVEE of level 20 once (`givepoke` of a Johto-numbered species word, the yes/no, the party-full branch); his mother and
sister speak. Nothing of the party is lost, a second talk gives nothing."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14b_session import StorySession, words  # noqa: E402

s = StorySession("b14b_bills")
gx = s.gx
C = s.C
check = s.check

gx.set_event("EVENT_JOHTO_MET_BILL", False)  # Bill is at home until the player meets him elsewhere (Crystal)
s.warp("BILLS_FAMILYS_HOUSE")
objs = s.objects()
check("Bill's house: three people (Bill is object 1)", len(objs) == 3, objs)
full = words(s.talk_to(1)[0])
check("Bill: with a full party he says so and keeps the EEVEE", gx.r8("wPartyCount") == 6 and not s.ev("EVENT_GOT_EEVEE") and "Salut" in full, (gx.r8("wPartyCount"), full[-80:]))
gx.w8("wPartyCount", 5)  # room for one (the sixth slot is simply not counted)
gx.w8("wPartySpecies", 0xFF, 5)
n0 = gx.r8("wPartyCount")
texts, prob = s.talk_to(1)
t = words(texts)
check("Bill: the EEVEE is offered in French and given", prob is None and gx.r8("wPartyCount") == n0 + 1 and s.ev("EVENT_GOT_EEVEE"), t[:140])
last = gx.r8("wPartyCount") - 1
species = gx.r8("wPartySpecies", last) | 0
check("Bill: the new party member is EEVEE at level 20", species == C("EEVEE") and gx.r8("wPartyMon1Level", last * 44) == 20, (species, gx.r8("wPartyMon1Level", last * 44)))
texts, prob = s.talk_to(1)
check("Bill: a second talk gives nothing more", gx.r8("wPartyCount") == n0 + 1 and prob is None, words(texts)[:80])
for n in (2, 3):
    texts, prob = s.talk_to(n)
    check(f"Bill's family: person {n} says something in French and the player is free", prob is None and len(texts) >= 1, words(texts)[:80])
s.done()
