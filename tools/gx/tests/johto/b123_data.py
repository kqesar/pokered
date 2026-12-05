"""B12.3 (data family): the script VM's commands about its own data (docs/script-vm.md "Lot 12.3"), debug ROM.

  layout     the release ROM has the VM code (Lot 16); every opcode of 10.5c keeps its number (the new ones come after $30)
  std        jumpstd / callstd (a real std script, a parked one, an id past the table)
  sdefer     the deferred script runs after the one that deferred it
  scenes     setscene writes the Johto block, setmapscene / checkmapscene by slot (the slot $ff answers $ff)
  vars       random, readmem / writemem / loadmem, writevar BATTLETYPE, readvar of the new variables
  flags      engine flags: Johto and Kanto badges, a Fly point and a daily flag in the Johto block's SRAM, parked and
             always-set flags
  time       checktime for each period and mask
  items      takeitem (enough, not enough, absent)
  money      givemoney / takemoney / checkmoney (more, exact, less), the cap, Mom's money; the coins the same
  buffers    getnum, getmonname, getitemname, gettrainername, getstring, itemnotify"""
import sys
import pathlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from gxvm_session import VMSession

s = VMSession("b123_data")
gx = s.gx
C = s.C
sym = gx.sym
EV = s.EV
asm = s.asm
run = s.run
var = s.var

# ===================================================================================================== layout
rel_sym = (gx.src / "pokered.sym").read_text()
s.check("layout: the VM routines are in the release ROM (Lot 16: Johto is released)", all(f" {n}" in rel_sym for n in ("GXSJumpStd", "GXEngineFlagLocate", "GXStdNurse")),
        "release symbol file")
old = ["end", "sjump", "scall", "farsjump", "farscall", "iffalse", "iftrue", "ifequal", "ifnotequal", "ifgreater", "ifless", "setval",
       "addval", "readvar", "checkevent", "setevent", "clearevent", "checkscene", "setscene", "special", "callasm", "opentext",
       "closetext", "writetext", "farwritetext", "waitbutton", "promptbutton", "yesorno", "jumptext", "jumptextfaceplayer",
       "faceplayer", "turnobject", "applymovement", "showemote", "appear", "disappear", "playmusic", "playsound", "waitsfx",
       "pause", "giveitem", "verbosegiveitem", "checkitem", "givepoke", "warp", "loadtrainer", "startbattle",
       "reloadmapafterbattle", "givepoke16"]
s.check("layout: the 49 opcodes of 10.5c and 11.4 f keep their numbers", all(C("gxs_" + n) == i for i, n in enumerate(old)))
s.check("layout: the new opcodes follow $30 without a hole", C("gxs_jumpstd") == 0x31 and C("NUM_GXS_COMMANDS") > 0x31
        and C("NUM_GXS_COMMANDS") <= 256, C("NUM_GXS_COMMANDS"))
s.check("layout: the 10.5c readvar ids keep their numbers", [C(n) for n in ("VAR_PARTYCOUNT", "VAR_FACING", "VAR_XCOORD",
                                                                          "VAR_YCOORD", "VAR_MAP")] == [0, 1, 2, 3, 4])
s.check("layout: the state is still 39 bytes, the spare ones named", sym["wGXScriptStateEnd"][1] - sym["wGXScriptState"][1] == 39
        and sym["wGXScriptStateEnd"][1] - sym["wGXScriptSpare"][1] == 8)

gx.watch("PlayCry")

