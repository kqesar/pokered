"""Lot 15d: Raikou and Entei roam Johto (docs/johto-story-d.md "Roaming beasts"), debug ROM, Crystal's rules.

  Data       the 24 bytes of the Johto block (three roamers of 8 B), the roam map table against Crystal's own data/wild/roammon_maps.asm
  Init       `special InitRoamMons` (the Burned Tower scene runs it): Raikou on Route 42, Entei on Route 37, level 40, new stats, the third slot empty
  Move       every new map moves each roamer (Crystal's UpdateRoamMons: a neighbour, never the map the player came from, 1 time in 32 any roam
             map but the one he stands on): 2,000 steps with scripted random numbers against a model of Crystal's routine
  Encounter  `CheckEncounterRoamMon` (25/64 draw, a third each, same map): the words and the level staged where the wild table would put them
  Battle     the real battles: it runs away on its first turn unless it sleeps, is frozen or is held; its HP is kept for the next fight (never above
             the maximum); fainted or caught it is gone for good (the Pokedex says caught: MonCheck / BeastsCheck); a lost battle keeps it too
  Scene      the Burned Tower script starts them; CONTINUE keeps them; the stack of the flee path
Needs ~/wd/pokecrystal."""
import pathlib
import random
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2]))
from b15d_session import StorySession, after_tower, fight_win  # noqa: E402
from battle16_tools import Battle16  # noqa: E402
import johto_wild_tools as W  # noqa: E402

CRYSTAL = pathlib.Path("~/wd/pokecrystal").expanduser()
if not (CRYSTAL / "maps/NewBarkTown.blk").exists():
    print(f"SKIP: no pokecrystal clone at {CRYSTAL}")
    sys.exit(0)

s = StorySession("b15d_roam")
gx = s.gx
C = s.C
after_tower(s)
BASE = C("GXJOHTO_PLAY") + 61
SLOT = 8
RAIKOU, ENTEI, SUICUNE = C("RAIKOU", "ENTEI", "SUICUNE")


def block():
    return list(gx.sram(1, BASE, 24))


def slot(i):
    b = block()[i * SLOT:(i + 1) * SLOT]
    return {"species": b[0] | b[1] << 8, "level": b[2], "map": b[3], "hp": b[4] << 8 | b[5]}


def put(i, species, level, map_, hp=0):
    gx.set_sram(1, BASE + i * SLOT, bytes([species & 0xFF, species >> 8, level, map_, hp >> 8, hp & 0xFF, 0, 0]))


# ------------------------------------------------------------------------------------------------ data
text = (CRYSTAL / "data/wild/roammon_maps.asm").read_text()
crystal = [(m.group(1), m.group(2).replace(" ", "").split(",")) for m in re.finditer(r"^\troam_map (\w+), (.+)$", text, re.M)]
s.check("Crystal's table has 16 roam maps", len(crystal) == 16, len(crystal))
bank_table, addr_table = gx.sym["JohtoRoamMaps"]  # (the table is in a ROMX bank: read it from its own bank, whichever one is mapped)
rom = []
p = addr_table
for _ in range(16):
    m, n = gx.pb.memory[bank_table, p], gx.pb.memory[bank_table, p + 1]
    rom.append((m, [gx.pb.memory[bank_table, p + 2 + i] for i in range(n)]))
    p += 2 + n
want = [(C(name), [C(x) for x in nb]) for name, nb in crystal]
s.check("the ROM's roam map table is Crystal's, map by map, neighbour by neighbour", rom == want, [(a, b) for a, b in zip(rom, want) if a != b][:2])
s.check("the roamers are three slots of 8 B at offset 61 of the Johto block, the map bytes at 250 / 251",
        BASE == C("GXJOHTO_PLAY") + 61 and 61 + 3 * SLOT == 85, hex(BASE))

# ------------------------------------------------------------------------------------------------ init
s.warp("ROUTE_42", arrive=(10, 8))
gx.call("JohtoInitRoamMons")
a, b, c3 = slot(0), slot(1), slot(2)
s.check("InitRoamMons: Raikou, level 40, Route 42, new stats", a == {"species": RAIKOU, "level": 40, "map": C("ROUTE_42"), "hp": 0}, a)
s.check("... Entei, level 40, Route 37, new stats", b == {"species": ENTEI, "level": 40, "map": C("ROUTE_37"), "hp": 0}, b)
s.check("... the third slot is empty", c3["species"] == 0 and c3["map"] == 0xFF, c3)

# ------------------------------------------------------------------------------------------------ the move, against a model of Crystal's routine
RM = {C(name): [C(x) for x in nb] for name, nb in crystal}
ORDER = [C(name) for name, _ in crystal]


