"""B5.11: A in front of the follower gives a remark by its happiness, the rater's six
tiers: below 50 / 100 / 150 / 200 / 250 and the rest, at every edge (0, 49, 50, 99,
100, 149, 150, 199, 200, 249, 250, 255). The text is read off the screen (first line
with the lead's nickname, the other lines), the cry still plays, the text box closes
and the player stays where they are, a different lead (swapped party) speaks for itself.
Captures per tier in ~/Images/pokemon-gx-tests/follower/."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, PROMPT
import happiness_tools as H

gx = GX("b511_follower_talk")
gx.boot_debug()
gx.encounters = False
C = gx.const
check, verdict = H.checker()
gx.watch("PlayCry")

TEXT = [   # per tier: (end of the first line, the lines after it)
    (" te suit", ["à regret."]),
    (" te suit", ["sans trop d'envie."]),
    (" marche", ["tranquillement", "derrière toi."]),
    (" est", ["content de", "marcher avec toi!"]),
    (" est", ["ravi de marcher", "avec toi!"]),
    (" t'adore!", ["Il ne te quitte", "pas d'une semelle!"]),
]


def remove_npcs():
    for i in range(15):
        gx.w8("wSprite01StateData1PictureID", 0, 16 * i)


def turn_in_place(direction, facing):
    """Gen 1 turns the player without a step when a new direction is held for one
    loop iteration only: short taps until the player faces `facing` in place."""
    start = gx.pos()
    if gx.r8("wSpritePlayerStateData1FacingDirection") == C(facing):
        return True                       # a tap now would walk (and swap places)
    for frames in (1, 2, 1, 2, 1, 2):
        gx.pb.button_press(direction)
        gx.tick(frames)
        gx.pb.button_release(direction)
        gx.tick(20)
        if gx.pos() != start:
            return False
        if gx.r8("wSpritePlayerStateData1FacingDirection") == C(facing):
            return True
    return False


def follower_cell():
    return gx.r8("wFollowerX"), gx.r8("wFollowerY")


def open_spot(radius=1):
    grid = gx._walk_grid()
    warps = {(gx.r8("wWarpEntries", 4 * i + 1), gx.r8("wWarpEntries", 4 * i)) for i in range(gx.r8("wNumberOfWarps"))}
    for (x, y) in sorted(grid, key=lambda c: (abs(c[0] - gx.pos()[0]) + abs(c[1] - gx.pos()[1]))):
        cells = [(x + i, y + j) for i in range(-radius, radius + 1) for j in range(-radius, radius + 1)]
        if all(grid.get(c) and c not in warps for c in cells):
            return x, y
    return None


def lines():
    return [gx.screen_text(1, r, 18).rstrip() for r in (14, 16)]


def facing_follower():
    return turn_in_place("right", "SPRITE_FACING_RIGHT")


gx.settle()
remove_npcs()
spot = open_spot()
gx.walk_to(*spot)
gx.settle()
gx.walk_to(spot[0] + 1, spot[1])
gx.step("left")
gx.settle()                                         # the follower is now on the right
check("turned towards the follower in place", facing_follower()
      and follower_cell() == (gx.pos()[0] + 1, gx.pos()[1]), (gx.pos(), follower_cell()))

for value in (0, 49, 50, 99, 100, 149, 150, 199, 200, 249, 250, 255):
    tier = sum(value >= t for t in (50, 100, 150, 200, 250))
    H.set_happy(gx, 0, value)
    first_end, rest = TEXT[tier]
    start, cries = gx.pos(), gx.hits["PlayCry"]
    gx.press("a")
    gx.until(lambda: rest[0] in lines()[1], None, max_frames=400)
    gx.tick(10)
    l1, l2 = lines()
    if value in (0, 49, 50, 100, 150, 200, 249, 255):
        gx.snap(f"talk_{value:03d}")
    check(f"happiness {value}: tier {tier}, first line '<nickname>{first_end}'",
          l1.endswith(first_end) and len(l1) > len(first_end), l1)
    check(f"  second line {rest[0]!r}", l2.startswith(rest[0]), l2)
    check("  the cry played", gx.hits["PlayCry"] == cries + 1, gx.hits["PlayCry"] - cries)
    others = [t for i, (_, r) in enumerate(TEXT) if i != tier for t in r if t not in rest and t == l2]
    check("  not another tier's second line", not others, others)
    for want in rest[1:]:
        gx.a_until(lambda: want in " ".join(lines()), 4, gap=30)
        check(f"  next page has {want!r}", want in " ".join(lines()), lines())
    gx.a_until(gx.ready, 6, gap=40)
    gx.settle(stable=10)
    check("  text closed, player not moved", gx.ready() and gx.pos() == start, gx.pos())
    facing_follower()

# another lead speaks for itself, with its own happiness
H.swap_party(gx, 0, 2)
H.set_happy(gx, 0, 30)
H.set_happy(gx, 2, 255)
gx.wait_until(lambda: gx.r8("wFollowerTilesSpecies") == gx.r8("wPartySpecies"), 300)
gx.settle()
facing_follower()
gx.press("a")
gx.until(lambda: "à regret" in lines()[1], None, max_frames=400)
check("after a swap the new lead (30) answers with the tier-0 text, not the 255 now in slot 3",
      "à regret" in lines()[1], lines())
gx.snap("talk_new_lead")

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