# ===================================================================================================== std scripts
s.clear_state()
ok = run(asm().op("jumpstd", "DifficultBookshelfScriptStdScript").setevent(s.ev(EV[1])))
s.check("jumpstd: a std script runs its text and ends (nothing after the jump runs)", ok and not gx.event(EV[1]) and s.flags() == 0)
s.clear_state()
s.start(asm().op("jumpstd", "DifficultBookshelfScriptStdScript"))
gx.until(lambda: s.on_screen("livres"), max_frames=300)
s.check("jumpstd: the bookshelf text is French and on screen", s.on_screen("livres") and s.on_screen("rempli"))
s.finish()
s.clear_state()
ok = run(asm().op("callstd", "TVScriptStdScript").setevent(s.ev(EV[0])).end())
s.check("callstd: the std script returns to the caller", ok and gx.event(EV[0]) and s.flags() == 0 and gx.r8("wGXScriptDepth") == 0)
s.clear_state()
ok = run(asm().op("jumpstd", "AskNumber1MScriptStdScript").setevent(s.ev(EV[1])))
s.check("jumpstd: a parked std script (the phone) ends without a fault", ok and not gx.event(EV[1]) and s.flags() == 0)
s.clear_state()
ok = run(asm().op("jumpstd", C("NUM_STD_SCRIPTS")).setevent(s.ev(EV[1])))
s.check("jumpstd: an id past the table stops the script", ok and not gx.event(EV[1]) and s.flags() == 0)
s.clear_state()
ok = run(asm().op("callstd", 200).setevent(s.ev(EV[1])))
s.check("callstd: an id past the table stops the script, the player is free", ok and not gx.event(EV[1]) and s.flags() == 0
        and gx.r8("wJoyIgnore") == 0)

# ===================================================================================================== sdefer
s.clear_state()
a = asm()
sub = s.SCR + 60
a.setval(1).sdefer(("w", sub)).setevent(s.ev(EV[0])).end().setevent(s.ev(EV[7]))
a.out += bytes(60 - len(a.out))
a.setval(9).setevent(s.ev(EV[1])).end()
ok = run(a)
s.check("sdefer: the script that deferred ends first, then the deferred one runs", ok and gx.event(EV[0]) and gx.event(EV[1])
        and not gx.event(EV[7]) and var() == 9 and s.flags() == 0 and gx.r8("wGXScriptDefer") == 0,
        f"var {var()} defer {gx.r8('wGXScriptDefer')}")
s.clear_state()
a = asm()
a.scall(("w", s.SCR + 30)).setevent(s.ev(EV[1])).end()
a.out += bytes(30 - len(a.out))
a.sdefer(("w", s.SCR + 60)).end()
a.out += bytes(60 - len(a.out))
a.setevent(s.ev(EV[2])).end()
ok = run(a)
s.check("sdefer: inside an scall it waits for the outermost end", ok and gx.event(EV[1]) and gx.event(EV[2]) and s.flags() == 0)

# ===================================================================================================== scenes
s.init_johto_block()
s.clear_state()
gx.w8("wGXScriptSlot", 3)  # the slot 2 (offset 3 in the block)
gx.w8("wGXScriptScene", 0)
run(asm().setscene(5).checkscene())
s.check("setscene: the cache and the Johto block's byte (offset 1 + slot)", var() == 5 and gx.r8("wGXScriptScene") == 5
        and s.sram_johto(3)[0] == 5 and s.sram_johto(0)[0] == 1 and s.sram_johto(1, 2) == bytes(2),
        f"var {var()} sram {s.sram_johto(0, 6).hex()}")
s.clear_state()
gx.w8("wGXScriptSlot", 3)
gx.w8("wGXScriptScene", 5)
run(asm().op("setmapscene", 9, 7).op("checkmapscene", 9))
s.check("setmapscene / checkmapscene: another map's slot, the cache untouched", var() == 7 and s.sram_johto(10)[0] == 7
        and gx.r8("wGXScriptScene") == 5, f"var {var()}")
s.clear_state()
gx.w8("wGXScriptSlot", 3)
run(asm().op("setmapscene", 2, 4).checkscene())
s.check("setmapscene: the current map's slot also moves the cache", var() == 4 and s.sram_johto(3)[0] == 4, f"var {var()}")
s.clear_state()
run(asm().op("setmapscene", 0xFF, 3).op("checkmapscene", 0xFF))
s.check("setmapscene / checkmapscene: a map with no scene byte (slot $ff): nothing written, $ff read",
        var() == 0xFF and s.sram_johto(1, 56) == bytes([0, 0, 4]) + bytes([0] * 6) + bytes([7]) + bytes(46),
        s.sram_johto(1, 14).hex())
s.clear_state()
gx.w8("wGXScriptSlot", 0)
gx.w8("wGXScriptScene", 0)
before = s.sram_johto(0, 64)
run(asm().setscene(9).checkscene())
s.check("setscene: a map with no slot keeps the scene in the cache only (the 10.5c behaviour)", var() == 9
        and s.sram_johto(0, 64) == before)