def model_step(maps, rolls, player_map, last):
    out = []
    for m in maps:
        if m == 0xFF:
            out.append(m)
            continue
        if m not in RM:
            out.append(m)
            continue
        nb = RM[m]
        while True:
            r = next(rolls)
            if r & 31 == 0:
                while True:  # JumpRoamMon
                    k = next(rolls) & 15
                    if ORDER[k] != player_map:
                        out.append(ORDER[k])
                        break
                break
            r &= 3
            if r >= len(nb):
                continue
            if nb[r] == last:
                continue
            out.append(nb[r])
            break
    return out


rng = random.Random(15)
queue = []
uninstall = W.script_random(gx, queue, fallback=None, users=(("JohtoUpdateRoamMons", "JohtoRoamEncounter"),))
roam_maps = ORDER
bad = 0
total = 0
state = [C("ROUTE_42"), C("ROUTE_37")]
last_map = C("ROUTE_42")
cur_map = C("ROUTE_42")
for player_const in ("ROUTE_42", "ROUTE_36", "ROUTE_46"):  # the map the player stands on is a real one (the engine reads wCurMap every frame)
    # the map load runs the game's own roamer update (Crystal's UpdateRoamMons) with the real Random: under the scripted one, whose
    # fallback never changes inside a tight loop, it can spin forever on a rejected neighbour (it depends on the build's timing)
    uninstall()
    s.warp(player_const, arrive=(2, 2) if player_const != "ROUTE_46" else (4, 10))
    gx.settle(stable=60)
    uninstall = W.script_random(gx, queue, fallback=None, users=(("JohtoUpdateRoamMons", "JohtoRoamEncounter"),))
    player = gx.cur_map()
    for step in range(135):
        put(0, RAIKOU, 40, state[0])
        put(1, ENTEI, 40, state[1])
        gx.set_sram(1, C("GXJOHTO_PLAY") + 251, bytes([cur_map]))
        gx.set_sram(1, C("GXJOHTO_PLAY") + 250, bytes([last_map]))
        seq = [rng.randrange(256) for _ in range(300)]
        del queue[:]
        queue.extend(seq)
        gx.call("JohtoUpdateRoamMons")
        exp = model_step(state, iter(seq), player, last_map)
        got = [slot(0)["map"], slot(1)["map"]]
        total += 1
        if got != exp:
            bad += 1
            if bad < 3:
                print("MISMATCH", step, "from", state, "player", player, "last", last_map, "seq", seq[:8], "got", got, "model", exp)
        last_map, cur_map = cur_map, player  # (Crystal's _BackUpMapIndices)
        if tuple(gx.sram(1, C("GXJOHTO_PLAY") + 250, 2)) != (last_map, cur_map):
            bad += 1
            print("BACKUP MISMATCH", step, list(gx.sram(1, C("GXJOHTO_PLAY") + 250, 2)), (last_map, cur_map))
        state = got
uninstall()
s.check("405 steps of both roamers on three different player maps (the last / current map bytes too): every map is the model's (Crystal's neighbour rule, the 1/32 jump, never back to the last map)", bad == 0, f"{bad} of {total}")
s.check("... the roamers stay on roam maps", all(m in RM for m in state), state)

# ------------------------------------------------------------------------------------------------ the encounter test
cases = [  # (the draw, the player's map, the beast staged): a draw below 100 whose low two bits are 1 / 2 picks slot 0 / 1, 3 the empty slot, 0 none
    ([49], "ROUTE_42", RAIKOU), ([97], "ROUTE_42", RAIKOU), ([49], "ROUTE_37", None), ([50], "ROUTE_37", ENTEI), ([50], "ROUTE_42", None),
    ([101], "ROUTE_42", None), ([52], "ROUTE_42", None), ([51], "ROUTE_42", None), ([99], "ROUTE_42", None), ([49], "ROUTE_44", None),
]
put(0, RAIKOU, 40, C("ROUTE_42"))
put(1, ENTEI, 40, C("ROUTE_37"))
put(2, 0, 0, 0xFF)
for rolls, map_, expect in cases:
    if gx.cur_map() != C(map_):
        s.warp(map_, arrive=(2, 2))  # (a new map moves the roamers: they are put back after it)
    put(0, RAIKOU, 40, C("ROUTE_42"))
    put(1, ENTEI, 40, C("ROUTE_37"))
    put(2, 0, 0, 0xFF)
    queue[:] = rolls
    uninstall = W.script_random(gx, queue, fallback=0, users=(("JohtoRoamEncounter", "JohtoRoamHook"),))
    for n in ("wCurEnemyLevel", "wCurPartySpecies", "wCurPartySpeciesHi", "wEnemyMonSpecies2", "wEnemyMonSpecies2Hi"):
        gx.w8(n, 0)
    gx.w8("wIsInBattle", 0xFF)  # (the staged species words are a battle's: the idle-point guard of the harness skips a game that "is in battle")
    r = gx.call("JohtoRoamEncounter")
    carry = bool(r["F"] & 0x10)
    got = gx.r8("wCurPartySpecies") | gx.r8("wCurPartySpeciesHi") << 8
    ok = (carry and got == expect and gx.r8("wCurEnemyLevel") == 40 and gx.r8("wEnemyMonSpecies2") == (expect & 0xFF)) if expect else (not carry)
    s.check(f"encounter draw {rolls} on {map_}: " + (f"{'Raikou' if expect == RAIKOU else 'Entei'} at 40" if expect else "none"), ok, (carry, got, gx.r8("wCurEnemyLevel")))
    uninstall()
    for n in ("wCurPartySpeciesHi", "wEnemyMonSpecies2Hi"):  # (no battle follows a unit call: the species words are 0 at rest)
        gx.w8(n, 0)
    gx.w8("wIsInBattle", 0)

