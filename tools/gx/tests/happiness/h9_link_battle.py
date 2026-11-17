"""ChangeHappiness does nothing during a link battle (Crystal reloads the party saved
before the link afterwards, which discards the change) and works again in every other
link state."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("h9_link_battle")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()

battling = C("LINK_STATE_BATTLING")
check("LINK_STATE_BATTLING is 4", battling == 4, battling)

# every event, at the three bands, in a link battle: nothing moves
gx.w8("wLinkState", battling)
for event in H.HAPPINESS:
    for value in H.BANDS:
        H.set_all_happy(gx, 33)
        H.set_happy(gx, 2, value)
        H.change(gx, 2, event)
        check(f"link battle, {event} at {value}: unchanged", H.happy(gx, 2) == value, H.happy(gx, 2))

# the battle mon's copy is left alone too
gx.w8("wIsInBattle", 2)
gx.w8("wPlayerMonNumber", 2)
gx.w8("wBattleMonHappiness", 0xEE)
H.set_happy(gx, 2, 150)
H.change(gx, 2, "HAPPINESS_GAINLEVEL")
check("link battle: the battle mon's copy untouched", gx.r8("wBattleMonHappiness") == 0xEE, gx.r8("wBattleMonHappiness"))
gx.w8("wIsInBattle", 0)

# every other link state, and no link at all: the change applies
for state in range(0, 8):
    if state == battling:
        continue
    gx.w8("wLinkState", state)
    H.set_happy(gx, 2, 150)
    H.change(gx, 2, "HAPPINESS_GAINLEVEL")
    check(f"link state {state}: changed", H.happy(gx, 2) == H.expected("HAPPINESS_GAINLEVEL", 150), H.happy(gx, 2))

# the callers: the faint and gym hooks do nothing in a link battle, work after it
gx.w8("wLinkState", battling)
H.set_all_happy(gx, 50)
gx.w8("wTrainerClass", C("BROCK"))
gx.call("HappinessGymBattle")
check("link battle: the gym hook gives nothing", H.all_happy(gx) == [50] * gx.r8("wPartyCount"), H.all_happy(gx))
gx.w8("wLinkState", 0)
gx.call("HappinessGymBattle")
check("after the link: the gym hook works", H.all_happy(gx)[0] == 53, H.all_happy(gx))

gx.close()
ok = verdict()