# ===================================================================================================== variables
s.clear_state()
run(asm().op("random", 0))
s.check("random 0 leaves the var 0", var() == 0)
run(asm().op("random", 1))
s.check("random 1 is always 0", var() == 0)
seen = {n: set() for n in (2, 6, 100, 255)}
bad = False
for n in seen:
    for _ in range(60 if n > 6 else 120):  # (24 draws miss a face of the die one run in 13)
        run(asm().op("random", n))
        seen[n].add(var())
        bad |= var() >= n
s.check("random n: always below n", not bad)
s.check("random 6: every value 0..5 turns up in 120 draws", seen[6] == set(range(6)), sorted(seen[6]))
s.check("random 100: the draws spread (at least 25 different of 60)", len(seen[100]) >= 25, len(seen[100]))

s.clear_state()
A = s.SCR + 900
gx.set_mem(A, 0x5A)
run(asm().op("readmem", ("w", A)))
s.check("readmem: the var is the byte at the address", var() == 0x5A, var())
run(asm().setval(0x33).op("writemem", ("w", A)))
s.check("writemem: the byte is the var", gx.mem(A) == 0x33)
run(asm().op("loadmem", ("w", A), 0x77))
s.check("loadmem: the byte is the value", gx.mem(A) == 0x77)
run(asm().setval(1).op("writevar", "VAR_BATTLETYPE"))
s.check("writevar VAR_BATTLETYPE 1: the can-lose bit is set", gx.r8("wGXScriptFlags2") >> C("GXS2_CANLOSE") & 1 == 1)
gx.w8("wGXScriptFlags2", 0xFF)
run(asm().setval(0).op("writevar", "VAR_BATTLETYPE"))
s.check("writevar VAR_BATTLETYPE 0: the bit is cleared and the others are not touched", gx.r8("wGXScriptFlags2") == 0xFF & ~(1 << C("GXS2_CANLOSE")))
gx.w8("wGXScriptFlags2", 0)

# readvar of the new variables
gx.w8("wBattleResult", 2)
run(asm().readvar("VAR_BATTLERESULT"))
s.check("readvar: VAR_BATTLERESULT", var() == 2, var())
for p in (0, 1, 2):
    gx.w8("wTimeOfDay", p)
    run(asm().readvar("VAR_TIMEOFDAY"))
    s.check(f"readvar: VAR_TIMEOFDAY {p}", var() == p, var())
gx.w8("hHours", 17)
run(asm().readvar("VAR_HOUR"))
s.check("readvar: VAR_HOUR", var() == 17, var())
for day, want in ((0, 0), (1, 1), (6, 6), (7, 0), (8, 1), (200, 4)):
    gx.w8("wCurDay", day)
    run(asm().readvar("VAR_WEEKDAY"))
    s.check(f"readvar: VAR_WEEKDAY of day {day} is {want}", var() == want, var())
gx.w8("wJohtoBadges", 0b10110000)
gx.w8("wObtainedBadges", 0b00000111)
run(asm().readvar("VAR_BADGES"))
s.check("readvar: VAR_BADGES counts the Johto badges only (Lot 14a: a Kanto champion has 8 more, Crystal's gyms act on the 6th and 7th)", var() == 3, var())
n_own = bin(gx.r8("wPokedexOwned", 0)).count("1")
for i in range(gx.addr("wPokedexOwnedEnd") - gx.addr("wPokedexOwned")):
    gx.w8("wPokedexOwned", 0, i)
    gx.w8("wPokedexSeen", 0, i)
gx.w8("wPokedexOwned", 0b00101101, 0)
gx.w8("wPokedexOwned", 0b00000011, 3)
gx.w8("wPokedexSeen", 0xFF, 1)
run(asm().readvar("VAR_DEXCAUGHT"))
v1 = var()
run(asm().readvar("VAR_DEXSEEN"))
s.check("readvar: VAR_DEXCAUGHT and VAR_DEXSEEN count their flags", (v1, var()) == (6, 8), (v1, var()))
gx.w8("wBoxCount", 5)
run(asm().readvar("VAR_BOXSPACE"))
s.check("readvar: VAR_BOXSPACE is what is left of the 20 slots", var() == 15, var())
run(asm().readvar("VAR_UNOWNCOUNT"))
s.check("readvar: VAR_UNOWNCOUNT is 0 (Unown are D3's)", var() == 0)

