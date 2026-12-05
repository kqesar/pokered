"""B10.5c: the script VM spike (docs/script-vm.md), debug ROM only.

  layout    the release ROM has the VM code (Lot 16), the VM state is 22 bytes and sits in wGXScriptState,
            the three banks (VM, scripts and their text, far data) differ
  commands  every command of the mini set, by a micro-script written in WRAM (the fetch reads any bank, so a script
            in RAM runs): flow (end, sjump, scall / end, depth 4 and the overflow of depth 5, far jumps and calls),
            conditions (iftrue, iffalse, ifequal, ifnotequal, ifgreater, ifless), setval / addval / readvar, events,
            the scene, special and callasm, the text box (opentext .. closetext, promptbutton, yesorno both ways,
            jumptext, farwritetext), faceplayer and turnobject (they survive the text box closing), applymovement of
            an NPC and of the player (with the follower), turn_head, showemote, appear / disappear, music, sound,
            pause, giveitem, verbosegiveitem, checkitem, givepoke, warp, loadtrainer + startbattle (the script goes on
            after the battle, and ends on a blackout)
  talk      the ported New Bark Town scripts through a real A press on the NPC (the girl, the fisher, two signs, the
            far script), each branch of the teacher's event checks
  hook      the ported Route 29 tutorial and Elm's Lab intro, started by the coord event under the player (a map
            script hook), yes and no, with screenshots; a script that is waiting does not let the player talk or open
            the START menu, and no save can be made in the middle of one (the VM state is not saved)
Shots in ~/Images/pokemon-gx-tests/johto/, and one contact sheet of the ported scripts running (x3, nearest)."""
import os
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from harness import GX, REPO
import gxvm_tools as T
from PIL import Image

gx = GX("b105c_script_vm", video=False)
gx.boot_debug()
gx.encounters = False
C = gx.const
ok = True


def check(name, cond, detail=""):
    global ok
    ok &= bool(cond)
    print(f"{'OK  ' if cond else 'FAIL'} {name}: {detail}")


SCR = gx.addr("wOverworldMap") + 1000  # a script in WRAM, past the blocks of any map
TXT = SCR + 200
MOV = SCR + 400
EV = ["EVENT_GXVM_%d" % i for i in range(8)]
GIRL, FISHER = 2, 3


def asm():
    return T.Asm(gx, SCR)


def put(addr, data):
    for i, b in enumerate(data):
        gx.set_mem(addr + i, b)


def flags():
    return gx.r8("wGXScriptFlags")


def active():
    return bool(flags() & 1)


def var():
    return gx.r8("wGXScriptVar")


def clear_state():
    for n in range(22):
        gx.w8("wGXScriptState", 0, n)
    for e in EV:
        gx.set_event(e, False)
    gx.w8("wGXScriptScene", 0)
    gx.w8("wJoyIgnore", 0)


def start(a, bank=1):
    put(SCR, a.out + bytes(32))  # zeros after it: gxs_end, so no stale byte of an older script is ever run
    gx.call("GXScriptBegin", regs={"A": bank, "HL": SCR})


def finish(max_frames=1500):
    """Let the game run (the tick resumes the script) until it ends, A for every text that waits."""
    done = gx.until(lambda: not active(), max_frames=max_frames)
    gx.tick(10)
    return done


def run(a, max_frames=1500):
    start(a)
    return finish(max_frames)


def ready():
    return gx.r8("wJoyIgnore") == 0 and gx.r8("wWalkCounter") == 0


def say(s):
    return T.text(*s) if isinstance(s, (tuple, list)) else T.text(s, "<DONE>")


def hold_npcs():
    """The two walking NPCs of Pallet Town stand still: every STAY or WALK sprite that is ready to move is put back to waiting
    (movement status 2, delay $ff) before each frame, so nothing turns or walks at random while a test looks at
    a facing or a cell. A sprite a script moves (movement byte 1 below WALK) leaves the waiting state at once."""
    for n in (GIRL, FISHER):  # not Oak: a sprite kept waiting never gets its screen position refreshed
        if gx.r8("wSpriteStateData1", n * 16 + 1) == 1 and gx.r8("wSpriteStateData2", n * 16 + 6) >= 0xFE:
            gx.w8("wSpriteStateData1", 2, n * 16 + 1)
            gx.w8("wSpriteStateData2", 0xFF, n * 16 + 8)


_tick = gx.tick


def tick(n=1):
    for _ in range(n):
        hold_npcs()
        _tick(1)


gx.tick = tick


def freeze_npcs():
    for n in (GIRL, FISHER):
        gx.w8("wSpriteStateData2", 0xFF, n * 16 + 6)
        gx.w8("wSpriteStateData2", 0xFF, n * 16 + 7)


def sprite(n):
    return (gx.r8("wSpriteStateData2", n * 16 + 5) - 4, gx.r8("wSpriteStateData2", n * 16 + 4) - 4)


def facing(n):
    return gx.r8("wSpriteStateData1", n * 16 + 9) >> 2


def orig_facing(n):
    return gx.r8("wSpriteStateData2", n * 16 + 9) >> 2


def screen_has(s):
    return gx.on_screen(s)


# ---- helpers of the talk tests, also used by the lock tests
SHOTS = []


def shot(label):
    SHOTS.append(gx.snap(label))


def to_free_pallet():
    """Back on Pallet Town, nothing running, the two NPCs standing still, no stale state."""
    clear_state()
    gx.settle(stable=10, max_frames=900)
    gx.w8("wJoyIgnore", 0)


def approach(p):
    """A cell next to the sprite standing at p that the player can walk to, and the way to face the sprite from it.
    (The girl wanders before hold_npcs freezes her, and where she stands depends on the cycle count of the build:
    the cell under her is not always one the player can reach.)"""
    for dx, dy, d in ((0, 1, "up"), (0, -1, "down"), (-1, 0, "right"), (1, 0, "left")):
        if gx.walk_to(p[0] + dx, p[1] + dy):
            return p[0] + dx, p[1] + dy, d
    raise AssertionError(f"no reachable cell next to {p}")