# ------------------------------------------------------------------------------------------------ the real battles
B = Battle16(gx)
B.make_party((C("PIKACHU"), 50))


def start(species, hp_kept=0, map_=None):
    here = gx.cur_map()
    put(0, RAIKOU, 40, here, hp_kept if species == RAIKOU else 0)
    put(1, ENTEI, 40, C("ROUTE_37") if here != C("ROUTE_37") else C("ROUTE_36"), 0)
    gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
    gx.w8("wCurOpponent", 0)
    B.start_wild(species, 40)


def finish(max_frames=2400):
    """Texts and turns until the battle ends; A only (the party and the enemy are scripted by the caller)."""
    for _ in range(max_frames // 20):
        if not gx.in_battle():
            return True
        gx.tick(20)
        gx.press("a", hold=3, after=8)
    return not gx.in_battle()


gx.stack_paint()
start(RAIKOU)
max_hp = gx.r16("wEnemyMonMaxHP")
s.check("a roamer's battle starts with its stats (HP 0 in the slot = new)", gx.in_battle() and gx.r8("wEnemyMonSpecies") == (RAIKOU & 0xFF) and gx.r16("wEnemyMonHP") == max_hp, (gx.r16("wEnemyMonHP"), max_hp))
gx.w16("wEnemyMonHP", 70)  # hurt before it runs
B.fire_move()
ended = finish()
a = slot(0)
s.check("Raikou runs away at its turn (the battle ends by itself, nothing fainted, nothing caught)", ended and a["species"] == RAIKOU, (ended, a))
s.check("... it keeps the HP it had when it ran (at most the 70 it had: the player may hit first)", 0 < a["hp"] <= 70, (a["hp"], max_hp))
s.check("... and the roamers have moved on (Crystal's BattleEnd_HandleRoamMons runs UpdateRoamMons)", a["map"] != gx.cur_map() or slot(1)["map"] != C("ROUTE_37"), (a["map"], slot(1)["map"]))
kept = 50
depth_flee = gx.stack_depth()
# the same turn against an ordinary wild Pokemon, which attacks instead of running: the peak depth of a normal turn
gx.settle()
B.make_party((C("PIKACHU"), 50))
gx.stack_paint()
gx.set_bit("wStatusFlags4", C("BIT_NO_BATTLES"), False)
gx.w8("wCurOpponent", 0)
B.start_wild(C("RATTATA"), 20)
B.fire_move()
finish()
depth_turn = gx.stack_depth()
s.check(f"the stack ($df00-$dfff): the flee path peaks at {depth_flee} B, an ordinary turn of attacks at {depth_turn} B; the battle core's known deepest path leaves a margin of "
        f"65 B (docs/hooks.md): the flee path stays under 190 B", depth_flee < 190, (depth_flee, depth_turn))

# the next fight starts with the kept HP
gx.settle()
s.warp("ROUTE_42", arrive=(10, 8))
B.make_party((C("PIKACHU"), 50))
start(RAIKOU, hp_kept=kept)
s.check("the next battle with it starts with the kept HP (50), not full", gx.r16("wEnemyMonHP") == kept, (gx.r16("wEnemyMonHP"), kept))
# HP above the maximum is cut to the maximum
gx.close()
s = StorySession("b15d_roam_b")
gx = s.gx
C = s.C
after_tower(s)
B = Battle16(gx)
B.make_party((C("PIKACHU"), 50))
s.warp("ROUTE_42", arrive=(10, 8))
start(RAIKOU, hp_kept=9999)
s.check("a kept HP above the maximum is cut to the maximum", gx.r16("wEnemyMonHP") == gx.r16("wEnemyMonMaxHP"), (gx.r16("wEnemyMonHP"), gx.r16("wEnemyMonMaxHP")))
# asleep: it stays; held (REGARD NOIR / TOILE): it stays
for label, setup in (("asleep", lambda: gx.w8("wEnemyMonStatus", 4)), ("held", lambda: gx.set_bit("wEnemyMoveState", C("MSF_TRAPPED")))):
    setup()
    B.fire_move()
    gx.tick(360)
    s.check(f"a {label} roamer does not run away at its turn: the battle goes on, the menu is back", gx.in_battle() and gx.r8("wEscapedFromBattle") == 0, (gx.in_battle(), gx.r8("wEscapedFromBattle")))
    if label == "asleep":
        gx.w8("wEnemyMonStatus", 0)
        gx.battle_menu()
    else:
        # held: wait for the menu while it is still held (an awake, free roamer runs away at the end of any pending turn, which depends on the
        # build's timing), and only then free it: the next thing the test does is to faint it
        gx.battle_menu()
        gx.set_bit("wEnemyMoveState", C("MSF_TRAPPED"), False)
# faint it: gone for good (the player moves first: the wild DVs are random, and a faster roamer would run away at its turn before the KO)
gx.w16("wBattleMonSpeed", 999)
gx.w16("wEnemyMonSpeed", 1)
gx.ko_enemy_party()
gx.press("up", after=6)
gx.press("left", after=6)
finish()
a = slot(0)
s.check("a fainted roamer is gone for good (species 0, no map, HP 0)", a["species"] == 0 and a["map"] == 0xFF and a["hp"] == 0 and not gx.in_battle(), a)

# caught: gone, the Pokedex owns it, MonCheck / BeastsCheck say so
gx.settle()
s.warp("ROUTE_42", arrive=(10, 8))
B.make_party((C("PIKACHU"), 50))
start(RAIKOU)
B.throw_ball("MASTER_BALL")
finish()
a = slot(0)
s.check("a caught roamer is gone from the roam list", a["species"] == 0 and a["map"] == 0xFF and not gx.in_battle(), (a, gx.in_battle()))
s.check("... and Raikou is in the party and the Pokedex", gx.r8("wPartyCount") == 2 and gx.r8("wPartySpecies", 1) == (RAIKOU & 0xFF), gx.r8("wPartyCount"))
for name, sp, want in (("Raikou", RAIKOU, 1), ("Entei", ENTEI, 0)):
    gx.w8("wGXScriptVar", sp & 0xFF)
    gx.w8("wCurPartySpeciesHi", sp >> 8)
    gx.call("JohtoMonCheck")
    s.check(f"MonCheck for {name}: {want}", gx.r8("wGXScriptVar") == want, gx.r8("wGXScriptVar"))
gx.call("JohtoBeastsCheck")
s.check("BeastsCheck: not all three are owned yet", gx.r8("wGXScriptVar") == 0, gx.r8("wGXScriptVar"))
ok_main = s.ok
s.gx.close()

# ------------------------------------------------------------------------------------------------ the story starts them; a new map moves them; CONTINUE keeps them
s = StorySession("b15d_roam_scene")
gx = s.gx
C = s.C
after_tower(s)
BASE = C("GXJOHTO_PLAY") + 61
s.check("before the Burned Tower's scene no beast roams", slot(0)["species"] == 0 and slot(1)["species"] == 0, (slot(0), slot(1)))
s.warp("BURNED_TOWER_B1F", arrive=(10, 7))
gx.step("up")  # (10, 6): the coord event of the release
for _ in range(900):
    gx.tick(8)
    if s.active():
        gx.press("a", hold=3, after=6)
    if s.ev("EVENT_RELEASED_THE_BEASTS") and not s.active():
        break
s.wait_free()
a, b = slot(0), slot(1)
s.check("the Burned Tower's scene (`special InitRoamMons`, Crystal's ReleaseTheBeasts) starts them: Raikou and Entei, level 40",
        s.ev("EVENT_RELEASED_THE_BEASTS") and a["species"] == RAIKOU and b["species"] == ENTEI and a["level"] == b["level"] == 40, (a, b))
before = (a["map"], b["map"])
for const in ("ECRUTEAK_CITY", "ROUTE_38", "OLIVINE_CITY", "ROUTE_39"):  # four new maps: the roamers take steps
    s.warp(const, arrive=(4, 4))
a, b = slot(0), slot(1)
s.check("four map loads later the beasts have moved on, each still on a roam map", (a["map"], b["map"]) != before and a["map"] in RM and b["map"] in RM, (before, a["map"], b["map"]))
saved = block()
s.check("CONTINUE: save and load", s.reload("b15d_roam_save"), "")
gx = s.gx
s.check("... the roamers are exactly where the save left them (the Johto block carries them)", block() == saved, (block()[:16], saved[:16]))
s.ok &= ok_main
s.done()