# ===================================================================================================== engine flags
s.init_johto_block()
s.clear_state()
gx.w8("wJohtoBadges", 0)
run(asm().op("setflag", ("w", C("ENGINE_HIVEBADGE"))).op("checkflag", ("w", C("ENGINE_HIVEBADGE"))))
s.check("setflag / checkflag: a Johto badge is a bit of wJohtoBadges", var() == 1 and gx.r8("wJohtoBadges") == 0b10, gx.r8("wJohtoBadges"))
run(asm().op("checkflag", ("w", C("ENGINE_ZEPHYRBADGE"))))
s.check("checkflag: another badge is still clear", var() == 0)
run(asm().op("clearflag", ("w", C("ENGINE_HIVEBADGE"))).op("checkflag", ("w", C("ENGINE_HIVEBADGE"))))
s.check("clearflag: the badge is cleared", var() == 0 and gx.r8("wJohtoBadges") == 0)
gx.w8("wObtainedBadges", 0)
run(asm().op("setflag", ("w", C("ENGINE_THUNDERBADGE"))))
s.check("setflag: a Kanto badge is a bit of wObtainedBadges (Thunder = bit 2)", gx.r8("wObtainedBadges") == 4, gx.r8("wObtainedBadges"))
before = s.sram_johto(0, 128)
run(asm().op("setflag", ("w", C("ENGINE_FLYPOINT_AZALEA"))).op("checkflag", ("w", C("ENGINE_FLYPOINT_AZALEA"))))
after = s.sram_johto(0, 128)
diff = [i for i in range(128) if before[i] != after[i]]
s.check("setflag: a Fly point is a bit of the Johto block's byte 57..60, nothing else changes", var() == 1 and diff and all(57 <= i < 61 for i in diff),
        f"changed {diff}")
run(asm().op("clearflag", ("w", C("ENGINE_FLYPOINT_AZALEA"))).op("checkflag", ("w", C("ENGINE_FLYPOINT_AZALEA"))))
s.check("clearflag: the Fly point is clear again, SRAM closed", var() == 0 and s.sram_johto(0, 128) == before)
run(asm().op("setflag", ("w", C("ENGINE_KURT_MAKING_BALLS"))).op("checkflag", ("w", C("ENGINE_KURT_MAKING_BALLS"))))
after = s.sram_johto(0, 128)
diff = [i for i in range(128) if before[i] != after[i]]
s.check("setflag: a daily flag is a bit of the Johto block's bytes 85..92", var() == 1 and diff and all(85 <= i < 93 for i in diff), f"changed {diff}")
run(asm().op("setflag", ("w", C("ENGINE_JACK_READY_FOR_REMATCH"))).op("checkflag", ("w", C("ENGINE_JACK_READY_FOR_REMATCH"))))
s.check("setflag: a parked flag (a phone rematch) reads clear, nothing is written", var() == 0)
run(asm().op("checkflag", ("w", C("ENGINE_POKEGEAR"))))
s.check("checkflag: the Pokegear reads set (Q7)", var() == 1)
run(asm().op("clearflag", ("w", C("ENGINE_POKEGEAR"))).op("checkflag", ("w", C("ENGINE_MAP_CARD"))))
s.check("clearflag: an always-set flag stays set; the map card too", var() == 1)
run(asm().op("checkflag", ("w", 1000)))
s.check("checkflag: an id past the table reads clear", var() == 0)
s.check("flags: the table has Crystal's 162 flags", C("NUM_ENGINE_FLAGS") == 162, C("NUM_ENGINE_FLAGS"))

# ===================================================================================================== time
s.clear_state()
res = {}
for p in (0, 1, 2):
    for mask in (1, 2, 4, 3, 6, 7):
        gx.w8("wTimeOfDay", p)
        run(asm().op("checktime", mask))
        res[(p, mask)] = var()
s.check("checktime: 1 when the period is in the mask, 0 otherwise (18 cases)", all(res[(p, m)] == (1 if (1 << p) & m else 0) for p in (0, 1, 2)
                                                                                for m in (1, 2, 4, 3, 6, 7)), res)