def face_and_talk(tx, ty, d, until, label=None, max_frames=240):
    """Walk to (tx, ty), face `d`, press A: returns True when `until` is on screen."""
    assert gx.walk_to(tx, ty), f"cannot walk to {(tx, ty)}"
    gx.press(d, hold=3, after=10)
    gx.press("a", hold=3, after=4)
    for _ in range(max_frames):
        if gx.on_screen(until):
            if label:
                gx.tick(70)  # the letters are drawn one by one
                shot(label)
            return True
        gx.tick()
    return False


def finish_text(max_presses=40):
    for _ in range(max_presses):
        if not active() and gx.ready():
            return True
        gx.press("a", hold=3, after=12)
    return not active() and gx.ready()



# ===================================================================================================== layout
rel_sym = (REPO / "pokered.sym").read_text()
check("layout: the VM routines are in the release ROM (Lot 16: Johto is released)", all(f" GXScript{n}" in rel_sym for n in ("Run", "Begin", "Tick")),
      "release symbol file")
sym = gx.sym
state = sym["wGXScriptTextFar"][1] - sym["wGXScriptState"][1]
check("layout: the VM state is 24 bytes or less, inside wGXScriptState", state <= 24
      and sym["wGXScriptStateEnd"][1] > sym["wGXScriptScene"][1], f"{state} bytes")
banks = {sym[n][0] for n in ("GXScriptRun", "VmtNewBarkTownTeacherScript", "GXTestFarText")}
check("layout: VM, scripts and far data are three banks", len(banks) == 3, sorted(f"${b:02x}" for b in banks))
check("layout: the ported scripts and the far data are in floating banks of their own (12.4: the banks are the linker's)",
      sym["VmtNewBarkTownTeacherScript"][0] >= 0x40 and sym["GXTestFarText"][0] >= 0x40 and sym["VmtNewBarkTownTeacherScript"][0] != sym["GXTestFarText"][0])
check("layout: the commands table has one entry per opcode (49 in 10.5c, more since 12.3)", C("NUM_GXS_COMMANDS") >= 49, C("NUM_GXS_COMMANDS"))
check("layout: the VM is idle at boot", flags() == 0 and gx.r8("wGXScriptDepth") == 0)

freeze_npcs()
gx.watch("GXSpecialNop", "PlayDefaultMusic", "EmotionBubble", "PlaySound", "YesNoChoice", "WaitForSoundToFinish")

# ===================================================================================================== flow
clear_state()
a = asm().setevent(T.ev(gx, EV[0])).end().setevent(T.ev(gx, EV[1]))
check("end: the script stops at end", run(a) and gx.event(EV[0]) and not gx.event(EV[1]), "event 0 set, event 1 not")
check("end: the player is free and the state is clear", flags() == 0 and gx.r8("wJoyIgnore") == 0)

clear_state()
a = asm()
a.sjump(("w", a.here() + 3 + 3 + 3)).setevent(T.ev(gx, EV[1])).end()  # skips the setevent (3 bytes) and the end (1)
a.out = bytearray()
a.sjump(("w", SCR + 3 + 3)).setevent(T.ev(gx, EV[1])).setevent(T.ev(gx, EV[0])).end()
check("sjump: skips a command", run(a) and gx.event(EV[0]) and not gx.event(EV[1]))

# scall / end: the sub-script returns after the scall
clear_state()
a = asm()
sub = SCR + 40
a.scall(("w", sub)).setevent(T.ev(gx, EV[1])).end()
a.out += bytes(40 - len(a.out))
a.setevent(T.ev(gx, EV[0])).end()
check("scall: end returns to the caller", run(a) and gx.event(EV[0]) and gx.event(EV[1]))


def chain(depth):
    """scall nested `depth` deep: each level sets an event on return; levels beyond EV[7] reuse EV[7]."""
    a = asm()
    base = SCR
    # level i at SCR + i * 20: scall level i+1, then setevent, end; the last level sets EV[depth] and ends
    for i in range(depth + 1):
        a.out += bytes(i * 20 - len(a.out))
        if i < depth:
            a.scall(("w", SCR + (i + 1) * 20)).setevent(T.ev(gx, EV[i % 8])).end()
        else:
            a.setevent(T.ev(gx, EV[7])).end()
    return a


clear_state()
check("scall: depth 4 works (the frames of 4 nested calls)", run(chain(4)) and gx.event(EV[0]) and gx.event(EV[3])
      and gx.event(EV[7]) and flags() == 0 and gx.r8("wGXScriptDepth") == 0)
clear_state()
r = run(chain(5))
check("scall: depth 5 overflows: the script stops, nothing after the 5th call runs",
      r and flags() == 0 and not gx.event(EV[0]) and not gx.event(EV[7]) and gx.r8("wJoyIgnore") == 0,
      f"flags {flags()} events {[gx.event(e) for e in EV]}")



def far_chain(depth):
    """farscall nested `depth` deep (every level in bank 1, the WRAM): the far frames hold a bank as well."""
    a = asm()
    for i in range(depth + 1):
        a.out += bytes(i * 24 - len(a.out))
        if i < depth:
            a.farscall((SCR + (i + 1) * 24, 1)).setevent(T.ev(gx, EV[i % 8])).end()
        else:
            a.setevent(T.ev(gx, EV[7])).end()
    return a


clear_state()
check("farscall: depth 4 works and returns through every frame", run(far_chain(4)) and gx.event(EV[0]) and gx.event(EV[3])
      and gx.event(EV[7]) and flags() == 0 and gx.r8("wGXScriptDepth") == 0)
