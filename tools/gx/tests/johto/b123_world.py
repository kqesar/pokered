"""B12.3 (world family): the VM commands about the world (docs/script-vm.md "Lot 12.3"), debug ROM, micro-scripts on GxjTestA.

  sound      cry, musicfadeout, playmapmusic, dontrestartmapmusic with RestartMapMusic (once), wait
  objects    moveobject, setlasttalked + LAST_TALKED, faceobject, variablesprite
  map        changeblock (the block of the map in memory) and refreshmap, earthquake
  movement   Crystal's movement bytes for an NPC and for the player: steps, slow and big steps, slides, jumps (one step each),
             turn_head at the end, fix_facing and the step_sleeps ignored
  fruit      fruittree: the fruit once, then nothing
  warp       warpfacing leaves the map, warpcheck ends the script
  parked     the phone commands read their operands, set their var (checkphonecall 0, askforphonenumber 1) and nothing else
  battle     loadwildmon + startbattle (a wild battle starts, the script goes on after it)
Kanto's own scripts are unchanged: tests/johto/b105c_script_vm.py."""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession

s = VMSession("b123_world")
gx = s.gx
C = s.C
sym = gx.sym
A, B = "GXJ_TEST_A", "GXJ_TEST_B"
asm = s.asm
run = s.run
EV = s.EV

s.enter_johto()
s.goto(A, 0)
s.hold([6, 2])  # the rival (STAY, facing down) would turn back down when its delay ends: frame phase decides (12.1-12.3 shifted it)
gx.step("up")
gx.watch("PlayCry", "PlayDefaultMusic", "RedrawMapView", "DelayFrames")
SCR = s.SCR

# ===================================================================================================== sound
n0 = gx.hits["PlayCry"]
run(asm().op("cry", ("w", C("PIKACHU"))))
s.check("cry: PlayCry with the species (a word)", gx.hits["PlayCry"] == n0 + 1 and gx.r8("wCurSpeciesHi") == 0)
gx.w8("wMusicFadeID", 0)
gx.w8("wMusicFade", 0)
run(asm().op("musicfadeout", 0x2A, 8))
s.check("musicfadeout: the next song and the fade's speed are set", gx.r8("wMusicFadeID") == 0x2A and gx.r8("wMusicFade") == 8, (gx.r8("wMusicFadeID"), gx.r8("wMusicFade")))
gx.w8("wMusicFade", 0)
n0 = gx.hits["PlayDefaultMusic"]
run(asm().op("playmapmusic"))
s.check("playmapmusic: the map's music", gx.hits["PlayDefaultMusic"] == n0 + 1)
n0 = gx.hits["PlayDefaultMusic"]
run(asm().op("dontrestartmapmusic").special("SPECIAL_RESTART_MAP_MUSIC").special("SPECIAL_RESTART_MAP_MUSIC"))
s.check("dontrestartmapmusic: the next RestartMapMusic does nothing, the one after restarts", gx.hits["PlayDefaultMusic"] == n0 + 1
        and not gx.r8("wGXScriptFlags2") >> C("GXS2_NO_RESTART") & 1, gx.hits["PlayDefaultMusic"] - n0)
n0 = gx.hits["DelayFrames"]
ok = run(asm().op("wait", 20).setval(7))
s.check("wait: frames pass, the script goes on", ok and s.var() == 7 and gx.hits["DelayFrames"] > n0)

# ===================================================================================================== objects
run(asm().op("moveobject", 2, 3, 10))
s.check("moveobject: the rival is on (3, 10)", s.sprite_xy(2) == (3, 10), s.sprite_xy(2))
run(asm().op("moveobject", 2, 5, 9))
s.check("moveobject: and back on (5, 9)", s.sprite_xy(2) == (5, 9))
gx.tick(20)
gx.w8("wSpriteStateData2", 0xF0, 3 * 16 + 8)  # its STAY delay far from its end: pokered's own random turn of a STAY sprite (a draw that changes
# with every build) must not fall between the turn and the check (14s: the merge of the sprite loader and the field moves moved the draws)
run(asm().op("setlasttalked", 3).op("turnobject", "LAST_TALKED", 3))  # the ball: RIGHT
s.check("setlasttalked + turnobject LAST_TALKED: object 3 faces right", gx.r8("wGXScriptTalked") == 3 and s.facing(3) == 3, s.facing(3))
# faceobject: the rival (5, 9) turns to the gramps (2, 9): the row, to the left
for o in (1, 2):
    gx.w8("wSpriteStateData2", 0xF0, o * 16 + 8)  # the STAY delay of the two (the turn back to "down"): far from its end, so the frame phase does not decide (11.6 shifted it again)