# ===================================================================================================== items
s.clear_state()
POTION = C("POTION")
gx.w8("wNumBagItems", 1)
gx.w8("wBagItems", POTION, 0)
gx.w8("wBagItems", 3, 1)
gx.w8("wBagItems", 0xFF, 2)
run(asm().op("takeitem", POTION, 2))
s.check("takeitem: takes the quantity, the var is 1", var() == 1 and gx.r8("wBagItems", 1) == 1 and gx.r8("wNumBagItems") == 1,
        f"var {var()} qty {gx.r8('wBagItems', 1)}")
run(asm().op("takeitem", POTION, 2))
s.check("takeitem: not enough of it: nothing taken, the var is 0", var() == 0 and gx.r8("wBagItems", 1) == 1)
run(asm().op("takeitem", C("ANTIDOTE"), 1))
s.check("takeitem: an item the bag has not: the var is 0", var() == 0 and gx.r8("wNumBagItems") == 1)
run(asm().op("takeitem", POTION, 1))
s.check("takeitem: the last one goes with its slot", var() == 1 and gx.r8("wNumBagItems") == 0
        and gx.r8("wBagItems", 0) == 0xFF, "var %d n %d first %02x" % (var(), gx.r8("wNumBagItems"), gx.r8("wBagItems", 0)))

# ===================================================================================================== money and coins
s.clear_state()
gx.set_mem(gx.addr("wPlayerMoney"), 0x00)
gx.set_mem(gx.addr("wPlayerMoney") + 1, 0x30)
gx.set_mem(gx.addr("wPlayerMoney") + 2, 0x00)  # 3000


def money():
    return bytes(gx.mem(gx.addr("wPlayerMoney") + i) for i in range(3)).hex()


run(asm().op("givemoney", 0, 0x00, 0x12, 0x50))
s.check("givemoney: 3000 + 1250 = 4250", money() == "004250", money())
run(asm().op("takemoney", 0, 0x00, 0x20, 0x00))
s.check("takemoney: 4250 - 2000 = 2250", money() == "002250", money())
for amount, want in (((0x00, 0x20, 0x00), 0), ((0x00, 0x22, 0x50), 1), ((0x00, 0x30, 0x00), 2), ((0x01, 0x00, 0x00), 2)):
    run(asm().op("checkmoney", 0, *amount))
    s.check(f"checkmoney: 2250 against {amount[0]:02x}{amount[1]:02x}{amount[2]:02x} -> {want} (0 more, 1 exactly, 2 less)", var() == want, var())
run(asm().op("takemoney", 0, 0x01, 0x00, 0x00))
s.check("takemoney: more than the wallet leaves 0 (Crystal's)", money() == "000000", money())
run(asm().op("givemoney", 0, 0x99, 0x99, 0x99).op("givemoney", 0, 0x00, 0x00, 0x10))
s.check("givemoney: the wallet stops at 999999", money() == "999999", money())
before = money()
run(asm().op("givemoney", 1, 0x00, 0x10, 0x00).op("takemoney", 1, 0x00, 0x01, 0x00).op("checkmoney", 1, 0x00, 0x00, 0x01))
s.check("Mom's money does not exist: nothing changes, checkmoney says less", money() == before and var() == 2, var())

gx.set_mem(gx.addr("wPlayerCoins"), 0x01)
gx.set_mem(gx.addr("wPlayerCoins") + 1, 0x50)  # 150
run(asm().op("givecoins", 0x00, 0x50))
s.check("givecoins: 150 + 50 = 200", (gx.mem(gx.addr("wPlayerCoins")), gx.mem(gx.addr("wPlayerCoins") + 1)) == (0x02, 0x00))
run(asm().op("takecoins", 0x00, 0x75))
s.check("takecoins: 200 - 75 = 125", (gx.mem(gx.addr("wPlayerCoins")), gx.mem(gx.addr("wPlayerCoins") + 1)) == (0x01, 0x25))
for amount, want in (((0x00, 0x99), 0), ((0x01, 0x25), 1), ((0x01, 0x26), 2)):
    run(asm().op("checkcoins", *amount))
    s.check(f"checkcoins: 125 against {amount[0]:02x}{amount[1]:02x} -> {want}", var() == want, var())
run(asm().op("takecoins", 0x99, 0x99))
s.check("takecoins: more than the case holds leaves 0", (gx.mem(gx.addr("wPlayerCoins")), gx.mem(gx.addr("wPlayerCoins") + 1)) == (0, 0))

