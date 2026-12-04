"""B12.3 (CONTINUE): a game saved inside a Johto map with events comes back right (docs/johto-map-header-v2.md 13, debug ROM, GxjTestA).

  saved      START > SAVE in GxjTestA after the rival was hidden by a script (flag and bit), the scene byte set, the trainer beaten
  continue   region, map and cell are kept; the saved NPC state brings the hidden rival back hidden; the OBJECTS callback runs (it
             only derives state from events), the TILES callback runs, the NEWMAP callback does NOT (a load is not a warp); the scene
             cache is read from the Johto block of the save; no coord event fires under the player; the VM is idle; a trainer's sight
             works after the load (a beaten one does not see him)"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession
from harness import GX

s = VMSession("b123_continue")
gx = s.gx
C = s.C
G = ["EVENT_GXJ_%d" % i for i in range(16)]
A, B = "GXJ_TEST_A", "GXJ_TEST_B"

s.enter_johto()
s.goto(B, 0)
s.goto(A, 0)
s.hold([6])
gx.step("up")
for n in G:
    gx.set_event(n, False)
s.run(s.asm().op("disappear", 2))  # the rival: its flag set, its bit set
gx.set_event(G[9], True)  # the OBJECTS callback hides him again on every setup
gx.set_event(G[2], True)  # the trainer is beaten
s.set_sram_johto(1, [1])  # scene 1 (a bare end)
gx.walk_to(4, 10)
gx.settle()
saved = gx.save_game()
s.check("saved: START > SAVE in GxjTestA", saved)
sav = gx.work / "continue.sav"
rtc = gx.work / "continue.rtc"
gx.stop_save(sav, rtc)
gx.close()

g = GX("b123_continue_load", sav=sav, rtc=rtc, feature="johto")
g.encounters = False
g.boot_main_menu()
g.watch("OverworldLoop")
cont = g.continue_game(max_frames=2400)
g.settle(stable=20)
n = g.hits["OverworldLoop"]
g.tick(120)
s.check("continue: reaches a running overworld", cont and g.hits["OverworldLoop"] - n > 30, (cont, g.hits["OverworldLoop"] - n))
gx = g
s.gx = g
st = (g.r8("wCurRegion"), g.cur_map(), g.pos())
s.check("continue: region 1, GxjTestA, the cell where the game was saved", st == (1, C(A), (4, 10)), st)
s.check("continue: the saved sprite state: the rival is hidden (bit and flag)", s.obj_flags(2) & 0x80 and g.event(G[0]), hex(s.obj_flags(2)))
s.check("continue: the object pass ran: the runtime bytes are the extension's (type, palette, radius, kind)",
        (s.obj_flags(3) >> 4) & 3 == 1 and (s.obj_flags(4) >> 4) & 3 == 2 and s.obj_flags(6) & 0xF == 0xA
        and g.r8("wSpriteStateData2", 6 * 16 + 1) == 0x10 and g.r8("wSpriteStateData2", 4 * 16 + 11) == 9,
        [hex(s.obj_flags(n)) for n in range(1, 7)])
s.check("continue: the TILES callback ran (the blocks were rebuilt)", g.event(G[10]))
s.check("continue: the NEWMAP callback did not (a load is not a warp)", not g.event(G[8]))
s.check("continue: the scene cache comes from the Johto block of the save", g.r8("wGXScriptScene") == 1 and g.r8("wGXScriptSlot") == 1,
        (g.r8("wGXScriptScene"), g.r8("wGXScriptSlot")))
s.check("continue: nothing fired under the player, the VM is idle", not g.event(G[14]) and not s.active() and g.ready())
g.walk_to(4, 4)  # along the trainer's row: he is beaten
g.tick(60)
s.check("continue: the beaten trainer does not see the player along his row (4, 4)", g.pos() == (4, 4) and not s.active() and not g.in_battle(), g.pos())
s.check("continue: the sign's cell is reachable", s.stand(4, 1, "up"))
s.press_a(lambda: g.on_screen("PANNEAU"), 300)
s.check("continue: bg events read the map after a load (the sign speaks)", g.on_screen("PANNEAU"))
s.finish_text()
s.done()