run(asm().op("faceobject", 2, 1))
s.check("faceobject: the rival (5, 9) turns toward the gramps (2, 9): left", s.facing(2) == 2, s.facing(2))
gx.w8("wSpriteStateData2", 0xF0, 1 * 16 + 8)
run(asm().op("faceobject", 1, 2))
s.check("faceobject: and the gramps toward the rival: right", s.facing(1) == 3, s.facing(1))
pic = gx.r8("wSpriteStateData1", 3 * 16)
gx.w8("wSpriteStateData1", 0xF1, 3 * 16)
gx.w8("wSpriteStateData2", 0xF1, 3 * 16 + 0x0D)
run(asm().op("variablesprite", 1, C("SPRITE_ROCKET")))
s.check("variablesprite: an object with the variable's picture takes the new one (both copies)", gx.r8("wSpriteStateData1", 3 * 16) == C("SPRITE_ROCKET")
        and gx.r8("wSpriteStateData2", 3 * 16 + 0x0D) == C("SPRITE_ROCKET") and gx.r8("wSpriteStateData1", 2 * 16) != C("SPRITE_ROCKET"))
gx.w8("wSpriteStateData1", pic, 3 * 16)
gx.w8("wSpriteStateData2", pic, 3 * 16 + 0x0D)

# ===================================================================================================== the map
W = gx.r8("wCurMapWidth")
base = gx.addr("wOverworldMap")