# ===================================================================================================== text buffers
s.clear_state()
for v, want in ((0, "0"), (7, "7"), (42, "42"), (100, "100"), (200, "200"), (255, "255")):
    run(asm().setval(v).op("getnum", C("STRING_BUFFER_3")))
    got = s.text_of(s.buf("wStringBuffer"))
    s.check(f"getnum: {v} is written as '{want}' in buffer 3", got == want, got)
run(asm().op("getmonname", ("w", C("PIKACHU")), C("STRING_BUFFER_4")))
got = s.text_of(s.buf("wBuffer", off=1))
s.check("getmonname: the species name goes to buffer 4 (the odd numbers are wBuffer + 1: byte 0 is FarCopyData's)", got == "PIKACHU", got)
run(asm().op("getitemname", C("POTION"), C("STRING_BUFFER_3")))
got = s.text_of(s.buf("wStringBuffer"))
s.check("getitemname: the item name goes to buffer 3", got == "POTION", got)
run(asm().op("gettrainername", C("YOUNGSTER"), 1, C("STRING_BUFFER_4")))
got = s.text_of(s.buf("wBuffer", off=1))
s.check("gettrainername: the class name goes to buffer 4 (it is GetTrainerName's, not empty)", got and got == s.text_of(s.buf("wTrainerName")), got)
txt = s.TXT
cm = __import__("gxvm_tools").charmap()
raw = bytes(cm[c] for c in "LUNDI") + bytes([0x50])
s.put(txt, raw)
run(asm().op("getstring", ("w", txt), C("STRING_BUFFER_3")))
got = s.text_of(s.buf("wStringBuffer"))
s.check("getstring: copies the string of the script's bank to buffer 3", got == "LUNDI", got)
# 12.1: names of 11 letters and more came out cut or without their '@' (review 12.0 M7, 12.1 I1)
raw = bytes(cm[c] for c in "CARTE JOHTO") + bytes([0x50])
s.put(txt, raw)
run(asm().op("getstring", ("w", txt), C("STRING_BUFFER_4")))
got = s.text_of(s.buf("wBuffer", off=1))
s.check("getstring: an 11-letter string is copied whole (it was cut at 10)", got == "CARTE JOHTO", got)
run(asm().op("getitemname", C("SUPER_POTION"), C("STRING_BUFFER_4")))
got = s.text_of(s.buf("wBuffer", off=1))
s.check("getitemname: a 12-letter item name is copied whole", got == "SUPER POTION", got)
s.put(gx.addr("wStringBuffer"), bytes([0x7F] * 20))  # no '@' left over from an earlier name
run(asm().op("getitemname", C("FRESH_WATER"), C("STRING_BUFFER_3")))
got = s.text_of(s.buf("wStringBuffer"))
s.check("getitemname: an 11-letter item name keeps its '@'", got == "EAU FRAICHE", got)

s.clear_state()
s.put(gx.addr("wStringBuffer"), __import__("gxvm_tools").text("POTION")[1:] + bytes([0x50]))  # the name that giveitem leaves there
s.start(asm().opentext().setval(1).op("itemnotify").waitbutton().closetext().end())
gx.until(lambda: s.on_screen("SAC"), max_frames=300)
s.check("itemnotify: after a successful giveitem, 'put in the bag'", s.on_screen("met") or s.on_screen("SAC"))
s.finish()
s.start(asm().opentext().setval(0).op("itemnotify").waitbutton().closetext().end())
gx.until(lambda: s.on_screen("plein"), max_frames=300)
s.check("itemnotify: when the var is 0 the bag is full", s.on_screen("plein"))
s.finish()
s.start(asm().opentext().op("pocketisfull").waitbutton().closetext().end())
gx.until(lambda: s.on_screen("plein"), max_frames=300)
s.check("pocketisfull: the bag is full text", s.on_screen("plein"))
s.finish()

# DayToText (a std script that reads the weekday and fills buffer 3)
s.clear_state()
gx.w8("wCurDay", 3)
run(asm().op("callstd", "DayToTextScriptStdScript"))
got = s.text_of(s.buf("wStringBuffer"))
s.check("std DayToText: day 3 is MERCREDI in buffer 3", got == "MERCREDI", got)

s.done()
