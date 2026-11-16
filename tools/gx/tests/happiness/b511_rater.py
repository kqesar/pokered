"""B5.11: the happiness rater of the Vermilion Pokémon Fan Club, through the real
dialogue (video-less, captures per tier in ~/Images/pokemon-gx-tests/happiness/).
Crystal's six tiers at 0 / 49 / 50 / 99 / 100 / 149 / 150 / 199 / 200 / 249 / 250 / 255,
the first Pokémon is the one rated (a different value in the second slot), its nickname
is in the intro, nothing changes (happiness, money, party), a second talk gives the same
answer, the NPC is where the map says and does not block the door."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX
import happiness_tools as H

gx = GX("b511_rater")
gx.boot_debug()
gx.encounters = False
check, verdict = H.checker()

TIER_TEXT = [
    "Il n'a pas l'air",                  # 0: below 50
    "Tu devrais mieux",                  # 1: 50-99
    "Il est plutôt",                     # 2: 100-149
    "Il est amical",                     # 3: 150-199
    "J'ai le sentiment",                 # 4: 200-249
    "Il a l'air vrai-",                  # 5: 250 and more
]
CAPTURE = {0, 49, 100, 150, 200, 255}

check("the Fan Club is one door from Vermilion", H.enter(gx, "POKEMON_FAN_CLUB", 1), gx.cur_map())
# the object table of the map: 7 objects, the last one at (4, 5) (stored +4)
n_obj = gx.r8("wNumSprites")
check("the map has 7 NPCs", n_obj == 7, n_obj)
rater = (gx.r8("wSprite07StateData2MapY"), gx.r8("wSprite07StateData2MapX"))
check("object 7 at map cell (4, 5) (+4)", rater == (5 + 4, 4 + 4), rater)
check("object 7 is the middle-aged woman sprite",
      gx.r8("wSprite07StateData1PictureID") == gx.const("SPRITE_MIDDLE_AGED_WOMAN"))
gx.walk_to(4, 6)
check("the cell below her is reachable from the door", gx.pos() == (4, 6), gx.pos())

money_before = H.money(gx)
party_before = H.save_party(gx)
H.set_all_happy(gx, 128)
gx.snap("0_fan_club")
for value in (0, 49, 50, 99, 100, 149, 150, 199, 200, 249, 250, 255):
    tier = sum(value >= t for t in (50, 100, 150, 200, 250))
    H.set_happy(gx, 0, value)
    H.set_happy(gx, 1, 255 - value)           # the second mon must not matter
    gx.press("up", after=8)
    gx.press("a", after=30)
    d = H.Dialog(gx).run(snap_prefix=f"rate_{value:03d}" if value in CAPTURE else None)
    text = d.text
    check(f"happiness {value}: tier {tier} text ({TIER_TEXT[tier]!r})", TIER_TEXT[tier] in text, text[-90:])
    other = [t for i, t in enumerate(TIER_TEXT) if i != tier and t in text]
    check(f"happiness {value}: no other tier's text", not other, other)
    check(f"happiness {value}: intro names the first mon", "Si tu traites bien" in text and "Oh? Voyons ton" in text)
    check(f"happiness {value}: the mon's nickname is read out", "MEWTWO" in text, d.pages[3:4])
    check(f"happiness {value}: nothing changed", H.happy(gx, 0) == value and H.happy(gx, 1) == 255 - value
          and H.money(gx) == money_before)
    gx.settle(stable=10)

# the same question again: same answer (no daily limit on the rater)
H.set_happy(gx, 0, 220)
for _ in range(2):
    gx.press("up", after=8)
    gx.press("a", after=30)
    d = H.Dialog(gx).run()
    check("asked twice in a row: same tier-4 answer", TIER_TEXT[4] in d.text)
    gx.settle(stable=10)

# the first mon is the one rated when the party is reordered
H.swap_party(gx, 0, 3)
H.set_happy(gx, 0, 10)
H.set_happy(gx, 3, 250)
gx.press("up", after=8)
gx.press("a", after=30)
d = H.Dialog(gx).run()
check("after a swap, slot 1 (10) is rated: tier 0, not the 250 now in slot 4",
      TIER_TEXT[0] in d.text and TIER_TEXT[5] not in d.text, d.text[-60:])
check("the party size is unchanged", gx.r8("wPartyCount") == party_before[0], gx.r8("wPartyCount"))

# a walk to the door and the other NPCs still talk (the new one did not shift their texts)
gx.settle(stable=10)
gx.walk_to(6, 5)
gx.press("up", after=8)           # the Pikachu (6, 4): cry and text of the club
gx.press("a", after=30)
d = H.Dialog(gx).run()
check("the club's other NPCs keep their texts (Pikachu fan / Pikachu at (6, 3) and (6, 4))",
      d.pages and "PIKACHU" in d.text.upper(), d.text[:80])

gx.close()
ok = verdict()
sys.exit(0 if ok else 1)