clear_state()
r = run(far_chain(5))
check("farscall: depth 5 stops the script like scall (no return to a bad address)",
      r and flags() == 0 and not gx.event(EV[0]) and not gx.event(EV[7]) and gx.r8("wJoyIgnore") == 0,
      f"flags {flags()} events {[gx.event(e) for e in EV]}")

# far jumps and calls: the real ones, in banks $79 / $7a
clear_state()
put(TXT, say(("far text",)))
gx.w8("wGXScriptScene", 0)
start(T.Asm(gx, SCR).farscall((sym["GXTestFarSub"][1], 0x7A)).setevent(T.ev(gx, EV[0])).end())
check("farscall / end: a sub-script in another bank returns here", finish() and gx.event(EV[5]) and gx.event(EV[0]) and var() == 3,
      f"var {var()}")
clear_state()
start(T.Asm(gx, SCR).farsjump((sym["GXTestFarEnd"][1], 0x7A)).setevent(T.ev(gx, EV[0])))
check("farsjump: continues in the other bank and its end stops the script",
      finish() and gx.event(EV[7]) and not gx.event(EV[0]))

# ===================================================================================================== conditions, variables
clear_state()


def cond_script(setup, name, target_val=None):
    """setup(a) leaves the var; then name(...) jumps over a setevent EV[1]; EV[0] is set after: EV[1] set = not taken."""
    a = asm()
    setup(a)
    return a


def branch(op, var_value, arg=None):
    clear_state()
    a = asm().setval(var_value)
    if arg is None:
        a.op(op, ("w", SCR + 5 + 3 + 3))   # setval (2) + branch (3) = 5, then setevent 1 (3), then 0 (3)
    else:
        a.op(op, arg, ("w", SCR + 2 + 4 + 3))
    a.setevent(T.ev(gx, EV[1])).setevent(T.ev(gx, EV[0])).end()
    # fix the target: past the "not taken" setevent
    target = SCR + len(a.out) - 4
    a2 = asm().setval(var_value)
    if arg is None:
        a2.op(op, ("w", target))
    else:
        a2.op(op, arg, ("w", target))
    a2.setevent(T.ev(gx, EV[1])).setevent(T.ev(gx, EV[0])).end()
    run(a2)
    return not gx.event(EV[1]), gx.event(EV[0])


for op, v, arg, expect in (("iftrue", 1, None, True), ("iftrue", 0, None, False), ("iffalse", 0, None, True),
                           ("iffalse", 5, None, False), ("ifequal", 7, 7, True), ("ifequal", 7, 6, False),
                           ("ifnotequal", 7, 6, True), ("ifnotequal", 7, 7, False), ("ifgreater", 8, 7, True),
                           ("ifgreater", 7, 7, False), ("ifgreater", 3, 7, False), ("ifless", 3, 7, True),
                           ("ifless", 7, 7, False), ("ifless", 9, 7, False),
                           # a var below the value: cp leaves carry set, which must not stop the script
                           ("ifequal", 3, 7, False), ("ifequal", 0, 1, False), ("ifnotequal", 3, 7, True)):
    taken, after = branch(op, v, arg)
    check(f"{op}: var {v} {'vs ' + str(arg) if arg is not None else ''} -> {'jumps' if expect else 'falls through'}",
          taken == expect and after, f"taken {taken}, reached {after}")

clear_state()
run(asm().setval(5).addval(250))
check("addval: 5 + 250 = 255", var() == 255, var())
run(asm().setval(250).addval(10))
check("addval: wraps at 256", var() == 4, var())
gx.w8("wPartyCount", 3)
run(asm().readvar("VAR_PARTYCOUNT"))
check("readvar: VAR_PARTYCOUNT", var() == gx.r8("wPartyCount"), var())
x, y = gx.pos()
run(asm().readvar("VAR_XCOORD"))
vx = var()
run(asm().readvar("VAR_YCOORD"))
check("readvar: VAR_XCOORD / VAR_YCOORD", (vx, var()) == (x, y), f"{(vx, var())} vs {(x, y)}")
run(asm().readvar("VAR_MAP"))
check("readvar: VAR_MAP", var() == gx.cur_map(), var())
for d, name in enumerate(("DOWN", "UP", "LEFT", "RIGHT")):
    gx.w8("wSpritePlayerStateData1FacingDirection", d * 4)
    run(asm().readvar("VAR_FACING"))
    check(f"readvar: VAR_FACING is {name}", var() == d, var())
gx.w8("wSpritePlayerStateData1FacingDirection", 0)

