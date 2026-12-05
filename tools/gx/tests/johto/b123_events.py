"""B12.3 (events): a Johto map's events block (docs/johto-map-header-v2.md 6-9, docs/script-vm.md "Lot 12.3"), debug ROM, on the debug
maps GxjTestA (an object of every kind) and GxjTestB.

  pass       the 8-byte extensions land in the saved sprite state: type, palette nibble, radius, movement kind, the trainer's class and
             party in wMapSpriteExtraData; objects hidden by their event flag, by the time of day; the hidden bit only changes by
             appear / disappear (never tested live)
  talk       a script object (it turns to the player only on faceplayer), an item ball (the bag, the object goes), a bag too full
             for it, a trainer (seen text, the battle with its class and party, the win text, the beaten flag, the after script)
  sight      (b123_sight.py: a test of its own, one battle a session)
  coord      a coord event fires when a step ends on its cell, in its scene, SCENE_ALWAYS in every scene; not on arrival by a warp,
             not twice without a step
  bg         bg events: READ, UP (only facing up), RIGHT, a hidden item (once), IFSET
  callbacks  NEWMAP, OBJECTS, TILES, not after a battle; the scene cache and the scene script with sdefer
  init       Crystal's new-game events once per save (EVENT_JOHTO_EVENTS_INIT)
Shots in ~/Images/pokemon-gx-tests/johto/."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession

s = VMSession("b123_events")
gx = s.gx
C = s.C
sym = gx.sym
G = ["EVENT_GXJ_%d" % i for i in range(16)]
A, B = "GXJ_TEST_A", "GXJ_TEST_B"


def ev(name):
    return gx.event(name)


def clear_events():
    for n in G + s.EV:
        gx.set_event(n, False)


def facing_name(n):
    return ("down", "up", "left", "right")[s.facing(n)]


# ===================================================================================================== layout
rel_sym = (gx.src / "pokered.sym").read_text()
s.check("layout: the events code is in the release ROM (Lot 16: Johto is released)", all(f" {n}" in rel_sym for n in ("GXMapLoadedHook", "GXObjectPass", "GXCoordEvents")))
s.check("layout: region 1 has the two debug maps after the 224 converted maps (Lot 12.4)",
        C("GXJ_TEST_A") == 224 and C("GXJ_TEST_B") == 225 and C("NUM_R1_MAPS") == 226)
s.check("layout: the 'until map reload' events are one whole byte (319), the Johto debug events in the free bytes 308-309 (clear of Yellow's and the Johto named events)", C("EVENT_TEMPORARY_UNTIL_MAP_RELOAD_1") == 319 * 8
        and C("EVENT_TEMPORARY_UNTIL_MAP_RELOAD_8") == 319 * 8 + 7 and C("EVENT_GXJ_0") == 308 * 8 and 308 * 8 + 15 < C("EVENT_YELLOW_TOGGLES_INIT"))
s.check("layout: save-stable event ids: the 526 of 9.0 and 10.x keep their values (the ones the Johto renames mirror, and the last two), Yellow's 7 and the 12.3 events are appended after them",
        (C("EVENT_BEAT_ELITE_FOUR"), C("EVENT_GOT_BICYCLE"), C("EVENT_GOT_ITEMFINDER"), C("EVENT_MET_BILL"), C("EVENT_APPENDED_TOGGLES_INIT"),
         C("EVENT_GIOVANNI_LEFT_GYM")) == (0x04, 0xC0, 0x47F, 0x550, 0x9DB, 0x9DC)
        and (C("EVENT_JOHTO_EVENTS_INIT"), C("EVENT_JOHTO_BEAT_ELITE_FOUR"), C("EVENT_JOHTO_GOT_BICYCLE"), C("EVENT_JOHTO_GOT_ITEMFINDER"),
             C("EVENT_JOHTO_MET_BILL")) == (0x9E4, 0x9E5, 0x9E6, 0x9E7, 0x9E8) and C("EVENT_YELLOW_TOGGLES_INIT") == 0x9DD and C("NUM_EVENTS") == 0xA00)
s.check("layout: the saved sprite state's spare bytes are 1, $a, $b", (C("SPRITESTATEDATA2_RADIUS"), C("SPRITESTATEDATA2_FLAGS"), C("SPRITESTATEDATA2_KIND")) == (1, 0xA, 0xB))

# ===================================================================================================== entering Johto: the new-game events
clear_events()
gx.set_event("EVENT_JOHTO_EVENTS_INIT", False)
s.check("init: the marker is clear before the first Johto map", not ev("EVENT_JOHTO_EVENTS_INIT"))
s.check("enter: through the gateway to Route 26 (region 1)", s.enter_johto() and gx.r8("wCurRegion") == 1)
s.check("init: Crystal's new-game events were set at the first map setup (the debug list: EVENT_GXVM_7), the marker too",
        ev("EVENT_GXVM_7") and ev("EVENT_JOHTO_EVENTS_INIT"))
gx.set_event("EVENT_GXVM_7", False)

s.check("enter: Route 26 (a converted v2 map): its first object has the hidden bit clear and the type of its extension", gx.r8("wNumSprites") >= 1 and s.obj_flags(1) >> 7 == 0)
s.goto(A, 0)
s.check("init: not again at the next setup (the bit the player cleared stays clear)", not ev("EVENT_GXVM_7"))
s.hold([6])
s.check("warp: GxjTestA, region 1, on its first arrival cell (4, 11)", gx.cur_map() == C(A) and gx.pos() == (4, 11), gx.pos())

# ===================================================================================================== the object pass
s.check("pass: six objects", gx.r8("wNumSprites") == 6)
fl = [s.obj_flags(n) for n in range(1, 7)]
s.check("pass: type script 0, item ball 1, trainer 2 in bits 4-5 (and the palette nibble in bits 0-3)",
        [(f >> 4) & 3 for f in fl] == [0, 0, 1, 2, 0, 0] and fl[5] & 0xF == 0xA - 0 and fl[0] & 0xF == 0 and fl[2] & 0xF == 0, [hex(f) for f in fl])
s.check("pass: the scientist's palette nibble is PAL_NPC_GREEN (10) and its radius (1 up and down)", fl[5] & 0xF == C("PAL_NPC_GREEN") & 0xF
        and gx.r8("wSpriteStateData2", 6 * 16 + 1) == 0x10, hex(gx.r8("wSpriteStateData2", 6 * 16 + 1)))
kinds = [gx.r8("wSpriteStateData2", n * 16 + 11) for n in range(1, 7)]
s.check("pass: Crystal's movement kind is kept (STANDING_DOWN 6, STILL 1, STANDING_RIGHT 9, STANDING_LEFT 8, WALK_UP_DOWN 4)",
        kinds == [6, 6, 1, 9, 8, 4], kinds)
s.check("pass: the trainer's class and party number are where 11.2's engine reads them (wMapSpriteExtraData, bit 7 clear)",
        (gx.r8("wMapSpriteExtraData", 3 * 2), gx.r8("wMapSpriteExtraData", 3 * 2 + 1)) == (C("YOUNGSTER"), 1),
        (gx.r8("wMapSpriteExtraData", 6), gx.r8("wMapSpriteExtraData", 7)))
s.check("pass: the night girl is hidden at noon (hidden bit set), the rival is not (its flag is clear)",
        s.obj_flags(5) & 0x80 and not s.obj_flags(2) & 0x80, [hex(f) for f in fl])
gx.tick(30)
s.check("pass: a shown object is drawn, a hidden one is not (the image index of its sprite state)",
        gx.r8("wSpriteStateData1", 2 * 16 + 2) != 0xFF and gx.r8("wSpriteStateData1", 5 * 16 + 2) == 0xFF,
        (gx.r8("wSpriteStateData1", 2 * 16 + 2), gx.r8("wSpriteStateData1", 5 * 16 + 2)))

# the time of day: at night the girl shows
gx.set_rtc(1, 22, 0)
gx.tick(90)
s.goto(B, 0)
s.goto(A, 0)
s.hold([6])
s.check("pass: at night the night girl is shown", gx.r8("wTimeOfDay") == 2 and not s.obj_flags(5) & 0x80, (gx.r8("wTimeOfDay"), hex(s.obj_flags(5))))
gx.set_rtc(1, 12, 0)
gx.tick(90)

# the event flag hides, and only a load re-reads it
gx.set_event(G[0], True)
gx.tick(20)
s.check("flag: setting the flag of a shown object does not hide it live (read at the load only, spec 7.3)", not s.obj_flags(2) & 0x80)
s.goto(B, 0)
s.goto(A, 0)
s.hold([6])
s.check("flag: the next load of the map hides it", s.obj_flags(2) & 0x80)
gx.set_event(G[0], False)

# appear / disappear
clear_events()
s.goto(B, 0)
s.goto(A, 0)
s.hold([6])
a = s.asm().op("disappear", 1).op("disappear", 2)
s.run(a)
s.check("disappear: the object with no flag gets its hidden bit; the one with a flag its flag too", s.obj_flags(1) & 0x80 and s.obj_flags(2) & 0x80
        and ev(G[0]))
gx.tick(20)
s.check("disappear: the sprite is gone from the screen", gx.r8("wSpriteStateData1", 1 * 16 + 2) == 0xFF)
s.run(s.asm().op("appear", 2))
s.check("appear: the flag is clear, the bit is clear, the sprite is back", not ev(G[0]) and not s.obj_flags(2) & 0x80)
gx.tick(30)
s.check("appear: drawn again", gx.r8("wSpriteStateData1", 2 * 16 + 2) != 0xFF)
s.run(s.asm().op("appear", 1))

# ===================================================================================================== talking
def fresh_a(warp=0, leave=True):
    s.goto(B, 0)
    clear_events()  # away from the map: a trainer that faces the player would see him the moment his flag clears
    s.goto(A, warp)
    s.hold([6])
    if leave:
        gx.step("up")  # off the exit mat: a path that crosses the other mat would leave the map


def bag_count(item):
    n = gx.r8("wNumBagItems")
    for i in range(n):
        if gx.r8("wBagItems", i * 2) == item:
            return gx.r8("wBagItems", i * 2 + 1)
    return 0


fresh_a()
POTION = C("POTION")
# a script object does not turn to the player on its own (pokered's would): the rival has jumptext, no faceplayer
s.check("talk: the rival's cell is reachable", s.stand(4, 9, "right"))
s.check("talk: A on the rival: his text", s.press_a(lambda: gx.on_screen("rival"), 300))
s.check("talk: the rival stays facing down (Crystal's objects turn on faceplayer only)", facing_name(2) == "down", facing_name(2))
s.finish_text()
s.check("talk: the text closed, the player is free", gx.ready() and not s.active())
# jumptextfaceplayer turns him
s.check("talk: the gramps' cell is reachable", s.stand(3, 9, "left"))
s.check("talk: A on the gramps: his text", s.press_a(lambda: gx.on_screen("Bonjour"), 300))
s.check("talk: he turned to the player (jumptextfaceplayer): facing right", facing_name(1) == "right", facing_name(1))
s.finish_text()

# the item ball with a full bag: it stays
saved_bag = [gx.r8("wNumBagItems")] + [gx.r8("wBagItems", i) for i in range(41)]
gx.w8("wNumBagItems", 20)
for i in range(20):
    gx.w8("wBagItems", i + 21, i * 2)
    gx.w8("wBagItems", 1, i * 2 + 1)
gx.w8("wBagItems", 0xFF, 40)
s.check("ball: its cell is reachable", s.stand(8, 10, "up"))
s.press_a(lambda: gx.on_screen("plein"), 300)
s.check("ball: with a full bag it says so and stays (flag clear, bit clear)", gx.on_screen("plein") and not ev(G[1]) and not s.obj_flags(3) & 0x80)
s.finish_text()
for i, v in enumerate(saved_bag[1:]):
    gx.w8("wBagItems", v, i)
gx.w8("wNumBagItems", saved_bag[0])

n0 = bag_count(POTION)
s.press_a(lambda: gx.on_screen("SAC"), 300)
s.finish_text()
s.check("ball: two POTION went into the bag", bag_count(POTION) == n0 + 2, (n0, bag_count(POTION)))
s.check("ball: its event flag is set and it is hidden", ev(G[1]) and s.obj_flags(3) & 0x80)
gx.tick(30)
s.check("ball: the sprite is gone", gx.r8("wSpriteStateData1", 3 * 16 + 2) == 0xFF)
s.press_a(None)
gx.tick(60)
s.check("ball: talking to the empty cell does nothing", not s.active() and gx.ready() and bag_count(POTION) == n0 + 2)

# ===================================================================================================== the trainer: talk
fresh_a()
gx.watch("PrintEndBattleText")
gx.walk_to(5, 5)
gx.walk_to(5, 3)  # not along his row: he would see the player at distance 3
s.check("trainer: the cell above him is reachable", s.stand(1, 3, "down"))
s.press_a(lambda: gx.on_screen("vu"), 300)
s.check("trainer: A on him: he says his seen text", gx.on_screen("vu"))
gx.press("a", hold=3, after=6)
gx.wait_until(lambda: gx.in_battle(), 600)
win = (gx.r8("wEndBattleWinTextPointer") << 8) | gx.r8("wEndBattleWinTextPointer", 1)
loss = (gx.r8("wEndBattleLoseTextPointer") << 8) | gx.r8("wEndBattleLoseTextPointer", 1)
s.check("trainer: the battle starts with his class and party (YOUNGSTER, 1) and his win and loss texts set",
        gx.in_battle() and gx.r8("wTrainerClass") == C("YOUNGSTER") and gx.r8("wTrainerNo") == 1
        and win == sym["GxjWinText"][1] and loss == sym["GxjLossText"][1] and gx.r8("wEndBattleTextRomBank") == sym["GxjWinText"][0],
        (gx.r8("wTrainerClass"), gx.r8("wTrainerNo"), hex(win), hex(loss)))
n_end = gx.hits["PrintEndBattleText"]
s.check("trainer: the battle won", gx.win_battle())
gx.tick(30)
s.finish_text()
s.check("trainer: the beaten flag is set, the script went on after the battle and ended", ev(G[2]) and not s.active() and gx.ready()
        and gx.cur_map() == C(A), (ev(G[2]), s.active()))
s.check("trainer: the win text was printed by the battle (PrintEndBattleText ran)", gx.hits["PrintEndBattleText"] > n_end)
s.check("trainer: the end-battle print flag is clear again", not gx.r8("wStatusFlags3") >> C("BIT_PRINT_END_BATTLE_TEXT") & 1)
s.stand(1, 3, "down")
s.press_a(lambda: gx.on_screen("Bien"), 300)
s.check("trainer: beaten, he says his after text (the script after the battle)", gx.on_screen("Bien joue"))
s.finish_text()

# ===================================================================================================== coord events
s.set_sram_johto(1, [0])  # (the walks above crossed (5, 5): its scene 0 event moved the scene on)
fresh_a(0, leave=False)  # arrival on (4, 11), where a coord event of scene 0 is
s.check("coord: warp 1 arrives on (4, 11)", gx.pos() == (4, 11) and gx.cur_map() == C(A), gx.pos())
gx.tick(60)
s.check("coord: arriving on the cell of a coord event does not fire it", not ev(G[14]) and s.sram_johto(1)[0] == 0, "g14 %s scene byte %d cache %d pos %s map %d" % (ev(G[14]), s.sram_johto(1)[0], gx.r8("wGXScriptScene"), gx.pos(), gx.cur_map()))
s.check("coord: walking to (5, 6)", gx.walk_to(5, 6) and gx.pos() == (5, 6))
gx.tick(30)
s.check("coord: nothing fired on the way (they are on other cells)", not ev(G[3]) and not ev(G[4]) and not ev(G[13]))
gx.step("up")
gx.tick(40)
s.check("coord: the step onto (5, 5) fires its scene 0 event: its script ran, the scene is 1 (cache and Johto block)",
        ev(G[3]) and gx.r8("wGXScriptScene") == 1 and s.sram_johto(1)[0] == 1, (ev(G[3]), gx.r8("wGXScriptScene")))
gx.w8("wGXScriptScene", 0)
gx.step("right")
gx.tick(40)
s.check("coord: (6, 5) is a scene 1 event: in scene 0 it does not fire", not ev(G[4]) and gx.pos() == (6, 5))
gx.set_event(G[3], False)
gx.step("left")
gx.tick(40)
s.check("coord: stepping back onto (5, 5) fires it again (a step ended on its cell)", ev(G[3]) and gx.r8("wGXScriptScene") == 1)
gx.set_event(G[3], False)
gx.tick(60)
s.check("coord: standing on the cell does not fire it again", not ev(G[3]))
gx.step("right")
gx.tick(40)
s.check("coord: in scene 1 the event of (6, 5) fires", ev(G[4]))
gx.step("right")
gx.tick(40)
s.check("coord: (7, 5) with scene $ff fires in any scene (Crystal's SCENE_ALWAYS)", ev(G[13]))
gx.set_event(G[13], False)
gx.tick(60)
s.check("coord: and not again while he stands there", not ev(G[13]))
gx.step("left")
gx.step("right")
gx.tick(40)
s.check("coord: stepping off and on fires it again", ev(G[13]))

# ===================================================================================================== bg events
fresh_a()
gx.set_event(G[2], True)  # the trainer is beaten: the way up crosses his row
s.check("bg: the cell under the sign is reachable", s.stand(4, 1, "up"))
s.press_a(lambda: gx.on_screen("PANNEAU"), 300)
s.check("bg: BGEVENT_READ: the sign speaks", gx.on_screen("PANNEAU") and not gx.on_screen("HAUT"))
s.finish_text()
s.check("bg: and the player is free", gx.ready())
s.stand(5, 1, "up")
s.press_a(lambda: gx.on_screen("HAUT"), 300)
s.check("bg: BGEVENT_UP: facing up it speaks", gx.on_screen("PANNEAU HAUT"))
s.finish_text()
s.stand(0, 3, "right")
gx.w8("wSpritePlayerStateData1FacingDirection", 0x0C)
s.press_a(lambda: gx.on_screen("DROIT"), 300)
s.check("bg: BGEVENT_RIGHT: facing right it speaks", gx.on_screen("PANNEAU DROIT"))
s.finish_text()
n0 = bag_count(POTION)
s.stand(8, 5, "right")
s.press_a(lambda: gx.on_screen("trouve"), 300)
s.finish_text()
s.check("bg: BGEVENT_ITEM: the hidden POTION is found, its flag is set", bag_count(POTION) == n0 + 1 and ev(G[5]), (n0, bag_count(POTION)))
s.press_a(None)
gx.tick(60)
s.check("bg: once found it is nothing (the A press falls through)", bag_count(POTION) == n0 + 1 and not s.active() and gx.ready())
s.stand(0, 5, "right")
s.press_a(None)
gx.tick(60)
s.check("bg: BGEVENT_IFSET with its flag clear does nothing", not ev(G[7]) and not s.active())
gx.set_event(G[6], True)
s.press_a(None)
gx.tick(60)
s.check("bg: BGEVENT_IFSET with its flag set runs its script", ev(G[7]))

# ===================================================================================================== callbacks and scenes
clear_events()
s.goto(B, 0)
s.check("callbacks: leaving for B: GxjTestA's NEWMAP did not run there", not ev(G[8]))
s.goto(A, 0)
s.check("callbacks: NEWMAP ran on the warp in", ev(G[8]))
s.check("callbacks: TILES ran after the blocks were loaded", ev(G[10]))
s.check("callbacks: OBJECTS ran (EVENT_GXJ_9 was clear: the rival is not hidden)", not ev(G[0]) and not s.obj_flags(2) & 0x80)
gx.set_event(G[9], True)
s.goto(B, 0)
s.goto(A, 0)
s.hold([6])
s.check("callbacks: OBJECTS with EVENT_GXJ_9 set hides the rival, before the object pass reads the flag", ev(G[0]) and s.obj_flags(2) & 0x80)
# not after a battle, and not on CONTINUE
for n in (G[8], G[10]):
    gx.set_event(n, False)
gx.w8("wStatusFlags4", gx.r8("wStatusFlags4") | 1 << C("BIT_BATTLE_OVER_OR_BLACKOUT"))
gx.call("GXMapLoadedHook")
s.check("callbacks: after a battle the setup does not run NEWMAP", not ev(G[8]))
gx.call("GXTilesHook")
s.check("callbacks: but TILES runs again (the blocks were rebuilt)", ev(G[10]))
gx.w8("wStatusFlags4", gx.r8("wStatusFlags4") & ~(1 << C("BIT_BATTLE_OVER_OR_BLACKOUT")))
gx.w8("wGXLoadW", 1)
gx.call("GXMapLoadedHook")
gx.w8("wGXLoadW", 0)
s.check("callbacks: on CONTINUE no NEWMAP either", not ev(G[8]))

# the scene cache and the scene script
clear_events()
s.set_sram_johto(1, [2])
s.goto(B, 0)
s.goto(A, 0)
gx.tick(90)
s.check("scene: the cache is loaded from the Johto block (slot 0 = offset 1), the scene 2 script ran (sdefer): its deferred script set its event",
        ev(G[12]), (gx.r8("wGXScriptSlot"), gx.r8("wGXScriptScene")))
s.check("scene: that script put the scene back to 0, in the cache and in the Johto block, and the scene script stopped",
        gx.r8("wGXScriptScene") == 0 and s.sram_johto(1)[0] == 0 and not gx.r8("wGXScriptFlags2") >> C("GXS2_SCENE") & 1)
s.set_sram_johto(1, [1])
s.goto(B, 0)
gx.set_event(G[12], False)
s.goto(A, 0)
gx.tick(30)
s.check("scene: scene 1 has a bare `end` (a null pointer): nothing runs, the scene stays", gx.r8("wGXScriptScene") == 1 and not ev(G[12])
        and not gx.r8("wGXScriptFlags2") >> C("GXS2_SCENE") & 1)
s.goto(B, 0)
s.check("scene: a map with no scene byte has its cache at $ff and no slot", gx.r8("wGXScriptScene") == 0xFF and gx.r8("wGXScriptSlot") == 0)

s.done()