def block(x, y):
    return gx.r8("wOverworldMap", ((y // 2) + 3) * (W + 6) + (x // 2) + 3)


b0 = block(6, 8)
neigh = (block(4, 8), block(8, 8), block(6, 6), block(6, 10))
n0 = gx.hits["RedrawMapView"]
run(asm().op("changeblock", 6, 8, 0x25).op("refreshmap"))
s.check("changeblock: the block under cell (6, 8) is $25 now, its neighbours are as they were",
        block(6, 8) == 0x25 and (block(4, 8), block(8, 8), block(6, 6), block(6, 10)) == neigh, hex(block(6, 8)))
s.check("refreshmap: the map view is drawn again", gx.hits["RedrawMapView"] == n0 + 1)
gx.w8("wOverworldMap", b0, ((8 // 2) + 3) * (W + 6) + (6 // 2) + 3)
run(asm().op("refreshmap"))  # the map view too (the walks below read its tiles)
gx.w8("hSCY", 0)
ok = run(asm().op("earthquake", 3).setval(9))
s.check("earthquake: it shakes and ends with the screen still, the script goes on", ok and gx.r8("hSCY") == 0 and s.var() == 9)

# ===================================================================================================== movement
MOV = s.MOV


def move(obj, data):
    """applymovement obj, data: runs until the script ends (the ticks resume it; no button is pressed meanwhile)."""
    s.put(MOV, data)
    s.start(asm().op("applymovement", obj, ("w", MOV)))
    for _ in range(300):
        gx.tick(5)
        if not s.active():
            break
    gx.tick(30)


# the rival (5, 9): step up (5, 8), slow_step right (6, 8), step_sleep 3, fix_facing, jump_step right (7, 8), step_sleep 5 with a
# length byte, big_step down (7, 9), turn_head left, step_end
data = bytes([0x0D, 0x0B, 0x40, 0x3B, 0x33, 0x46, 5, 0x10, 0x02, 0x47])
move(2, data)
s.check("movement: Crystal's bytes for an NPC: 4 steps (step, slow step, jump, big step); the sleeps and fix_facing are ignored",
        s.sprite_xy(2) == (7, 9), s.sprite_xy(2))
# (the original facing is what GXTurnObject sets and a text close restores; the sprite's current facing is moved on by pokered's own
# random turning of a STAY sprite a few frames after a script movement)
def orig_facing(n):
    return gx.r8("wSpriteStateData2", n * 16 + 9) >> 2


s.check("movement: the turn_head at the end is applied: left", orig_facing(2) == 2, orig_facing(2))
# slides, turn_step, turn_away: one step or a turn each
move(2, bytes([0x19, 0x1D, 0x05, 0x27, 0x47]))  # slide up, fast_slide up, turn_step up (a step), turn_in right (a turn)
s.check("movement: slides and turn_step are steps (3 up), turn_in is a turn", s.sprite_xy(2) == (7, 6) and orig_facing(2) == 3, (s.sprite_xy(2), orig_facing(2)))
# the player: right, jump right, then turn up
x0, y0 = gx.pos()
move(0, bytes([0x0F, 0x33, 0x01, 0x47]))
s.check("movement: the player walks the same bytes (right, a jump right: 2 cells) and turns up",
        gx.pos() == (x0 + 2, y0) and gx.r8("wSpritePlayerStateData1FacingDirection") == 4, (gx.pos(), (x0, y0)))
s.finish()

# ===================================================================================================== fruit trees
gx.w8("wNumBagItems", 0)
gx.w8("wBagItems", 0xFF, 0)
s.set_sram_johto(85, bytes(8))
s.start(asm().op("fruittree", 1))
gx.until(lambda: gx.on_screen("arbre"), max_frames=400)
s.check("fruittree: the tree speaks (Crystal's FruitTreeScript, the official French)", gx.on_screen("arbre"))
for _ in range(12):
    if not s.active():
        break
    gx.press("a", hold=8, after=20)
s.check("fruittree: the fruit is in the bag (tree 1 of Crystal bears BERRY) and its flag is set (Johto block 87, bit 4)",
        gx.r8("wNumBagItems") == 1 and gx.r8("wBagItems", 0) == C("BERRY") and s.sram_johto(87)[0] & 0x10, (gx.r8("wNumBagItems"), s.sram_johto(87)[0]))
s.start(asm().op("fruittree", 1))
gx.until(lambda: gx.on_screen("rien"), max_frames=400)
for _ in range(12):
    if not s.active():
        break
    gx.press("a", hold=8, after=20)
s.check("fruittree: the second time: nothing here, nothing taken", gx.r8("wBagItems", 1) == 1 and gx.r8("wNumBagItems") == 1)
s.finish()

# ===================================================================================================== warp, parked, battle
s.clear_state()
ok = run(asm().op("warpcheck").setevent(s.ev(EV[0])))
s.check("warpcheck: ends the script", ok and not gx.event(EV[0]))
a = asm().op("phonevar0").op("setval", 5).op("phonevar0").op("phone1", 3).op("phone1", 4).op("phone0")
a.op("phone2", ("w", 0x1234)).op("phone2", ("w", 7)).op("phone1", 1).op("phone1", 2).op("phone2", ("w", 9))
a.op("phonevar1", 6).setevent(s.ev(EV[1]))
ok = run(a)
s.check("phone: every parked command reads its operands (a script of all of them reaches its end and its var is 0)", ok and gx.event(EV[1]) and s.var() == 0, s.var())
run(asm().op("askforphonenumber", 3).setevent(s.ev(EV[2])))
s.check("askforphonenumber: the number is refused (the var is 1)", s.var() == 1 and gx.event(EV[2]))
run(asm().op("phonevar2", ("w", 4)).op("phonevar0"))
s.check("checkpokemail and checkver: the var is 0", s.var() == 0)
run(asm().op("nop0").op("nop0").op("nop1", 2).op("nop1", 1).op("setval", 4))
s.check("nothing commands (Crystal's screen and engine bookkeeping): they read their operand and go on", s.var() == 4)

# the wild battle: loadwildmon, startbattle, the script goes on after it (a script in ROM: the map reload would wipe one in WRAM)
s.clear_state()
gx.call("GXScriptBegin", regs={"A": sym["GXTestWildScript"][0], "HL": sym["GXTestWildScript"][1]})
gx.wait_until(lambda: gx.in_battle() and gx.r8("wEnemyMonSpecies") != 0, 900)
s.check("wildmon: the wild battle starts with the species and the level, the script waits", gx.in_battle() and gx.r8("wEnemyMonSpecies") == C("RATTATA")
        and gx.r8("wEnemyMonLevel") == 5 and s.active(), (gx.r8("wEnemyMonSpecies"), gx.r8("wEnemyMonLevel")))
gx.win_battle()
gx.settle()
for _ in range(300):
    if gx.event(EV[6]) or not s.active():
        break
    gx.press("a", after=10)
s.check("wildmon: the script went on after the battle (the event is set) and ended", gx.event(EV[6]) and not s.active(),
        "opp %d flags %#x" % (gx.r8("wCurOpponent"), s.flags()))

# warpfacing: leaves for B
s.clear_state()
s.start(asm().op("warpfacing", 1, C(B), 0xFF, 0).setevent(s.ev(EV[4])))
gx.wait_until(lambda: gx.cur_map() == C(B), 900)
gx.wait_ready(extra=30)
s.check("warpfacing: the player is in GxjTestB (the warp ends the script, nothing after it runs)", gx.cur_map() == C(B) and not gx.event(EV[4]), gx.cur_map())

s.done()