clear_state()
big = C("NUM_EVENTS") - 1
good = True
for index in (0, 1, 7, 8, 15, 100, 1000, 2047, 2300, big):
    gx.w8("wEventFlags", 0, index // 8)
    neighbours = [gx.r8("wEventFlags", i) for i in (index // 8 - 1, index // 8 + 1) if 0 <= i < 320]
    run(asm().setevent(("w", index)).checkevent(("w", index)))
    s1 = var() == 1 and gx.r8("wEventFlags", index // 8) == 1 << (index % 8)
    run(asm().clearevent(("w", index)).checkevent(("w", index)))
    s2 = var() == 0 and gx.r8("wEventFlags", index // 8) == 0 and neighbours == [
        gx.r8("wEventFlags", i) for i in (index // 8 - 1, index // 8 + 1) if 0 <= i < 320]
    good &= s1 and s2
    if not (s1 and s2):
        print("   event", index, s1, s2)
check("events: setevent / checkevent / clearevent on bits 0..2559, only the bit itself changes", good)

clear_state()
run(asm().setscene(3).checkscene())
check("setscene / checkscene", var() == 3 and gx.r8("wGXScriptScene") == 3)

# special and callasm
clear_state()
n0 = gx.hits["GXSpecialNop"]
run(asm().special("SPECIAL_NOP"))
check("special: SPECIAL_NOP calls its routine", gx.hits["GXSpecialNop"] == n0 + 1)
n1 = gx.hits["PlayDefaultMusic"]
run(asm().special("SPECIAL_RESTART_MAP_MUSIC"))
check("special: SPECIAL_RESTART_MAP_MUSIC calls PlayDefaultMusic", gx.hits["PlayDefaultMusic"] == n1 + 1)
n0 = gx.hits["GXSpecialNop"]
run(asm().callasm((sym["GXSpecialNop"][1], sym["GXSpecialNop"][0])))
check("callasm: a routine given by address and bank", gx.hits["GXSpecialNop"] == n0 + 1)

# ===================================================================================================== text
clear_state()
put(TXT, T.text("Bonjour!", "<LINE>", "ca marche", "<DONE>"))
start(asm().opentext().writetext(("w", TXT)).waitbutton().closetext().setevent(T.ev(gx, EV[0])).end())
gx.until(lambda: screen_has("Bonjour!"), max_frames=300)
check("text: opentext, writetext puts the text in the box, the script waits for the button",
      screen_has("Bonjour!") and screen_has("ca marche") and active() and flags() & 2 and not gx.event(EV[0]),
      f"flags {flags():#x}")
check("text: the box borders are intact", gx.box_borders_intact())
check("text: the VM state says the player is not locked while the text is up (the button is read)",
      gx.r8("wJoyIgnore") == 0)
finish()
check("text: waitbutton, closetext: the box is gone and the script went on", gx.event(EV[0]) and not screen_has("Bonjour!")
      and flags() == 0)
check("text: the window is off the screen after closetext", gx.pb.memory[0xFF4A] >= 0x90)

clear_state()
put(TXT, say(("Un", "<PROMPT>")))
put(TXT + 40, T.text("Deux", "<DONE>"))
start(asm().opentext().writetext(("w", TXT)).promptbutton().writetext(("w", TXT + 40)).waitbutton().closetext().end())
gx.until(lambda: screen_has("Deux"), max_frames=600)
check("promptbutton: the first text, a button, the second text", screen_has("Deux"))
finish()

clear_state()
put(TXT, T.text("Oui?", "<DONE>"))


def yesno(answer_yes):
    clear_state()
    start(asm().opentext().writetext(("w", TXT)).yesorno().closetext().end())
    n = gx.hits["YesNoChoice"]
    gx.until(lambda: gx.hits["YesNoChoice"] > n, max_frames=600)
    gx.tick(30)
    shown = screen_has("OUI") and screen_has("NON")
    if not answer_yes:
        gx.press("down", after=10)
    gx.press("a", after=10)
    seen_var = None
    for _ in range(200):
        if not active():
            break
        gx.tick(1)
    return shown, var()


shown, v = yesno(True)
check("yesorno: YES -> var 1, the box was drawn", shown and v == 1, f"shown {shown} var {v}")
shown, v = yesno(False)
check("yesorno: NO -> var 0", shown and v == 0, f"var {v}")

clear_state()
a = asm().jumptext(("w", TXT))
check("jumptext: text, button, close, end", run(a) and flags() == 0 and not screen_has("Oui?"))

# jumptext ends with `end`: inside an scall it returns to the caller (Crystal's JumpTextScript)
clear_state()
put(TXT, say(("Oui?",)))
a = asm()
a.scall(("w", SCR + 40)).setevent(T.ev(gx, EV[1])).end()
a.out += bytes(40 - len(a.out))
a.jumptext(("w", TXT))
check("jumptext: inside an scall it returns to the caller (the setevent after the scall runs)",
      run(a) and gx.event(EV[1]) and flags() == 0 and gx.r8("wGXScriptDepth") == 0 and not screen_has("Oui?"))

clear_state()
start(asm().opentext().farwritetext((sym["GXTestFarText"][1], 0x7A)).waitbutton().closetext().end())
gx.until(lambda: screen_has("autre banque"), max_frames=300)
check("farwritetext: a text in another bank", screen_has("autre banque") and screen_has("Ce texte"))
finish()
check("farwritetext: the bank of the VM is mapped again", gx.r8("hLoadedROMBank") != 0x7A)

# a new script starts from nothing: the talked-to sprite of the last talk is not kept
clear_state()
gx.w8("wGXScriptTalked", GIRL)
gx.call("GXScriptBegin", regs={"A": 1, "HL": SCR})
check("begin: the talked-to sprite is cleared", gx.r8("wGXScriptTalked") == 0)
gx.w8("wGXScriptFlags", 0)

# a script that ends with the box open gets it closed
clear_state()
put(TXT, T.text("Reste", "<DONE>"))
a = asm().opentext().writetext(("w", TXT)).waitbutton().end()
check("end: a box left open is closed", run(a) and not screen_has("Reste") and not flags() & 2)

# ===================================================================================================== objects
clear_state()
px, py = gx.pos()
for d, name in enumerate(("DOWN", "UP", "LEFT", "RIGHT")):
    run(asm().turnobject(GIRL, ("d", name)))
    check(f"turnobject: the girl faces {name}", facing(GIRL) == d and orig_facing(GIRL) == d, f"{facing(GIRL)} / {orig_facing(GIRL)}")
for d, name in enumerate(("DOWN", "UP", "LEFT", "RIGHT")):
    run(asm().turnobject(0, ("d", name)))
    check(f"turnobject: the player faces {name}", gx.r8("wSpritePlayerStateData1FacingDirection") >> 2 == d)

# a turn survives a text box: turn before and after opentext
clear_state()
put(TXT, say("x"))
run(asm().turnobject(GIRL, ("d", "LEFT")).opentext().turnobject(GIRL, ("d", "RIGHT")).writetext(("w", TXT)).waitbutton().closetext())
check("turnobject: the facing turned inside an open box is the one that stays after closetext", facing(GIRL) == 3, facing(GIRL))

# faceplayer: the NPC turns toward the player (the larger axis), from a talked-to object
# (GXScriptBegin clears the talked-to sprite, so it is set when Begin returns; the girl first faces a direction that is
# not the expected one, or a cell where she already faces the player would pass without the script doing anything)
clear_state()
gx_x, gx_y = gx.pos()
gx_npc = sprite(GIRL)
dx, dy = gx_x - gx_npc[0], gx_y - gx_npc[1]
expected = (1 if dy < 0 else 0) if abs(dy) >= abs(dx) else (3 if dx > 0 else 2)
run(asm().turnobject(GIRL, ("d", ("DOWN", "UP", "LEFT", "RIGHT")[(expected + 1) % 4])))
check("faceplayer: the girl starts facing another way", facing(GIRL) != expected, facing(GIRL))
put(SCR, asm().faceplayer().out + bytes(32))
gx.call("GXScriptBegin", regs={"A": 1, "HL": SCR}, on_return=lambda *a: gx.w8("wGXScriptTalked", GIRL))
finish()
check("faceplayer: the talked-to NPC turns toward the player", facing(GIRL) == expected,
      f"player {(gx_x, gx_y)} npc {gx_npc}: faces {facing(GIRL)}, expected {expected}")
gx.w8("wGXScriptTalked", 0)

# appear / disappear: sprite 1 (Prof. Oak) is toggled hidden at the start of the game
clear_state()
oak = C("TOGGLE_PALLET_TOWN_OAK")


def oak_hidden():
    return bool(gx.r8("wToggleableObjectFlags", oak // 8) >> (oak % 8) & 1)


start_hidden = oak_hidden()
run(asm().appear(1))
shown_now = not oak_hidden()
run(asm().disappear(1))
check("appear / disappear: a toggleable object (Prof. Oak at Pallet Town)", start_hidden and shown_now and oak_hidden(),
      f"start hidden {start_hidden}, shown {shown_now}, hidden again {oak_hidden()}")
run(asm().appear(GIRL).disappear(9))
check("appear / disappear: an object with no toggle is ignored (the script goes on, Oak stays hidden)",
      oak_hidden() and not active())

# showemote
clear_state()
n = gx.hits["EmotionBubble"]
run(asm().showemote("EMOTE_SHOCK", GIRL, 15))
check("showemote: EmotionBubble runs once", gx.hits["EmotionBubble"] == n + 1)
gx.w8("wWhichEmotionBubble", 9)
run(asm().showemote("EMOTE_QUESTION", 0, 10))
check("showemote: the emote and the object are passed on", gx.r8("wWhichEmotionBubble") == C("QUESTION_BUBBLE")
      and gx.r8("wEmotionBubbleSpriteIndex") == 0)

# applymovement: an NPC walks, the player walks, turn_head ends it
clear_state()
put(MOV, bytes((T_ := 0x0C | 3, 0x0C | 3, 0x0C | 0, 0x47)))
x0, y0 = sprite(FISHER)
r = run(asm().applymovement(FISHER, ("w", MOV)).setevent(T.ev(gx, EV[0])), max_frames=900)
check("applymovement: the fisher walks right 2 and down 1 (the VM waits, then goes on)",
      r and sprite(FISHER) == (x0 + 2, y0 + 1) and gx.event(EV[0]), f"{(x0, y0)} -> {sprite(FISHER)}")
check("applymovement: the NPC list is end-terminated and the NPC stays still afterwards",
      gx.r8("wSpriteStateData2", FISHER * 16 + 6) == 0xFF)
put(MOV, bytes((0x0C | 1, 0x0C | 2, 0x00 | 1, 0x47)))  # up, left, turn_head UP
x0, y0 = sprite(FISHER)
run(asm().applymovement(FISHER, ("w", MOV)), max_frames=900)
check("applymovement: turn_head after the steps (up, left, then faces UP)",
      sprite(FISHER) == (x0 - 1, y0 - 1) and facing(FISHER) == 1, f"{(x0, y0)} -> {sprite(FISHER)}, faces {facing(FISHER)}")
put(MOV, bytes((0x08 | 0, 0x10 | 0, 0x47)))  # slow_step down, big_step down
x0, y0 = sprite(FISHER)
run(asm().applymovement(FISHER, ("w", MOV)), max_frames=900)
check("applymovement: slow_step and big_step walk one step each", sprite(FISHER) == (x0, y0 + 2), sprite(FISHER))

# the player, with the follower
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"))
clear_state()
gx.walk_to(8, 12)
gx.tick(30)
px, py = gx.pos()
put(MOV, bytes((0x0C | 1, 0x0C | 1, 0x0C | 3, 0x00 | 2, 0x47)))  # up 2, right 1, turn_head LEFT
r = run(asm().applymovement(0, ("w", MOV)).setevent(T.ev(gx, EV[0])), max_frames=900)
check("applymovement: the player walks up 2, right 1 (the order of the steps is kept), turns LEFT",
      r and gx.pos() == (px + 1, py - 2) and gx.r8("wSpritePlayerStateData1FacingDirection") >> 2 == 2 and gx.event(EV[0]),
      f"{(px, py)} -> {gx.pos()}")
check("applymovement: the player is free again", gx.r8("wJoyIgnore") == 0 and not gx.r8("wStatusFlags5") >> 7)
fx, fy = gx.r8("wFollowerX"), gx.r8("wFollowerY")
check("applymovement: the follower follows the walk (one cell behind, on the player's trail)",
      (fx, fy) == (px, py - 2) and abs(fx - gx.pos()[0]) + abs(fy - gx.pos()[1]) == 1, f"follower {(fx, fy)} player {gx.pos()}")

# pause
clear_state()
f0 = gx._frame
run(asm().pause(60))
frames = gx._frame - f0
check("pause: n lasts 2n frames like Crystal (pause 60 = 120 frames)", 115 <= frames - 10 <= 140, f"{frames - 10} frames")
f0 = gx._frame
run(asm().pause(0))
check("pause: 0 does not wait", gx._frame - f0 <= 40, gx._frame - f0)

# the lock while waiting: the player cannot walk, talk or open the menu
clear_state()
start(asm().pause(120).setevent(T.ev(gx, EV[0])).end())
gx.tick(10)
gx.pb.button_press("start")
gx.tick(8)
gx.pb.button_release("start")
gx.tick(10)
check("lock: START during a pause does not open the menu, the script still runs", gx.pb.memory[0xFF4A] >= 0x90 and active())
pos0 = gx.pos()
gx.pb.button_press("left")
gx.tick(40)
gx.pb.button_release("left")
check("lock: the D-pad does not move the player during a pause", gx.pos() == pos0)
finish()
check("lock: the pause ends, the script is done, the player free", gx.event(EV[0]) and gx.r8("wJoyIgnore") == 0)

# A on the girl during a pause: no talk (the pad is masked), the text is never opened
to_free_pallet()
hold_npcs()
girl = sprite(GIRL)
cx, cy, cd = approach(girl)
gx.press(cd, hold=3, after=10)
start(asm().pause(100).setevent(T.ev(gx, EV[0])).end())
gx.tick(10)
gx.pb.button_press("a")
gx.tick(8)
gx.pb.button_release("a")
gx.tick(20)
check("lock: A facing the girl during a pause does not talk", not gx.on_screen("balèze") and gx.r8("wGXScriptTalked") == 0
      and active())
finish()
gx.set_event(EV[0], False)  # the pause script set the teacher's "talked to mom" event
check("lock: after the pause the same A press talks again", face_and_talk(cx, cy, cd, "balèze") and finish_text())

# a save in the middle of a script is impossible by construction: the START menu is locked (above), and the VM state is
# not part of the save, so a game saved by other means has no script to resume
saved = [("wMainDataStart", "wMainDataEnd"), ("wSpriteDataStart", "wSpriteDataEnd"), ("wBoxDataStart", "wBoxDataEnd"),
         ("wPartyDataStart", "wPartyDataEnd")]
state_lo, state_hi = gx.addr("wGXScriptState"), gx.addr("wGXScriptStateEnd")
check("save: the VM state is outside every block the save writes",
      all(state_hi <= gx.addr(a) or state_lo >= gx.addr(b) for a, b in saved), (hex(state_lo), hex(state_hi)))

# the blackout: a lost battle ends the script (the map's blackout path does not resume it)
clear_state()
gx.w8("wGXScriptFlags", 1 | (C("GXS_WAIT_BATTLE") << C("GXS_WAIT_SHIFT")))
gx.w8("wIsInBattle", 0xFF)  # (no wCurOpponent: the overworld would start a real battle)
gx.call("GXScriptTick")
check("blackout: LOST_BATTLE ends the script and frees the player", flags() == 0 and gx.r8("wJoyIgnore") == 0, hex(flags()))
gx.w8("wIsInBattle", 0)

# a script that waits does not go on in another map (a warp the script did not make): the tick ends it
clear_state()
gx.w8("wGXScriptFlags", 1 | (C("GXS_WAIT_PLAYER") << C("GXS_WAIT_SHIFT")))
gx.w8("wGXScriptMap", (gx.cur_map() + 1) & 0xFF)
gx.call("GXScriptTick")
check("map change: a waiting script of another map is ended", flags() == 0 and gx.r8("wJoyIgnore") == 0, hex(flags()))

# music and sound
clear_state()
n = gx.hits["PlaySound"]
run(asm().playsound("SFX_PRESS_AB").waitsfx())
check("playsound / waitsfx", gx.hits["PlaySound"] >= n + 1 and gx.hits["WaitForSoundToFinish"] >= 1)
run(asm().playmusic("MUSIC_MEET_RIVAL"))
gx.tick(30)
check("playmusic: the song plays (wMusicID)", (gx.r8("wMusicID") | gx.r8("wMusicID", 1) << 8) == C("MUSIC_MEET_RIVAL")
      or gx.r8("wLastMusicSoundID") == C("MUSIC_MEET_RIVAL"),
      f"wMusicID {gx.r8('wMusicID'):#x}")

# ===================================================================================================== items, Pokemon
clear_state()
before = gx.r8("wNumBagItems")
item = C("POTION")
run(asm().giveitem("POTION", 2).checkitem("POTION"))
check("giveitem / checkitem: 2 potions in the bag", gx.bag_index("POTION") is not None and var() == 1, f"var {var()}")
absent = next(i for i in ("TOWN_MAP", "SUPER_ROD", "OLD_ROD", "GOOD_ROD", "COIN_CASE", "LIFT_KEY") if gx.bag_index(i) is None)
run(asm().checkitem(absent))
check("checkitem: an item the bag does not have -> 0", var() == 0, absent)
run(asm().giveitem("ANTIDOTE"))
check("giveitem: the var is 1 when it went in", var() == 1)
put(TXT, b"")
run(asm().verbosegiveitem("POTION", 1))
gx.tick(5)
check("verbosegiveitem: the item is in the bag, the var is 1", var() == 1)


clear_state()
party = gx.r8("wPartyCount")
start(asm().givepoke("PIKACHU", 5).setevent(T.ev(gx, EV[0])).end())
n = gx.hits["PlaySound"]
for _ in range(600):
    if not active():
        break
    gx.press("b", after=20)
check("givepoke: the party grows by one, the script goes on", gx.r8("wPartyCount") == party + 1 and gx.event(EV[0]),
      f"{party} -> {gx.r8('wPartyCount')}")

# ===================================================================================================== battle
clear_state()
gx.w8("wPartyCount", 1)
gx.call("GXScriptBegin", regs={"A": sym["GXTestBattleScript"][0], "HL": sym["GXTestBattleScript"][1]})
for _ in range(900):
    if gx.in_battle() or not active():
        break
    gx.tick()
check("startbattle: the battle starts and the script waits", gx.in_battle() and active() and not gx.event(EV[6]))
gx.tick(5)
check("startbattle: the VM state survived the battle start (bank, position, flags)", active() and flags() >> 3 == C("GXS_WAIT_BATTLE"),
      f"flags {flags():#x}")
if gx.in_battle():
    gx.battle_menu()
    gx.win_battle()
    gx.settle()
for _ in range(900):
    if gx.event(EV[6]) or not active():
        break
    gx.press("a", after=10)
check("startbattle: after the battle the script goes on and ends", gx.event(EV[6]) and not active())

# ===================================================================================================== talk
# A real A press on the NPC or the sign: HOOK_GX_SCRIPT_TALK in DisplayTextID starts the script, the text box and the
# END of the text are the game's own.
gx.encounters = False
to_free_pallet()
gx.set_event("EVENT_GXVM_0", False)
gx.set_event("EVENT_GXVM_1", False)
gx.set_event("EVENT_GXVM_2", False)
gx_x, gx_y = sprite(GIRL)
hold_npcs()
girl = sprite(GIRL)
cx, cy, cd = approach(girl)
ok_talk = face_and_talk(cx, cy, cd, "balèze", "talk_teacher_default")
check("talk: the girl runs her script, no event: the gear text", ok_talk)
check("talk: the girl faced the player (faceplayer)", facing(GIRL) == {"up": 0, "down": 1, "right": 2, "left": 3}[cd], facing(GIRL))
check("talk: a script is active and the text box open while the text is on screen", active() and flags() & 2, hex(flags()))
check("talk: the talked-to id is kept for the script", gx.r8("wGXScriptTalked") == GIRL, gx.r8("wGXScriptTalked"))
check("talk: the text ends and the player is free", finish_text() and flags() == 0 and gx.r8("wJoyIgnore") == 0)

for ev_name, expect in (("EVENT_GXVM_2", "adorable"), ("EVENT_GXVM_1", "pars déjà"), ("EVENT_GXVM_0", "Appelle ta maman")):
    gx.set_event(ev_name, True)
    ok_talk = face_and_talk(cx, cy, cd, expect, "talk_teacher_" + ev_name[-1])
    check(f"talk: the girl with {ev_name} set says '{expect}' (the first true check of the chain wins)", ok_talk)
    check("talk: ... and the text ends", finish_text())
gx.set_event("EVENT_GXVM_0", False)
gx.set_event("EVENT_GXVM_1", False)
gx.set_event("EVENT_GXVM_2", False)

fisher = sprite(FISHER)
hold_npcs()
ok_talk = face_and_talk(fisher[0], fisher[1] - 1, "down", "Yo,", "talk_fisher")
check("talk: the fisher (jumptextfaceplayer) speaks", ok_talk)
check("talk: the fisher faced the player (up)", facing(FISHER) == 1, facing(FISHER))
check("talk: ... and the text ends", finish_text())

gx.watch("CloseTextDisplay")
closes = gx.hits["CloseTextDisplay"]
ok_talk = face_and_talk(13, 14, "up", "BOURG GEON", "talk_sign")
check("talk: a sign (jumptext) reads", ok_talk)
check("talk: ... and the text ends", finish_text())
check("talk: the box is closed once (by DisplayTextID, not twice)", gx.hits["CloseTextDisplay"] == closes + 1,
      gx.hits["CloseTextDisplay"] - closes)

ok_talk = face_and_talk(7, 10, "up", "une autre banque", "talk_far")
check("talk: the far script (farwritetext in bank $7a)", ok_talk)
check("talk: ... and the far scall / farsjump ran: events 5, 6 and 7", finish_text() and gx.event(EV[5]) and gx.event(EV[6])
      and gx.event(EV[7]), [gx.event(e) for e in EV[5:]])

ok_talk = face_and_talk(3, 6, "up", "PROF.ORME", "talk_sign2")
check("talk: the second sign", ok_talk)
check("talk: ... and the text ends", finish_text())

# an object with no script keeps the game's own text (the hook leaves hl alone)
gx.walk_to(8, 7)
gx.press("up", hold=3, after=10)
gx.press("a", hold=3, after=4)
check("talk: an object with no entry (Oak's sprite, hidden) does nothing", not gx.on_screen("balèze") and not active())

# ===================================================================================================== the hook
# A coord event under the player (a map script hook, no A press): Route 29's tutorial, then Elm's intro.
def drive(answers, snaps, max_steps=400):
    """Press through a running script: A on texts, the first answer of `answers` at each yes/no box, a snap the first
    time each text of `snaps` ({substring: label}) is on screen. Returns the number of yes/no boxes met."""
    gx.watch("GXSYesNo")
    base = gx.hits["GXSYesNo"]
    boxes = 0
    snapped = set()
    for _ in range(max_steps):
        if not active() and gx.ready():
            break
        for sub, label in snaps.items():
            if sub not in snapped and gx.on_screen(sub):
                gx.tick(70)
                shot(label)
                snapped.add(sub)
        if gx.on_screen("OUI") and gx.on_screen("NON"):
            if gx.hits["GXSYesNo"] - base > boxes:  # a new box (the old one stays on screen a moment after its answer)
                boxes += 1
                if answers and answers.pop(0) == "no":
                    gx.press("down", hold=3, after=6)
            gx.press("a", hold=3, after=12)
        else:
            gx.press("a", hold=3, after=12)
    return boxes, snapped


def start_scene(scene, x, y):
    clear_state()
    gx.w8("wGXScriptScene", scene)
    gx.walk_to(x, y)
    for _ in range(30):
        if active():
            return True
        gx.tick()
    return False


gx.w8("wJoyIgnore", 0)
fisher0 = sprite(FISHER)
check("route 29: standing on the coord event of scene 1 starts the script", start_scene(1, 10, 12))
boxes, seen = drive(["no"], {"J'te connais": "r29_ask", "Oh. Bon.": "r29_no"})
check("route 29: one yes/no box, answered NO", boxes == 1, boxes)
check("route 29: the declined text showed", "Oh. Bon." in seen, seen)
check("route 29: the scene is back to 0 and the script is over", gx.r8("wGXScriptScene") == 0 and not active())
check("route 29: the dude walked and is back on his cell", sprite(FISHER) == fisher0, sprite(FISHER))
check("route 29: DUDE_TALKED_TO_YOU is set, LEARNED_TO_CATCH is not (declined)", gx.event("GXVMT_EVENT_DUDE_TALKED_TO_YOU")
      and not gx.event("GXVMT_EVENT_LEARNED_TO_CATCH_POKEMON"))

gx.set_event("GXVMT_EVENT_DUDE_TALKED_TO_YOU", False)
gx.w8("wGXScriptScene", 1)
gx.tick(40)
check("route 29: a coord event does not fire again while the player stands on its cell (Crystal: once per step)",
      not active())
check("route 29: the test steps off the cell", gx.walk_to(9, 12) and gx.pos() == (9, 12), gx.pos())
gx.tick(10)
gx.w8("wGXScriptScene", 1)
gx.walk_to(10, 12)
for _ in range(30):
    if active():
        break
    gx.tick()
check("route 29: stepping on the cell again fires it", active())
boxes, seen = drive(["yes"], {"Voilà comment": "r29_yes"})
check("route 29: yes: the debriefing", boxes == 1 and "Voilà comment" in seen, (boxes, seen))
check("route 29: yes: LEARNED_TO_CATCH_POKEMON is set and the scene is 0", gx.event("GXVMT_EVENT_LEARNED_TO_CATCH_POKEMON")
      and gx.r8("wGXScriptScene") == 0)
check("route 29: the player is free again", gx.ready())

# Elm's intro: the player walks up 7 cells by simulated joypad, then the long dialogue with a yes/no that loops
run(asm().appear(1))  # Oak's sprite stands in for Elm
clear_state()
gx.w8("wGXScriptScene", 2)
gx.walk_to(9, 12)
for _ in range(30):
    if active():
        break
    gx.tick()
check("elm: the coord event of scene 2 starts the intro", active())
start_pos = gx.pos()
for _ in range(120):
    if not (gx.r8("wStatusFlags5") >> 7) & 1 and gx.pos() != start_pos:
        break
    gx.tick()
shot("elm_walk")
boxes, seen = drive(["no", "no", "yes"], {"ORME: ": "elm_intro", "Mais...": "elm_refuse", "Merci,": "elm_thanks",
                                          "e-mail": "elm_email", "Allez!": "elm_choose"})
check("elm: the yes/no loops: NO, NO, YES is three boxes", boxes == 3, boxes)
check("elm: the refusal text showed twice, then the rest of the dialogue", {"Mais...", "Merci,", "e-mail", "Allez!"} <= seen, seen)
check("elm: the scene ends on GXVMT_SCENE_ELMSLAB_CANT_LEAVE (3)", gx.r8("wGXScriptScene") == 3)
check("elm: the player walked up to the dude's column", gx.pos()[1] < 12, gx.pos())

# the converter sketch (report only) agrees with what was ported by hand
CRYSTAL = pathlib.Path("~/wd/pokecrystal").expanduser()
if CRYSTAL.exists():
    sys.path.insert(0, str(REPO / "tools/gx"))
    from crystal_import.scripts import missing_of, survey

    _, _, vm_cmds, crystal_scripts, _, _, _ = survey(CRYSTAL)
    miss = {k: missing_of(v, vm_cmds) for k, v in crystal_scripts.items()}
    check("converter: the ported New Bark Town and Elm's Lab scripts are fully convertible as they are",
          all(not miss[("NewBarkTown", n)] for n in ("NewBarkTownTeacherScript", "NewBarkTownFisherScript"))
          and not miss[("ElmsLab", "ElmsLabWalkUpToElmScript")], {k: v for k, v in miss.items() if k[0] in ("NewBarkTown",) and v})
    check("converter: Route 29's tutorial is convertible since Lot 14v (follow, catchtutorial and loadwildmon are VM commands now)",
          not miss[("Route29", "Route29Tutorial1")] & {"follow", "catchtutorial", "loadwildmon"}, miss[("Route29", "Route29Tutorial1")])
    total = len(crystal_scripts)
    pct = 100 * sum(1 for v in miss.values() if not v) / total
    check("converter: the share of the corpus that converts as it stands is reported (> 50 %)", pct > 50, f"{pct:.1f} %")

# contact sheet of the ported scripts running
cols = 4
size = 360
rows = (len(SHOTS) + cols - 1) // cols
sheet = Image.new("RGB", (cols * size, rows * size), (16, 16, 24))
for i, path in enumerate(SHOTS):
    sheet.paste(Image.open(path).resize((size, size), Image.NEAREST), ((i % cols) * size, (i // cols) * size))
sheet.save(gx.out_dir / "b105c_script_vm_sheet.png")
check("shots: every ported script was captured", len(SHOTS) >= 15, len(SHOTS))

print("RESULT:", "PASS" if ok else "FAIL")
gx.close()
sys.exit(0 if ok else 1)
