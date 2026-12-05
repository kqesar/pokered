"""Lot 14v, party family: pokepic / closepokepic (+ givepoke) and giveegg, trade, checkpoke on the real converted maps (docs/script-vm.md "Lot 14v").

Elm's lab: the starter choice (the ball's picture pops up, B or A closes it, the yes/no, the Pokémon joins the party).
Violet Pokémon Center: Elm's aide hands out the egg (an egg in the party: the species list says EGG, HP 0, a hatch counter).
Violet, Kyle's house: the NPC trade (the dialogue, the party menu, the exchange; the trade is done once)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b14v_session import Session  # noqa: E402

s = Session("b14v_party")
gx = s.gx
C = s.C
check = s.check


def set_scene(slot_const, scene):
    s.gx.set_sram(1, C("GXJOHTO_PLAY") + 1 + C(slot_const), bytes([scene]))


def party_species(i):
    return gx.r8("wPartySpecies", i) | (gx.r8("wPartyMon1Species16Hi", i * 44) if False else 0)


# ------------------------------------------------------------------ Elm's lab: the starter choice
gx.set_sram(1, C("GXJOHTO_PLAY"), bytes([1]) + bytes(255))
set_scene("SCENE_SLOT_ELMS_LAB", C("SCENE_ELMSLAB_NOOP"))
s.warp("ELMS_LAB", arrive=(6, 5))
gx.w8("wPartyCount", 3)  # the debug party has six: room for the gift
gx.w8("wPartySpecies", 0xFF, 3)
s.stand(6, 4, "up")
gx.press("a", hold=3, after=30)
for _ in range(40):
    if s.on_screen("┌") and gx.screen_text(6, 4, 1) == "┌":
        break
    gx.tick(3)
gx.tick(40)
check("the picture pops up: the box corner at (6, 4)", gx.screen_text(6, 4, 1) == "┌", gx.screen_text(6, 4, 9))
s.snap("starter_pic")
for _ in range(8):  # A closes the pop-up (the waitbutton after the cry)
    gx.press("a", hold=3, after=30)
    gx.tick(30)
    if gx.screen_text(6, 4, 1) != "\u250c":
        break
gx.tick(60)
check("closepokepic: the pop-up is gone, the question is on screen", gx.screen_text(6, 4, 1) != "┌", s.screen(range(12, 18)))
gx.press("a", hold=3, after=30)  # yes
for _ in range(20):
    if not s.active():
        break
    txt = s.screen(range(12, 18))
    gx.press("b" if ("surnom" in txt.lower() or "SURNOM" in txt) else "a", hold=3, after=24)  # no nickname
check("the starter joined the party (slot 4)", gx.r8("wPartyCount") == 4, gx.r8("wPartyCount"))
m = gx.mon_addr(3)
species = gx.mem(m) | gx.mem(m + C("MON_SPECIES_HI")) << 8
check("and it is a Cyndaquil, level 5 (a species of 256 and above)",
      species == C("CYNDAQUIL") and gx.mem(m + C("MON_LEVEL")) == 5, (hex(species), gx.mem(m + C("MON_LEVEL"))))

s.finish()
gx.tick(60)

# ------------------------------------------------------------------ Violet Pokémon Center: Elm's aide gives the egg (giveegg)
gx.set_event("EVENT_ELMS_AIDE_IN_VIOLET_POKEMON_CENTER", False)  # the aide stands in the center (objects are placed at the map load)
s.warp("VIOLET_POKECENTER_1F", arrive=(4, 5))
gx.w8("wPartyCount", 3)
gx.w8("wPartySpecies", 0xFF, 3)
gx.tick(30)
s.stand(4, 4, "up")
s.press("a")
gx.tick(60)
for _ in range(10):
    if s.on_screen("OEUF") or not s.active():
        break
    gx.press("a", hold=3, after=24)
for _ in range(24):
    if gx.r8("wPartyCount") == 4 or not s.active():
        break
    gx.press("a", hold=3, after=24)
check("giveegg: the party has a fourth member", gx.r8("wPartyCount") == 4, gx.r8("wPartyCount"))
m = gx.mon_addr(3)
check("the species list says EGG, the struct keeps Togepi, 0 HP, a hatch counter",
      gx.r8("wPartySpecies", 3) == C("EGG") and (gx.mem(m) | gx.mem(m + C("MON_SPECIES_HI")) << 8) == C("TOGEPI")
      and gx.mem(m + C("MON_HP")) == 0 and gx.mem(m + C("MON_HP") + 1) == 0 and gx.mem(m + C("MON_HAPPINESS")) > 0,
      (hex(gx.r8("wPartySpecies", 3)), hex(gx.mem(m) | gx.mem(m + C("MON_SPECIES_HI")) << 8), gx.mem(m + C("MON_HAPPINESS"))))
s.finish()

# ------------------------------------------------------------------ Violet, Kyle's house: the NPC trade
s.warp("VIOLET_KYLES_HOUSE", arrive=(5, 5))
gx.w8("wPartyCount", 3)
gx.w8("wPartySpecies", 0xFF, 3)
m0 = gx.mon_addr(0)
gx.w8("wPartySpecies", C("BELLSPROUT"), 0)  # Kyle asks for a Bellsprout (his row: BELLSPROUT for ONIX)
gx.set_mem(m0, C("BELLSPROUT"))
gx.set_mem(m0 + C("MON_SPECIES_HI"), 0)
gx.tick(20)
kyle = 2  # VIOLETKYLESHOUSE_KYLE
# He wanders at random (Random is frame-timed, so where he is depends on the frame phase of the build: a change of timing, such as the
# interrupt windows of Region1VRAMCopy, put him out of the player's reach). Told to stay (movement byte 1 = STAY) once his step is done.
gx.w8("wSpriteStateData2", 0xFF, kyle * 16 + 6)
gx.wait_until(lambda: gx.r8("wSpriteStateData1", kyle * 16 + 1) in (1, 2), 60)
gx.tick(5)
kx, ky = s.sprite_xy(kyle)
for _ in range(12):  # he walks up and down his column: talk to him where he is
    kx, ky = s.sprite_xy(kyle)
    if s.stand(kx - 1, ky, "right"):
        break
s.press("a")
gx.tick(90)
check("Kyle's offer names the Pokémon: the dialogue is up", s.active(), s.screen(range(12, 18)))
for _ in range(260):  # A through the offer, the yes, the party menu (the first Pokémon), the trade animation, the thanks
    if not s.active():
        break
    gx.press("a", hold=3, after=24)
gx.tick(60)
last = gx.r8("wPartyCount") - 1  # the received Pokémon joins at the end of the party (the given one left its slot)
ml = gx.mon_addr(last)
check("the trade is done: the last party member is an Onix now, three members still", gx.r8("wPartyCount") == 3
      and (gx.mem(ml) | gx.mem(ml + C("MON_SPECIES_HI")) << 8) == C("ONIX") and gx.r8("wPartySpecies", last) == C("ONIX"),
      (hex(gx.r8("wPartySpecies", last)), gx.r8("wPartyCount")))
bank, row = gx.sym["JohtoTradeMons"]
want = bytes(gx.pb.memory[bank, row + 16 * 1 + 5 + i] for i in range(11))
nick = bytes(gx.mem(gx.addr("wPartyMonNicks") + 11 * last + i) for i in range(11))
check("with the nickname of the row (ROCKY)", nick == want, (nick.hex(), want.hex()))
check("the done flag of NPC_TRADE_KYLE (bit 1 of wGXJohtoTrades) is set, the others are clear", gx.r8("wGXJohtoTrades") == 2, gx.r8("wGXJohtoTrades"))
check("the Kanto flags did not move", gx.r8("wCompletedInGameTradeFlags") == 0 and gx.r8("wCompletedInGameTradeFlags", 1) == 0, "")
check("the script is over", not s.active())
# a second time: the after-trade text only, no party menu
# Kyle walks about (a random walk: where he is when A is pressed depends on the sub-frame phase of the run): stand left of him
# where he is now, and again if he stepped away meanwhile
for _ in range(6):
    kx, ky = s.sprite_xy(kyle)
    s.stand(kx - 1, ky, "right")
    if s.sprite_xy(kyle) == (kx, ky) and gx.pos() == (kx - 1, ky):
        break
s.press("a")
gx.tick(90)
check("Kyle talks again: the after-trade text, the offer is not repeated", s.active() and not s.on_screen("CHETIFLOR"), s.screen(range(12, 18)))
s.finish()
check("and nothing was traded again", gx.r8("wGXJohtoTrades") == 2 and gx.r8("wPartySpecies", last) == C("ONIX"), "")

s.done()
